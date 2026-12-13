"""Text detection + recognition tuned for game fonts (pixel fonts and
visual-novel dialogue fonts).

The pipeline is detect -> join each text row -> recognize the whole row:

1. The detector returns word-sized boxes. Pixel/monospace fonts have wide
   gaps after punctuation, so reading box by box loses word order and drops
   spaces. Boxes on one row are joined first, but only when the background
   between them matches -- two buttons side by side stay separate.
2. Each row is scaled down to `_REC_H` pixels before recognition. Large
   pixel-art glyphs are read far worse at native size ("g" as "9").
3. Readings are cached by crop content, so unchanged lines cost nothing on
   the next frame.

Measured on the screenshots in tests/fixtures/rec (see DECISIONS.md).

Provider: DirectML (onnxruntime-directml), falling back to CPU.
`use_cls` is off: game text is essentially never rotated.
"""
from __future__ import annotations

import logging
import re
from collections import OrderedDict
from dataclasses import replace
from pathlib import Path
from typing import Any, Optional

import cv2
import numpy as np

from gametrans.layout import OcrLine

logger = logging.getLogger("gametrans.ocr")

_engine_cache: dict[tuple, Any] = {}
_text_cache: "OrderedDict[tuple, tuple[str, float]]" = OrderedDict()
_TEXT_CACHE_MAX = 1024

DEFAULT_REC_MODEL = "models/ocr/v6/PP-OCRv6_rec_medium.onnx"
_REC_H = 32
_RETRY_H = (48, 24)
# a letter stuck to digits ("S00" for "800") marks a doubtful reading
_MIXED_RE = re.compile(r"(?<![A-Za-z])[SsOoBlI]\d{2,}|\d[SsOoBlI]\d")
_DET_SIDE = 1280
# margin added to a row before recognition: the detector cuts some rows so
# tight that "lower" reads as "Tower"
_PAD = 0.12

# row joining (all relative to text height)
_ROW_MIN_OVERLAP = 0.6   # of the shorter box
_ROW_MAX_H_RATIO = 1.8   # "seen" has no ascenders/descenders: much shorter box
_ROW_MAX_GAP = 1.8       # monospace fonts leave ~1.4 after a comma
_BG_MAX_DIST = 40.0      # colour distance that still counts as "same panel"
_DIVIDER_FRAC = 0.85     # a column this different from bg is a border line
_BREAK_DIST = 20.0      # a dark scene is this close to a dark button, no closer
_BREAK_FRAC = 0.5        # a pixel row this different between two text rows splits them


def _create_engine(provider: str, rec_model_path: Optional[str]):
    from rapidocr_onnxruntime import RapidOCR

    # det_limit_type "max" stops the detector from scaling our already
    # downsized frame back up
    kwargs: dict[str, Any] = {"det_limit_type": "max"}
    if rec_model_path and Path(rec_model_path).exists():
        kwargs["rec_model_path"] = str(rec_model_path)
    elif rec_model_path:
        logger.warning("ocr: recognition model %s not found -- using the bundled one (less accurate)", rec_model_path)
    if provider == "cuda":
        kwargs.update({"det_use_cuda": True, "rec_use_cuda": True})
    elif provider == "directml":
        kwargs.update({"det_use_dml": True, "rec_use_dml": True})
    return RapidOCR(**kwargs)


def get_engine(provider: str = "auto", rec_model_path: Optional[str] = DEFAULT_REC_MODEL):
    """Returns (engine, active_provider). `auto` tries DirectML, then CPU."""
    key = (provider, rec_model_path)
    if key not in _engine_cache:
        first = "directml" if provider == "auto" else provider
        try:
            _engine_cache[key] = (_create_engine(first, rec_model_path), first)
        except Exception as exc:  # noqa: BLE001 - must fall back to CPU, never crash
            if first == "cpu":
                raise
            logger.warning("ocr: provider %s failed (%s) -- using cpu", first, exc)
            _engine_cache[key] = (_create_engine("cpu", rec_model_path), "cpu")
    return _engine_cache[key]


def get_active_provider(provider: str = "auto") -> str:
    return get_engine(provider)[1]


