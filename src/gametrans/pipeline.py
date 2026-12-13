"""Ties capture -> OCR -> layout -> translation -> store together across
three threads (spec section 10):

  1. capture: the ONLY thread that calls backend.grab(). A dxcam duplicator
     is one shared object per monitor and concurrent grab() calls on it are
     unsafe (reproduced: real COMError), so everything else reads the frame
     this thread publishes.
  2. ocr: reads the latest frame, skips it when nothing changed, runs
     OCR + layout, and queues text that has stopped changing.
  3. translate: loads the translator (LLM, or the NMT fallback) and works
     through the queue, dropping text that is no longer on screen.

All dependencies are injectable so this module is unit-testable without a
GPU, a screen or a model.
"""
from __future__ import annotations

import logging
import queue
import threading
import time
from dataclasses import dataclass, replace
from typing import Any, Callable, Optional

import cv2
import numpy as np

from gametrans.layout import Block, OcrLine, merge_lines, track_blocks
from gametrans.ocr_post import clean_text
from gametrans.review_log import ReviewLog
from gametrans.textrules import TextRules
from gametrans.regions import Region, crop_frame, rect_to_pixels
from gametrans.store import Store
from gametrans.textprep import prepare
from gametrans.guards import check_translation
from gametrans.interjections import translate_interjection
from gametrans import tones
from gametrans.translate_llm import cache_key, is_dialogue

logger = logging.getLogger("gametrans.pipeline")

# guard limit for LLM output: a two-word label can legitimately triple
_LLM_MAX_RATIO = 6.0
_TERMINAL_PUNCT = (".", "!", "?", "…", ")", '"', ":")
_PROFILE_RETRY_S = 2.0
_FORCE_OCR_S = 1.0
_HISTORY = 4  # dialogue lines remembered for context


@dataclass(frozen=True)
class TranslatedBlock:
    block: Block
    thai: str
    final: bool


@dataclass(frozen=True)
class FrameResult:
    frame_id: int
    blocks: tuple[TranslatedBlock, ...]
    capture_width: int
    capture_height: int
    ocr_ms: float = 0.0
    # The captured frame this OCR result came from (BGR numpy array, or
    # None if the caller doesn't need it -- mode A overlay doesn't, mode B
    # mirror does). Kept as a reference, not copied, per spec section 3A:
    # "แชร์ผ่าน reference/copy-on-write ไม่จับภาพซ้ำ". A consumer that
    # mutates it (e.g. drawing over it) MUST copy first.
    frame_image: Any = None
    # Thai font preferred by the active profile ("" = use the app default).
    font: str = ""


@dataclass(frozen=True)
class StatusUpdate:
    ocr_ms: float
    translate_ms: float
    block_count: int
    active_tier: str  # "1" or "1/2"


def _default_capture_factory(monitor, cfg: dict):
    from gametrans.capture import create_backend

    backend_name = cfg.get("capture", {}).get("backend", "auto")
    return create_backend(backend_name, monitor_index=monitor.index)


def _default_ocr_func(frame, cfg: dict) -> list[OcrLine]:
    from gametrans.ocr import run_ocr

    return run_ocr(frame, cfg)


def _default_profile_selector(cfg: dict):
    """Picks the active profile per spec section 3E: a specific configured
    id wins outright; "auto" (the default) matches the current foreground
    window's process/title against each profile's `match` rules, falling
    back to the always-available `generic` (zero-config, full-screen)
    profile."""
    from gametrans.platform_win import get_foreground_window_info
    from gametrans.profiles import load_all_profiles, select_profile

    regions_cfg = cfg.get("regions", {})
    profiles_map = load_all_profiles(regions_cfg.get("profile_dir", "profiles"))
    configured = regions_cfg.get("active_profile", "auto")
    if configured != "auto" and configured in profiles_map:
        return profiles_map[configured]

    process_name, window_title = get_foreground_window_info()
    profile_id = select_profile(profiles_map, process_name, window_title)
    return profiles_map[profile_id]


