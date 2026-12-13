"""Type dialogue out letter by letter, as visual novels do, into the real
Pipeline and measure how long after the last letter the full translation is
on screen, and how many half-typed sentences reached the translator.

    python tools/typewriter_latency.py [--cps 40]
"""
from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np  # noqa: E402
from PySide6 import QtCore, QtGui, QtWidgets  # noqa: E402

from e2e_screenshots import Screen  # noqa: E402
from gametrans.config import load_config  # noqa: E402
from gametrans.pipeline import Pipeline, _default_translator_factory  # noqa: E402
from gametrans.platform_win import MonitorInfo  # noqa: E402
from gametrans.store import Store  # noqa: E402

SENTENCES = (
    "I can't believe you're still looking at me like that...",
    "Do you want to stay over and sleep with me tonight?",
    "Stop teasing me, I'm already getting horny, you pervert.",
    "Her breasts pressed softly against your arm as she leaned in.",
    "Wait, what exactly did you see in my room yesterday?",
    "Fine. But you have to promise not to tell anyone about this",
)


def frame_with(lines: list[str]) -> np.ndarray:
    image = QtGui.QImage(1920, 1080, QtGui.QImage.Format_RGB32)
    image.fill(QtGui.QColor("#1b1a26"))
    p = QtGui.QPainter(image)
    p.fillRect(QtCore.QRect(200, 750, 1520, 280), QtGui.QColor("#141320"))
    font = QtGui.QFont("Verdana")
    font.setPixelSize(36)
    p.setFont(font)
    p.setPen(QtGui.QColor("#ffffff"))
    for i, line in enumerate(lines):
        p.drawText(260, 830 + i * 56, line)
    p.end()
    buf = np.frombuffer(image.constBits(), np.uint8).reshape(1080, 1920, 4)
    return buf[:, :, :3].copy()


def wrap(text: str, width: int = 44) -> list[str]:
    lines = [""]
    for word in text.split():
        cand = f"{lines[-1]} {word}".strip()
        if len(cand) > width:
            lines.append(word)
        else:
            lines[-1] = cand
    return lines


def reveal(lines: list[str], count: int) -> list[str]:
    out = []
    for line in lines:
        out.append(line[:max(count, 0)])
        count -= len(line)
    return out


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--cps", type=float, default=40.0, help="typing speed, characters per second")
    args = ap.parse_args()
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])  # noqa: F841
    cfg = load_config(user_path=ROOT / "config.user.json", default_path=ROOT / "config.default.json")
    scratch = Path(tempfile.mkdtemp())
    # copies: Pipeline.stop() saves the store, glossary included
    shutil.copy(ROOT / "glossary.json", scratch / "glossary.json")
    store = Store(scratch / "overrides.json", scratch / "glossary.json", scratch / "cache.json")
    store.load()

    asked: list[str] = []

    def factory(c):
        translator = _default_translator_factory(c)
        inner = translator.translate

        def recording(texts, **kwargs):
            asked.extend(texts)
            return inner(texts, **kwargs)

        translator.translate = recording
        return translator

    screen = Screen()
    screen.frame = frame_with([])
    pipe = Pipeline(
        cfg, on_frame=lambda r: None, on_status=lambda s: None, store=store,
        capture_factory=lambda monitor, c: screen, profile_selector=lambda c: None,
        fast_translator_factory=factory,
    )
    pipe.start(MonitorInfo(0, 0, 0, 1920, 1080, 1.0, True, "TEST"))
    times = []
    try:
        deadline = time.monotonic() + 120
        while not pipe.translator_name and time.monotonic() < deadline:
            time.sleep(0.1)
        print("translator:", pipe.translator_name)
        for sentence in SENTENCES:
            screen.frame = frame_with([])
            time.sleep(0.4)
            lines = wrap(sentence)
            total = sum(len(line) for line in lines)
            frames = [frame_with(reveal(lines, n)) for n in range(1, total + 1)]
            before = len(asked)
            start = time.perf_counter()
            for n, frame in enumerate(frames):
                screen.frame = frame
                time.sleep(max(0.0, start + (n + 1) / args.cps - time.perf_counter()))
            typed = time.perf_counter()
            got = None
            while time.perf_counter() - typed < 10:
                result = pipe.snapshot()
                for tb in result.blocks if result else ():
                    if " ".join(tb.block.text.split()) == sentence and tb.final:
                        got = tb.thai
                if got:
                    break
                time.sleep(0.005)
            took = (time.perf_counter() - typed) * 1000
            partial = len(asked) - before - 1
            seen = [" ".join(b.block.text.split()) for b in (pipe.snapshot().blocks if pipe.snapshot() else ())]
            if got:
                times.append(took)
                print(f"{took:5.0f} ms  +{partial} partial  {sentence}\n          {got}")
            else:
                print(f"TIMEOUT  {sentence}\n          on screen: {seen}")
        if times:
            ordered = sorted(times)
            print(f"\nlast letter -> translation: median {ordered[len(ordered) // 2]:.0f} ms, max {ordered[-1]:.0f} ms")
    finally:
        pipe.stop()


if __name__ == "__main__":
    main()
