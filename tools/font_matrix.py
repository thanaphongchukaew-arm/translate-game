"""OCR accuracy across game and visual-novel fonts.

Renders dialogue boxes, choice buttons and menu labels in every font, then
scores the OCR stack on them (same scoring as eval_ocr.py).

    python tools/font_matrix.py [--fonts DIR] [--out DIR] [--misses]

--fonts: folder of extra .ttf/.otf files (pixel fonts and so on); installed
Windows fonts are always included.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from PySide6 import QtCore, QtGui, QtWidgets  # noqa: E402

from eval_ocr import evaluate  # noqa: E402

SYSTEM_FONTS = (
    "Arial", "Verdana", "Georgia", "Times New Roman", "Trebuchet MS",
    "Comic Sans MS", "Segoe UI", "Calibri", "Consolas", "Courier New",
)
PIXEL_HINTS = ("press start", "silkscreen", "vt323", "pixel", "dotgothic", "tiny", "jersey")
LINES = (
    "I can't believe you're still looking at me like that...",
    "Stop teasing me, I'm already getting horny.",
    "Do you want to stay over and sleep with me tonight?",
    "You pervert! Get out of my room right now.",
    "Her breasts pressed softly against your arm.",
    "I'll be waiting for you after class, okay?",
    "Wait... what exactly did you see yesterday?",
    "My heart is beating so fast, I can't think.",
)
NAMES = ("Yuna", "Nita", "Alice", "Marie")
CHOICES = (("Kiss her gently", "Walk away"), ("Tell the truth", "Say nothing"))
MENU = ("NEW GAME", "LOAD GAME", "SETTINGS", "GALLERY")
# (name, background, panel, text, outline, font px)
STYLES = (
    ("dark", "#1b1a26", "#141320", "#ffffff", None, 30),
    ("light", "#f6cf6a", "#fbe6a8", "#3a2f45", None, 24),
    ("outline", "#5b7f9e", None, "#ffffff", "#101010", 34),
    ("small", "#20242c", "#2b303b", "#d8dce6", None, 20),
)
WIDTH, HEIGHT = 1280, 720


def _draw_text(p: QtGui.QPainter, x: float, y: float, text: str, font, color, outline) -> None:
    if outline is None:
        p.setFont(font)
        p.setPen(QtGui.QColor(color))
        p.drawText(QtCore.QPointF(x, y), text)
        return
    path = QtGui.QPainterPath()
    path.addText(x, y, font, text)
    p.strokePath(path, QtGui.QPen(QtGui.QColor(outline), 5, QtCore.Qt.SolidLine, QtCore.Qt.RoundCap, QtCore.Qt.RoundJoin))
    p.fillPath(path, QtGui.QColor(color))


def _wrap(text: str, metrics: QtGui.QFontMetrics, width: int) -> list[str]:
    lines: list[str] = []
    cur = ""
    for word in text.split():
        cand = f"{cur} {word}".strip()
        if cur and metrics.horizontalAdvance(cand) > width:
            lines.append(cur)
            cur = word
        else:
            cur = cand
    return lines + [cur]


def render(family: str, style, index: int) -> tuple[QtGui.QImage, list[str]]:
    name, bg, panel, color, outline, px = style
    pixel = any(h in family.lower() for h in PIXEL_HINTS)
    font = QtGui.QFont(family)
    font.setPixelSize(px)
    if pixel:
        font.setStyleStrategy(QtGui.QFont.NoAntialias)
    metrics = QtGui.QFontMetrics(font)

    image = QtGui.QImage(WIDTH, HEIGHT, QtGui.QImage.Format_RGB32)
    image.fill(QtGui.QColor(bg))
    p = QtGui.QPainter(image)
    if not pixel:
        p.setRenderHint(QtGui.QPainter.TextAntialiasing)
    truth: list[str] = []

    # scenery behind the text, so detection has something to reject
    for i in range(14):
        shade = QtGui.QColor(bg).lighter(105 + (i * 7) % 40)
        p.fillRect(60 + i * 87, 40 + (i * 53) % 200, 60, 90 + (i * 31) % 120, shade)

    def box(rect: QtCore.QRect) -> None:
        if panel:
            p.fillRect(rect, QtGui.QColor(panel))

    for i, label in enumerate(MENU[:3] if index % 2 else MENU[1:]):
        w = metrics.horizontalAdvance(label)
        rect = QtCore.QRect(40 + i * 420, 20, w + 40, px + 24)
        box(rect)
        _draw_text(p, rect.x() + 20, rect.y() + metrics.ascent() + 10, label, font, color, outline)
        truth.append(label)

    for i, choice in enumerate(CHOICES[index % len(CHOICES)]):
        rect = QtCore.QRect(340, 190 + i * (px * 2 + 28), 600, px * 2)
        box(rect)
        w = metrics.horizontalAdvance(choice)
        _draw_text(p, rect.center().x() - w / 2, rect.center().y() + metrics.ascent() / 2 - 2,
                   choice, font, color, outline)
        truth.append(choice)

    speaker = NAMES[index % len(NAMES)]
    tag = QtCore.QRect(80, 420, metrics.horizontalAdvance(speaker) + 60, px + 28)
    box(tag)
    _draw_text(p, tag.x() + 30, tag.y() + metrics.ascent() + 12, speaker, font, color, outline)
    truth.append(speaker)

    dialogue = QtCore.QRect(80, tag.bottom() + 16, 1120, HEIGHT - tag.bottom() - 36)
    box(dialogue)
    text = LINES[index % len(LINES)] + " " + LINES[(index + 3) % len(LINES)]
    y = dialogue.y() + 24 + metrics.ascent()
    for line in _wrap(text, metrics, dialogue.width() - 80):
        _draw_text(p, dialogue.x() + 40, y, line, font, color, outline)
        y += int(px * 1.5)
    truth.append(text)
    p.end()
    return image, truth


def load_families(folder: Path | None) -> list[str]:
    families = [f for f in SYSTEM_FONTS if f in QtGui.QFontDatabase.families()]
    for path in sorted(folder.glob("*.[ot]tf")) if folder else []:
        font_id = QtGui.QFontDatabase.addApplicationFont(str(path))
        if font_id < 0:
            print("could not load", path.name)
            continue
        families.append(QtGui.QFontDatabase.applicationFontFamilies(font_id)[0])
    return families


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--fonts")
    ap.add_argument("--out", default=str(Path(tempfile.gettempdir()) / "gametrans_fonts"))
    ap.add_argument("--misses", action="store_true")
    args = ap.parse_args()
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])  # noqa: F841
    out = Path(args.out)
    totals = []
    for n, family in enumerate(load_families(Path(args.fonts) if args.fonts else None)):
        folder = out / family.replace(" ", "_")
        folder.mkdir(parents=True, exist_ok=True)
        truth = {}
        for s, style in enumerate(STYLES):
            image, expected = render(family, style, n + s)
            image.save(str(folder / f"{style[0]}.png"))
            truth[f"{style[0]}.png"] = expected
        (folder / "truth.json").write_text(json.dumps(truth, ensure_ascii=False, indent=1), encoding="utf-8")
        res = evaluate(folder, {})
        totals.append(res)
        print(f"{family:24s} char={res['char']:.4f} word={res['word']:.4f} "
              f"exact={res['exact']}/{res['total']} median_ms={res['median_ms']:.0f}")
        if args.misses:
            for miss in res["misses"]:
                print("     ", miss)
    print(
        f"\n{len(totals)} fonts: char={sum(r['char'] for r in totals) / len(totals):.4f} "
        f"word={sum(r['word'] for r in totals) / len(totals):.4f} "
        f"exact={sum(r['exact'] for r in totals)}/{sum(r['total'] for r in totals)}"
    )


if __name__ == "__main__":
    main()