def run_ocr(image: "np.ndarray", cfg: Optional[dict] = None, provider: str = "auto") -> list[OcrLine]:
    """OCR a BGR image into one OcrLine per text row (per panel), each
    carrying the background and text colours found under it."""
    ocr_cfg = cfg.get("ocr", {}) if isinstance(cfg, dict) else {}
    min_score = float(ocr_cfg.get("min_score", 0.6))
    min_box_h = float(ocr_cfg.get("min_box_h", 8))
    det_side = int(ocr_cfg.get("det_side", _DET_SIDE))
    engine, _ = get_engine(
        ocr_cfg.get("provider", provider), ocr_cfg.get("rec_model_path", DEFAULT_REC_MODEL)
    )

    height, width = image.shape[:2]
    scale = min(1.0, det_side / max(height, width))
    small = image
    if scale < 1.0:
        small = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    found, _elapse = engine.text_det(small)
    if found is None or len(found) == 0:
        return []
    boxes = []
    for quad in found:
        x1 = max(0, int(quad[:, 0].min() / scale))
        y1 = max(0, int(quad[:, 1].min() / scale))
        x2 = min(width, int(round(quad[:, 0].max() / scale)))
        y2 = min(height, int(round(quad[:, 1].max() / scale)))
        if x2 - x1 >= 3 and y2 - y1 >= min_box_h:
            boxes.append((x1, y1, x2, y2))

    rows = join_rows(image, boxes)
    lines: list[OcrLine] = []
    for (x1, y1, x2, y2), (text, score) in zip(rows, _recognize(engine, image, rows)):
        if not text.strip() or score < min_score:
            continue
        bg, fg = box_colors(image, (x1, y1, x2, y2))
        lines.append(OcrLine(float(x1), float(y1), float(x2), float(y2), text, float(score), bg=bg, fg=fg))
    # only rows that read as text count: the detector also boxes bits of scenery
    read = [(int(ln.x1), int(ln.y1), int(ln.x2), int(ln.y2)) for ln in lines]
    return [replace(ln, break_above=_break_above(image, read, box)) for ln, box in zip(lines, read)]


def _resize_to(crop: "np.ndarray", target: int) -> "np.ndarray":
    h, w = crop.shape[:2]
    if h <= target:
        return crop
    return cv2.resize(crop, (max(1, round(w * target / h)), target), interpolation=cv2.INTER_AREA)


def _second_opinion(engine, crop: "np.ndarray", first: tuple[str, float]) -> tuple[str, float]:
    """Re-read a doubtful row at other scales; keep the reading with the
    fewest letter/digit mixtures."""
    best = first
    for target in _RETRY_H:
        res, _elapse = engine.text_rec([_resize_to(crop, target)])
        cand = (res[0][0], float(res[0][1]))
        if len(cand[0]) >= len(first[0]) - 2 and len(_MIXED_RE.findall(cand[0])) < len(_MIXED_RE.findall(best[0])):
            best = cand
    return best


def _recognize(engine, image: "np.ndarray", rows: list[tuple[int, int, int, int]]) -> list[tuple[str, float]]:
    out: list[Optional[tuple[str, float]]] = [None] * len(rows)
    height, width = image.shape[:2]
    todo: list[tuple[int, tuple, "np.ndarray"]] = []
    for i, (x1, y1, x2, y2) in enumerate(rows):
        p = round((y2 - y1) * _PAD)
        full = image[max(0, y1 - p):min(height, y2 + p), max(0, x1 - p):min(width, x2 + p)]
        crop = _resize_to(full, _REC_H)
        key = (id(engine), crop.shape, hash(crop.tobytes()))
        hit = _text_cache.get(key)
        if hit is not None:
            _text_cache.move_to_end(key)
            out[i] = hit
        else:
            todo.append((i, key, crop, full))
    if todo:
        results, _elapse = engine.text_rec([crop for _i, _k, crop, _full in todo])
        for (i, key, _crop, full), res in zip(todo, results):
            reading = (res[0], float(res[1]))
            if _MIXED_RE.search(reading[0]):
                reading = _second_opinion(engine, full, reading)
            out[i] = _text_cache[key] = reading
        while len(_text_cache) > _TEXT_CACHE_MAX:
            _text_cache.popitem(last=False)
    return out  # type: ignore[return-value]


