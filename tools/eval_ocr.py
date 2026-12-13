"""Score the OCR stack against screenshots with a truth.json beside them.

    python tools/eval_ocr.py [folder] [--misses] [--det-side N]

truth.json maps image file name -> list of strings visible in it. Each string
is compared with its closest recognized block.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import cv2  # noqa: E402

from gametrans.layout import OcrLine, merge_lines  # noqa: E402
from gametrans.ocr import run_ocr  # noqa: E402
from gametrans.ocr_post import clean_text  # noqa: E402


def distance(a, b) -> int:
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[-1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def read_blocks(image, cfg: dict) -> list[str]:
    lines = [
        OcrLine(ln.x1, ln.y1, ln.x2, ln.y2, clean_text(ln.text), ln.score, ln.bg, ln.fg)
        for ln in run_ocr(image, cfg)
    ]
    return [b.text for b in merge_lines(lines)]


def evaluate(folder: Path, cfg: dict) -> dict:
    truth = json.loads((folder / "truth.json").read_text(encoding="utf-8"))
    chars = char_err = words = word_err = exact = total = 0
    misses, times = [], []
    for name, expected in truth.items():
        image = cv2.imread(str(folder / name))
        started = time.perf_counter()
        blocks = [norm(t) for t in read_blocks(image, cfg)]
        times.append((time.perf_counter() - started) * 1000)
        for want in map(norm, expected):
            best = min(blocks, key=lambda got: distance(want, got), default="")
            total += 1
            chars += len(want)
            char_err += min(distance(want, best), len(want))
            words += len(want.split())
            word_err += min(distance(want.split(), best.split()), len(want.split()))
            if best == want:
                exact += 1
            else:
                misses.append((name, want, best))
    return {
        "char": 1 - char_err / max(chars, 1),
        "word": 1 - word_err / max(words, 1),
        "exact": exact,
        "total": total,
        "median_ms": sorted(times)[len(times) // 2],
        "misses": misses,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", nargs="?", default="tests/fixtures/rec")
    ap.add_argument("--misses", action="store_true")
    ap.add_argument("--det-side", type=int)
    args = ap.parse_args()
    cfg = {"ocr": {"det_side": args.det_side}} if args.det_side else {}
    res = evaluate(Path(args.folder), cfg)
    print(
        f"char={res['char']:.4f} word={res['word']:.4f} "
        f"exact={res['exact']}/{res['total']} median_ms={res['median_ms']:.0f}"
    )
    if args.misses:
        for miss in res["misses"]:
            print("  ", miss)


if __name__ == "__main__":
    main()