def _default_translator_factory(cfg: dict):
    llm_cfg = cfg.get("llm", {})
    if llm_cfg.get("enabled", True):
        from gametrans.store import Store as _Store
        from gametrans.translate_llm import LlmTranslator

        glossary_store = _Store(glossary_path=cfg.get("text", {}).get("glossary_path", "glossary.json"),
                                overrides_path="", cache_path="")
        glossary_store.load_glossary()
        llm = LlmTranslator(
            server_path=llm_cfg.get("server_path", "runtime/llama/llama-server.exe"),
            model_path=llm_cfg.get("model_path", "models/llm/typhoon-translate1.5-4b-q4_k_m.gguf"),
            port=int(llm_cfg.get("port", 8089)),
            parallel=int(llm_cfg.get("parallel", 4)),
            glossary=glossary_store.get_glossary(),
        )
        if llm.start():
            return llm
        logger.warning("pipeline: LLM translator unavailable -- using the NLLB fallback")

    from gametrans.translate_fast import NllbCTranslator

    fast_cfg = cfg.get("fast", {})
    lang_cfg = cfg.get("language", {})
    return NllbCTranslator(
        model_dir=fast_cfg.get("model_dir", "models/fast/nllb200-600m-int8"),
        source_lang=lang_cfg.get("source", "en") if lang_cfg.get("source", "auto") != "auto" else "en",
        target_lang=lang_cfg.get("target", "th"),
        device=fast_cfg.get("device", "auto"),
        beam_size=int(fast_cfg.get("beam_size", 1)),
        intra_threads=int(fast_cfg.get("intra_threads", 0)),
    )


def _set_timer_resolution(on: bool) -> None:
    try:
        import ctypes

        winmm = ctypes.WinDLL("winmm")
        (winmm.timeBeginPeriod if on else winmm.timeEndPeriod)(1)
    except (OSError, AttributeError):
        pass


def _frame_signature(frame):
    """Half-size copy of one channel for change detection (None for the
    stand-in frames tests use). Any smaller and the final "." of a typed
    sentence goes unnoticed."""
    if not isinstance(frame, np.ndarray) or frame.ndim != 3:
        return None
    return cv2.resize(cv2.extractChannel(frame, 1), None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)


def _same_frame(a, b) -> bool:
    """True when no letter-sized area differs (one typed character does)."""
    if a is None or b is None or a.shape != b.shape:  # resolution changed
        return False
    return int(np.count_nonzero(cv2.absdiff(a, b) > 18)) < 3


def _covered(a: Block, b: Block) -> bool:
    """True when most of the smaller block's area lies inside the other."""
    iw = min(a.x2, b.x2) - max(a.x1, b.x1)
    ih = min(a.y2, b.y2) - max(a.y1, b.y1)
    if iw <= 0 or ih <= 0:
        return False
    smaller = min((a.x2 - a.x1) * (a.y2 - a.y1), (b.x2 - b.x1) * (b.y2 - b.y1))
    return smaller > 0 and iw * ih / smaller >= 0.6