def _ring_median(image: "np.ndarray", box) -> "np.ndarray":
    """Median colour of the box border: the panel the text sits on."""
    x1, y1, x2, y2 = box
    crop = image[y1:y2, x1:x2]
    t = max(1, min(3, (y2 - y1) // 10))
    ring = np.concatenate([
        crop[:t].reshape(-1, 3), crop[-t:].reshape(-1, 3),
        crop[:, :t].reshape(-1, 3), crop[:, -t:].reshape(-1, 3),
    ])
    return np.median(ring, axis=0)


def box_colors(image: "np.ndarray", box) -> tuple[tuple[int, int, int], tuple[int, int, int]]:
    """(background, text) colours of a text box, both RGB."""
    x1, y1, x2, y2 = box
    bg = _ring_median(image, box)
    pixels = image[y1:y2:2, x1:x2:2].reshape(-1, 3).astype(np.float32)
    dist = np.linalg.norm(pixels - bg, axis=1)
    peak = float(np.percentile(dist, 98)) if len(dist) else 0.0
    if peak < 30:
        fg = np.array([255, 255, 255]) if bg.mean() < 128 else np.array([0, 0, 0])
    else:
        fg = np.median(pixels[dist >= 0.7 * peak], axis=0)
    return (
        (int(bg[2]), int(bg[1]), int(bg[0])),
        (int(fg[2]), int(fg[1]), int(fg[0])),
    )


def _same_panel(image: "np.ndarray", a, b) -> bool:
    """False when a and b sit on different panels, or a border line runs
    between them."""
    bg_a, bg_b = _ring_median(image, a), _ring_median(image, b)
    if np.linalg.norm(bg_a - bg_b) > _BG_MAX_DIST:
        return False
    left, right = (a, b) if a[0] <= b[0] else (b, a)
    x1, x2 = left[2], right[0]
    if x2 - x1 < 2:
        return True
    y1, y2 = max(a[1], b[1]), min(a[3], b[3])
    gap = image[y1:y2, x1:x2].astype(np.float32)
    off = np.linalg.norm(gap - bg_a, axis=2) > _BG_MAX_DIST
    if off.mean(axis=0).max() > _DIVIDER_FRAC:
        return False
    return float(np.linalg.norm(np.median(gap.reshape(-1, 3), axis=0) - bg_a)) <= _BG_MAX_DIST


def _break_above(image: "np.ndarray", rows, box) -> bool:
    """True when the space between `box` and the row above it is not all panel:
    two stacked buttons of one colour, with the scene showing in between."""
    x1, y1, x2, _y2 = box
    above = [r for r in rows if r[3] < y1 and min(r[2], x2) > max(r[0], x1)]
    if not above:
        return False
    upper = max(above, key=lambda r: r[3])
    gap = image[upper[3]:y1, max(x1, upper[0]):min(x2, upper[2])].astype(np.float32)
    off = np.linalg.norm(gap - _ring_median(image, box), axis=2) > _BREAK_DIST
    return bool(off.mean(axis=1).max() > _BREAK_FRAC)


def join_rows(image: "np.ndarray", boxes: list[tuple[int, int, int, int]]) -> list[tuple[int, int, int, int]]:
    """Merge word boxes that belong to the same text row on the same panel."""
    rows = sorted(boxes)
    merged = True
    while merged:
        merged = False
        for i in range(len(rows)):
            for j in range(i + 1, len(rows)):
                a, b = rows[i], rows[j]
                ha, hb = a[3] - a[1], b[3] - b[1]
                if min(a[3], b[3]) - max(a[1], b[1]) < _ROW_MIN_OVERLAP * min(ha, hb):
                    continue
                if max(ha, hb) > _ROW_MAX_H_RATIO * min(ha, hb):
                    continue
                if max(a[0], b[0]) - min(a[2], b[2]) > _ROW_MAX_GAP * max(ha, hb):
                    continue
                if not _same_panel(image, a, b):
                    continue
                rows[i] = (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))
                del rows[j]
                merged = True
                break
            if merged:
                break
    return sorted(rows, key=lambda r: (r[1], r[0]))
