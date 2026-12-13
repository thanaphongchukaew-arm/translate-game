"""End-to-end check with the real Pipeline, OCR and translator: feed it
screenshots as if they were the screen, time each until its translation is
complete, and save the picture with the Thai drawn over it.

    python tools/e2e_screenshots.py [folder] [--out DIR] [--fresh]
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

import cv2  # noqa: E402
from PySide6 import QtGui, QtWidgets  # noqa: E402

from gametrans.config import load_config  # noqa: E402
from gametrans.overlay import draw_translation  # noqa: E402
from gametrans.pipeline import Pipeline  # noqa: E402
from gametrans.platform_win import MonitorInfo  # noqa: E402
from gametrans.profiles import load_all_profiles  # noqa: E402
from gametrans.store import Store  # noqa: E402


class Screen:
    """A capture backend that shows whatever frame the test puts up."""

    def __init__(self) -> None:
        self.frame = None

    def grab(self, left, top, width, height):
        return self.frame

    def close(self) -> None:
        pass


def complete(result, pipe) -> bool:
    return all(pipe.store.lookup(b.block.text) is not None or b.final for b in result.blocks)


def render(image, result, path: Path) -> None:
    h, w = image.shape[:2]
    canvas = QtGui.QImage(image.data, w, h, 3 * w, QtGui.QImage.Format_BGR888).convertToFormat(
        QtGui.QImage.Format_RGB32
    )
    painter = QtGui.QPainter(canvas)
    cache: dict = {}
    for tb in result.blocks:
        draw_translation(painter, cache, tb, 1.0, 1.0, result.font or "Leelawadee UI", 11)
    painter.end()
    canvas.save(str(path))


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", nargs="?", default=str(ROOT / "tests" / "fixtures" / "rec"))
    ap.add_argument("--out", default=str(Path(tempfile.gettempdir()) / "gametrans_e2e"))
    args = ap.parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])  # noqa: F841

    cfg = load_config(user_path=ROOT / "config.user.json", default_path=ROOT / "config.default.json")
    scratch = Path(tempfile.mkdtemp())
    # never read or write the user's real cache from a test run
    # copies: Pipeline.stop() saves the store, glossary included
    shutil.copy(ROOT / "glossary.json", scratch / "glossary.json")
    store = Store(scratch / "overrides.json", scratch / "glossary.json", scratch / "cache.json")
    store.load()
    profile = load_all_profiles(ROOT / "profiles")["rec"]
    screen = Screen()
    pipe = Pipeline(
        cfg, on_frame=lambda r: None, on_status=lambda s: None, store=store,
        capture_factory=lambda monitor, c: screen, profile_selector=lambda c: profile,
    )
    files = sorted(Path(args.folder).glob("*.png"), key=lambda p: (len(p.stem), p.stem))
    monitor = MonitorInfo(0, 0, 0, 1920, 1080, 1.0, True, "TEST")
    pipe.start(monitor)
    try:
        deadline = time.monotonic() + 120
        while not pipe.translator_name and time.monotonic() < deadline:
            time.sleep(0.1)
        print("translator:", pipe.translator_name)
        times = []
        for path in files:
            image = cv2.imread(str(path))
            seen = pipe.snapshot().frame_id if pipe.snapshot() else 0
            started = time.perf_counter()
            screen.frame = image
            result = None
            while time.perf_counter() - started < 20:
                current = pipe.snapshot()
                if current and current.frame_id > seen and current.frame_image is image and complete(current, pipe):
                    result = current
                    break
                time.sleep(0.005)
            took = (time.perf_counter() - started) * 1000
            if result is None:
                print(f"\n=== {path.name}: TIMEOUT")
                continue
            # let the frame carrying the last translation be emitted
            time.sleep(0.08)
            latest = pipe.snapshot()
            if latest.frame_image is image:
                result = latest
            times.append(took)
            print(f"\n=== {path.name}  {took:.0f} ms")
            for tb in result.blocks:
                flat = " ".join(tb.block.text.split())
                mark = "!! NOT TRANSLATED" if tb.thai == tb.block.text else tb.thai
                print(f"  {flat}  ->  {mark}")
            render(image, result, out_dir / path.name)
        if times:
            ordered = sorted(times)
            print(f"\nscreen change -> full translation: median {ordered[len(ordered) // 2]:.0f} ms, max {ordered[-1]:.0f} ms")
        print("rendered to", out_dir)
    finally:
        pipe.stop()


if __name__ == "__main__":
    main()