class Pipeline:
    def __init__(
        self,
        cfg: dict,
        on_frame: Callable[[FrameResult], None],
        on_status: Callable[[StatusUpdate], None],
        *,
        store: Optional[Store] = None,
        capture_factory: Callable = _default_capture_factory,
        ocr_func: Callable = _default_ocr_func,
        fast_translator_factory: Callable = _default_translator_factory,
        profile_selector: Callable = _default_profile_selector,
        refine_translator: Optional[Any] = None,
        watchdog: Optional[Any] = None,
    ) -> None:
        self.cfg = cfg
        self.on_frame = on_frame
        self.on_status = on_status
        if store is not None:
            # An injected store may already be loaded/configured (e.g. a
            # test that called set_override() before construction) --
            # calling .load() here would silently wipe that in-memory
            # state by reloading from disk. Only a store WE create needs
            # an initial load.
            self.store = store
        else:
            self.store = Store(
                overrides_path=cfg.get("text", {}).get("overrides_path", "overrides.json"),
                glossary_path=cfg.get("text", {}).get("glossary_path", "glossary.json"),
                cache_path=cfg.get("cache", {}).get("path", "translation_cache.json"),
                max_entries=int(cfg.get("cache", {}).get("max_entries", 8000)),
            )
            self.store.load()

        self._capture_factory = capture_factory
        self._ocr_func = ocr_func
        self._fast_translator_factory = fast_translator_factory
        self._profile_selector = profile_selector
        self._refine_translator = refine_translator
        self._watchdog = watchdog
        self._rules = TextRules()
        log_cfg = cfg.get("log", {}) if isinstance(cfg, dict) else {}
        self._review = ReviewLog(
            log_cfg.get("review_path", "ocr_review.jsonl"), bool(log_cfg.get("ocr_review", False))
        )
        self.active_profile = None  # set once _ocr_loop selects it; readable for UI/status

        self._threads: list[threading.Thread] = []
        self._stop_event = threading.Event()
        self._translate_queue: "queue.Queue[str]" = queue.Queue()
        self._pending: set[str] = set()
        self._pending_lock = threading.Lock()
        self._visible: frozenset[str] = frozenset()  # texts on screen now
        self._history: tuple[str, ...] = ()
        self._speaker_of: dict[str, str] = {}  # dialogue line -> "m" / "f"
        self.translator_name = ""  # set once the translator has loaded
        self.last_translate_ms = 0.0

        self._frame_lock = threading.Lock()
        self._latest_frame: Optional[FrameResult] = None
        self._frame_counter = 0

        # Published by the dedicated _capture_loop thread on every grab,
        # independent of the OCR loop's own (much slower) pace -- OCR takes
        # ~400-600ms for a full-screen scan, so a mirror window that only
        # redraws when a new FrameResult arrives is capped at OCR's pace
        # (~1-2fps), not a real video-mirror frame rate, no matter how fast
        # its own repaint timer runs. MirrorWindow pulls this at full
        # capture speed while overlaying the last-known OCR'd text blocks
        # on top -- slightly stale text position is an acceptable
        # trade-off for a game UI that's static while a dialogue box is
        # shown, smooth video isn't. The OCR loop also reads from here
        # instead of grabbing itself (see module docstring for why: one
        # dxcam instance per monitor, shared, unsafe to grab from two
        # threads at once).
        self._raw_frame_lock = threading.Lock()
        self._latest_raw_frame: Any = None

    # ------------------------------------------------------------- control

    def start(self, monitor) -> None:
        self._stop_event.clear()
        t_capture = threading.Thread(target=self._capture_loop, args=(monitor,), name="capture", daemon=True)
        t_ocr = threading.Thread(target=self._ocr_loop, args=(monitor,), name="ocr", daemon=True)
        t_translate = threading.Thread(target=self._fast_translate_loop, name="fast-translate", daemon=True)
        self._threads = [t_capture, t_ocr, t_translate]
        for t in self._threads:
            t.start()

    def stop(self, timeout_s: float = 3.0) -> None:
        self._stop_event.set()
        for t in self._threads:
            t.join(timeout=timeout_s)
        self._threads = []
        self.store.save()

    def snapshot(self) -> Optional[FrameResult]:
        with self._frame_lock:
            return self._latest_frame

    def snapshot_raw_frame(self) -> Any:
        """The most recently captured frame, published immediately after
        grab() on every loop iteration -- independent of (and much
        fresher than) FrameResult, which only updates once OCR finishes
        for that frame. See the comment in __init__ for why this exists."""
        with self._raw_frame_lock:
            return self._latest_raw_frame

    # ------------------------------------------------------------- capture

    def _capture_loop(self, monitor) -> None:
        """The ONLY thread that ever calls backend.grab(). See the module
        docstring for why this had to become a single dedicated thread
        rather than one dxcam instance per consumer."""
        try:
            backend = self._capture_factory(monitor, self.cfg)
        except Exception as exc:  # noqa: BLE001 - report, thread must exit cleanly
            logger.error("pipeline: capture backend failed to start: %s", exc)
            return

        last_loop_start = 0.0

        _set_timer_resolution(True)  # 1ms sleeps, for 90-144fps targets
        try:
            while not self._stop_event.is_set():
                # re-read each loop: the FPS setting applies while running
                target_fps = float(self.cfg.get("display", {}).get("mirror_fps", 60) or 60)
                min_interval_s = 1.0 / max(target_fps, 1.0)
                elapsed = time.monotonic() - last_loop_start
                if elapsed < min_interval_s:
                    # time.sleep(), not self._stop_event.wait(): measured on
                    # real hardware to be meaningfully more precise for
                    # sub-17ms waits on this system (Event.wait()'s
                    # condition-variable path added enough overhead to cap
                    # this loop around ~53-56fps against a 60fps target;
                    # time.sleep() reached ~59fps). Costs up to one extra
                    # sleep-length of stop() latency, negligible against the
                    # 3s stop() budget.
                    time.sleep(min_interval_s - elapsed)
                last_loop_start = time.monotonic()

                if self._watchdog is not None:
                    self._watchdog.heartbeat("capture")
                frame = backend.grab(monitor.left, monitor.top, monitor.width, monitor.height)
                if frame is not None:
                    with self._raw_frame_lock:
                        self._latest_raw_frame = frame
        finally:
            _set_timer_resolution(False)
            backend.close()

    # ------------------------------------------------------------------ ocr

    def _select_profile(self):
        try:
            return self._profile_selector(self.cfg)
        except Exception as exc:  # noqa: BLE001 - selection must not block startup
            logger.warning("pipeline: profile selection failed (%s) -- using generic", exc)
            return None

    def _ocr_loop(self, monitor) -> None:
        # Profile selection reads the FOREGROUND window, which right after
        # pressing start is still this app. So while only the generic profile
        # matches, keep checking until the game window comes to the front.
        delay_s = float(self.cfg.get("regions", {}).get("profile_select_delay_s", 0) or 0)
        if delay_s > 0:
            self._stop_event.wait(delay_s)

        glossary = self.store.get_glossary()
        regions: list[Region] = []
        region_cfgs: dict[str, dict] = {}
        region_prev_blocks: dict[str, list[Block]] = {}
        prev_blocks: list[Block] = []

        def _apply(profile) -> None:
            self.active_profile = profile
            self._rules = TextRules.from_profile(profile)
            regions[:] = list(getattr(profile, "regions", ()) or ())
            region_cfgs.clear()
            region_cfgs.update({r.name: self._build_region_cfg(r) for r in regions})
            region_prev_blocks.clear()
            region_prev_blocks.update({r.name: [] for r in regions})
            logger.info("pipeline: profile %r, %d region(s)", getattr(profile, "id", "generic"), len(regions))

        _apply(self._select_profile())
        last_profile_check = time.monotonic()

        capture_cfg = self.cfg.get("capture", {})
        max_ocr_fps = float(capture_cfg.get("max_ocr_fps", 0) or 0)
        min_interval_s = 1.0 / max_ocr_fps if max_ocr_fps > 0 else 0.0
        if bool(self.cfg.get("resources", {}).get("low_priority", False)):
            self._set_low_priority()
        hold_cycles = int(self.cfg.get("layout", {}).get("hold_cycles", 2))
        last_loop_start = 0.0
        last_signature = None
        last_ocr_at = 0.0
        last_emitted = None
        cur_blocks: list[Block] = []
        ocr_ms = 0.0

        while not self._stop_event.is_set():
            if min_interval_s > 0:
                elapsed = time.monotonic() - last_loop_start
                if elapsed < min_interval_s:
                    self._stop_event.wait(min_interval_s - elapsed)
            last_loop_start = time.monotonic()

            if self._watchdog is not None:
                self._watchdog.heartbeat("ocr")
            frame = self.snapshot_raw_frame()
            if frame is None:
                self._stop_event.wait(0.01)
                continue

            now = time.monotonic()
            if getattr(self.active_profile, "id", "generic") == "generic" and now - last_profile_check >= _PROFILE_RETRY_S:
                last_profile_check = now
                found = self._select_profile()
                if getattr(found, "id", "generic") != "generic":
                    _apply(found)
                    last_signature = None

            signature = _frame_signature(frame)
            holding = any(b.hold_left < hold_cycles for b in cur_blocks)
            unchanged = (
                not holding
                and now - last_ocr_at < _FORCE_OCR_S
                and _same_frame(signature, last_signature)
            )
            if unchanged:
                # nothing new to read; text already found may now have settled
                self._stop_event.wait(0.008)
            else:
                t0 = time.perf_counter()
                try:
                    if regions:
                        all_blocks: list[Block] = []
                        for region in regions:
                            px = rect_to_pixels(region.rect, monitor.width, monitor.height)
                            offset_x, offset_y = px[0], px[1]
                            crop = crop_frame(frame, region.rect)
                            region_cfg = region_cfgs[region.name]
                            lines = self._ocr_func(crop, region_cfg)
                            offset_lines = self._prepare_lines(lines, offset_x, offset_y)
                            cur = merge_lines(offset_lines, region_cfg)
                            region_prev_blocks[region.name] = track_blocks(
                                region_prev_blocks[region.name], cur, now, region_cfg
                            )
                            # regions may overlap: keep the first region's
                            # reading of any spot
                            earlier = list(all_blocks)
                            all_blocks.extend(
                                b for b in region_prev_blocks[region.name]
                                if not any(_covered(b, kept) for kept in earlier)
                            )
                        cur_blocks = all_blocks
                    else:
                        lines = self._ocr_func(frame, self.cfg)
                        cleaned = self._prepare_lines(lines, 0, 0)
                        cur_merged = merge_lines(cleaned, self.cfg)
                        prev_blocks = track_blocks(prev_blocks, cur_merged, now, self.cfg)
                        cur_blocks = prev_blocks
                except Exception as exc:  # noqa: BLE001 - one bad frame must not kill the loop
                    logger.warning("pipeline: OCR failed on a frame (%s)", exc)
                    self._stop_event.wait(0.05)
                    continue
                ocr_ms = (time.perf_counter() - t0) * 1000
                last_signature, last_ocr_at = signature, now

            self._visible = frozenset(b.text for b in cur_blocks)
            translated = self._translate_blocks(cur_blocks, glossary, time.monotonic())
            state = tuple((t.block.id, t.block.x1, t.block.y1, t.block.text, t.thai) for t in translated)
            if unchanged and state == last_emitted:
                continue
            last_emitted = state

            self._frame_counter += 1
            result = FrameResult(
                frame_id=self._frame_counter,
                blocks=tuple(translated),
                capture_width=monitor.width,
                capture_height=monitor.height,
                ocr_ms=ocr_ms,
                frame_image=frame,
                font=getattr(self.active_profile, "overlay_font", None) or "",
            )
            with self._frame_lock:
                self._latest_frame = result
            self.on_frame(result)
            self.on_status(StatusUpdate(
                ocr_ms=ocr_ms, translate_ms=self.last_translate_ms,
                block_count=len(cur_blocks), active_tier=self.translator_name or "...",
            ))

    def _set_low_priority(self) -> None:
        try:
            import psutil

            psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
        except Exception as exc:  # noqa: BLE001 - best-effort only, never fatal
            logger.warning("pipeline: could not set low process priority (%s)", exc)

    def _build_region_cfg(self, region: Region) -> dict:
        """A per-region cfg copy with the region's preset's layout
        overrides applied (spec section 1A/8.9) -- e.g. a `dialogue`
        region gets stable_ms_for_refine=500/context_lines=3, `subtitle`
        gets stable_ms_for_refine=250, etc. OCR min_score can also be
        overridden per region (Region.min_score)."""
        import copy as _copy

        from gametrans.presets import load_preset

        preset = load_preset(region.preset, self.cfg.get("regions", {}).get("preset_dir", "presets"))
        cfg = _copy.deepcopy(self.cfg)
        layout_cfg = cfg.setdefault("layout", {})
        layout_cfg["stable_ms_for_refine"] = preset.get("stable_ms_for_refine", layout_cfg.get("stable_ms_for_refine", 500))
        layout_cfg["context_lines"] = preset.get("context_lines", layout_cfg.get("context_lines", 3))
        if region.min_score is not None:
            cfg.setdefault("ocr", {})["min_score"] = region.min_score
        return cfg

    def _prepare_lines(self, lines: list[OcrLine], dx: float, dy: float) -> list[OcrLine]:
        """Clean raw OCR lines, apply the profile's text rules, drop text the
        profile says never to translate and shift into frame coordinates."""
        out: list[OcrLine] = []
        for ln in lines:
            text = self._rules.fix(clean_text(ln.text))
            self._review.record(ln.text, text, ln.score)
            if not text or self._rules.should_skip(text):
                continue
            out.append(replace(ln, x1=ln.x1 + dx, y1=ln.y1 + dy, x2=ln.x2 + dx, y2=ln.y2 + dy, text=text))
        return out

    def _settled(self, block: Block, now: float) -> bool:
        """Has the text stopped changing? Visual novels type it out letter by
        letter; a sentence that ends in punctuation needs less waiting."""
        layout_cfg = self.cfg.get("layout", {})
        key = "settle_punct_ms" if block.text.rstrip().endswith(_TERMINAL_PUNCT) else "settle_ms"
        # default 0 so tests with a bare cfg dict translate immediately;
        # load_config() supplies the real values
        wait_ms = float(layout_cfg.get(key, 0))
        return (now - block.stable_since) * 1000.0 >= wait_ms

    def _translate_blocks(self, blocks: list[Block], glossary: dict, now: float) -> list[TranslatedBlock]:
        terms = {**glossary, **self._game_terms()}
        by_term = {" ".join(k.split()).casefold(): v for k, v in terms.items()}
        self._note_speakers(blocks)
        tone = self._tone()
        translated: list[TranslatedBlock] = []
        for block in blocks:
            fixed = self._rules.override(block.text)
            if fixed is None:  # what the user saved wins over built-in tables
                fixed = self.store.override(block.text)
            if fixed is None:
                # a label that IS a glossary term needs no model
                fixed = by_term.get(" ".join(block.text.split()).casefold())
            if fixed is None:
                fixed = translate_interjection(block.text, tone)
            if fixed is not None:
                translated.append(TranslatedBlock(block=block, thai=fixed, final=True))
                continue
            self._remember(block, now)
            entry = self.store.lookup(self._key(block.text))
            if entry is not None:
                translated.append(TranslatedBlock(block=block, thai=entry.thai, final=entry.final))
                continue

            if prepare(block.text, glossary).skip:
                # nothing translatable (pure numbers/symbols) -- show as-is
                self.store.put(block.text, block.text, tier=0, final=True)
                translated.append(TranslatedBlock(block=block, thai=block.text, final=True))
                continue

            if self._settled(block, now):
                self._enqueue_translation(block.text)
            translated.append(TranslatedBlock(block=block, thai=block.text, final=False))
        return translated

    def _remember(self, block: Block, now: float) -> None:
        """Keep the last few finished dialogue lines, as context for the next."""
        if is_dialogue(block.text) and block.text not in self._history and self._settled(block, now):
            # a new tuple each time: the translate thread reads it unlocked
            self._history = (self._history + (block.text,))[-_HISTORY:]

    def _tone(self) -> str:
        # read every time: the setting applies while running
        return tones.normalize(self.cfg.get("llm", {}).get("tone"))

    def _game_terms(self) -> dict:
        return dict(getattr(self.active_profile, "terms", None) or {})

    def _note_speakers(self, blocks: list[Block]) -> None:
        """A name tag listed in the profile, above a line, says who speaks it."""
        known = getattr(self.active_profile, "speakers", None) or {}
        if not known:
            return
        tags = [b for b in blocks if b.text.strip() in known]
        for block in blocks:
            if is_dialogue(block.text):
                above = [t for t in tags if t.y1 < block.y1]
                if above:
                    self._speaker_of[block.text] = known[max(above, key=lambda t: t.y1).text.strip()]

    def _key(self, text: str) -> str:
        history = self._history
        earlier = history[: history.index(text)] if text in history else history
        return cache_key(
            text, earlier, self._tone(), self._speaker_of.get(text), self._game_terms(),
            getattr(self.active_profile, "id", ""),
        )

    def _context(self, batch: list[str]) -> list[tuple[str, str]]:
        """(english, thai) of the dialogue shown before this batch."""
        pairs = []
        for source in self._history:
            entry = None if source in batch else self.store.lookup(self._key(source))
            if entry is not None and entry.thai != source:
                pairs.append((source, entry.thai))
        return pairs

    # ----------------------------------------------------------- translate

    def _enqueue_translation(self, text: str) -> None:
        with self._pending_lock:
            if text in self._pending:
                return
            self._pending.add(text)
        self._translate_queue.put(text)

    def _next_batch(self, waiting: list[str], size: int) -> list[str]:
        """Take up to `size` texts, longest first (dialogue before labels),
        forgetting any that have since left the screen -- including the
        half-typed versions of a sentence."""
        while True:
            try:
                waiting.append(self._translate_queue.get_nowait())
            except queue.Empty:
                break
        visible = self._visible
        gone = [t for t in waiting if t not in visible or self.store.lookup(self._key(t)) is not None]
        if gone:
            with self._pending_lock:
                self._pending.difference_update(gone)
            waiting[:] = [t for t in waiting if t not in gone]
        waiting.sort(key=len, reverse=True)
        batch, waiting[:] = waiting[:size], waiting[size:]
        return batch

    def _fast_translate_loop(self) -> None:
        try:
            translator = self._fast_translator_factory(self.cfg)
        except Exception as exc:  # noqa: BLE001 - no translator must not kill the app
            logger.error("pipeline: translator failed to load: %s", exc)
            return
        self.translator_name = getattr(translator, "name", "translator")
        raw = bool(getattr(translator, "wants_raw_text", False))
        tier = int(getattr(translator, "tier", 1))
        max_batch = int(getattr(translator, "max_batch", 0) or self.cfg.get("fast", {}).get("max_batch", 16))
        glossary = self.store.get_glossary()

        # Back off when the translator keeps failing instead of hammering it
        # (a wrong model path once caused a retry storm every ~100ms).
        consecutive_failures = 0
        waiting: list[str] = []

        while not self._stop_event.is_set():
            if self._watchdog is not None:
                self._watchdog.heartbeat("fast_translate")
            if not waiting:
                try:
                    waiting.append(self._translate_queue.get(timeout=0.05))
                except queue.Empty:
                    continue
            batch = self._next_batch(waiting, max_batch)
            if not batch:
                continue

            prepared = [prepare(t, {} if raw else glossary) for t in batch]
            sources = [p.restore(p.text) if raw else p.text for p in prepared]
            started = time.perf_counter()
            # taken before translating: the setting may change meanwhile
            keys = [self._key(t) for t in batch]
            try:
                if getattr(translator, "wants_context", False):
                    outputs = translator.translate(
                        sources,
                        context=self._context(batch),
                        tone=self._tone(),
                        speakers=[self._speaker_of.get(t) for t in batch],
                        terms=self._game_terms(),
                    )
                else:
                    outputs = translator.translate(sources)
                consecutive_failures = 0
                self.last_translate_ms = (time.perf_counter() - started) * 1000
            except Exception as exc:  # noqa: BLE001 - one failed batch must not kill the loop
                consecutive_failures += 1
                if consecutive_failures <= 3:
                    logger.warning("pipeline: translate failed for a batch (%s)", exc)
                elif consecutive_failures == 4:
                    logger.error("pipeline: translate keeps failing (%s) -- backing off", exc)
                outputs = None
                if consecutive_failures > 3:
                    self._stop_event.wait(min(2.0 * (consecutive_failures - 3), 30.0))

            for i, t in enumerate(batch):
                # store BEFORE clearing `_pending`, so the OCR thread can never
                # see the text as neither stored nor in flight
                if outputs is not None:
                    restored = prepared[i].restore(outputs[i])
                    limits = {"max_ratio": _LLM_MAX_RATIO} if raw else {}
                    result = check_translation(t, restored, **limits)
                    if result.ok:
                        self.store.put(keys[i], restored, tier=tier, final=tier >= 2)
                    else:
                        logger.debug("pipeline: guard rejected output for %r (%s)", t, result.reason)
                        # keep the original for this session only (never
                        # persisted), so it is retried next time
                        self.store.put(keys[i], t, tier=0, final=False)
                with self._pending_lock:
                    self._pending.discard(t)
