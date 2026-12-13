"""Click-through, capture-excluded overlay window that draws translated
Thai text over the original English at the same screen position (display
mode A, spec section 3A). This module (along with app.py, ui_*.py,
platform_win.py) is exempt from the "no PySide6 in core modules" rule.

Coordinate math (spec section 8.8, the most commonly-botched part of this
kind of app): FrameResult block coordinates are in CAPTURE-pixel space
(the region that was actually grabbed). The overlay window covers the
monitor in its own pixel space, which can differ from the capture
resolution (DPI scaling, or the overlay window not being an exact 1:1
match). Every paint recomputes sx = overlay_width / capture_width,
sy = overlay_height / capture_height -- never assumes 1.0.
"""
from __future__ import annotations

from PySide6 import QtCore, QtGui, QtWidgets

from gametrans.pipeline import FrameResult
from gametrans.platform_win import MonitorInfo, exclude_from_capture, make_click_through
from gametrans.thai_wrap import wrappable
from gametrans.translate_llm import is_dialogue


# Thai stacks vowels and tone marks above the line, so it needs a slightly
# smaller size than the Latin text it replaces to fit the same line pitch
_FONT_PER_LINE_H = 0.8
_WRAP_FLAGS = int(QtCore.Qt.TextWordWrap)
_ONE_LINE_SHRINK = 0.7


def fit_font_and_rect(
    fit_cache: dict,
    block_id: int,
    text: str,
    base_rect: QtCore.QRectF,
    font_name: str,
    min_font_px: int,
    max_font_px: int = 0,
    align: int = int(QtCore.Qt.AlignCenter),
) -> tuple[int, QtCore.QRectF]:
    """Shrinks the font (down to min_font_px) so `text` word-wraps inside
    base_rect; if it still doesn't fit at the minimum size, grows the rect
    instead of letting Qt clip the overflow (spec section 13). `max_font_px`
    is the original line height, so the translation looks the size of the
    text it replaces. `text` must already be wrappable (thai_wrap)."""
    geometry = (base_rect.x(), base_rect.y(), base_rect.width(), base_rect.height())
    cached = fit_cache.get(block_id)
    if cached is not None and cached[0] == (text, geometry, font_name):
        return cached[1], cached[2]

    start_px = int(min(base_rect.height() * 0.85, 56 + base_rect.height() * 0.1))
    if max_font_px:
        start_px = min(start_px, max_font_px)
    start_px = max(start_px, min_font_px)
    font = QtGui.QFont(font_name)
    chosen_px = min_font_px
    bounds = None
    sizes = range(start_px, min_font_px - 1, -1)
    if align == int(QtCore.Qt.AlignCenter) and "\n" not in text:
        for px in range(start_px, max(int(start_px * _ONE_LINE_SHRINK), min_font_px) - 1, -1):
            font.setPixelSize(px)
            metrics = QtGui.QFontMetrics(font)
            # ICU break marks are zero width, so this is the unbroken width
            if metrics.horizontalAdvance(text) <= base_rect.width() and metrics.height() <= base_rect.height():
                sizes = range(px, px - 1, -1)
                break
    for px in sizes:
        font.setPixelSize(px)
        bounds = QtGui.QFontMetrics(font).boundingRect(
            QtCore.QRect(0, 0, max(int(base_rect.width()), 1), 100000), _WRAP_FLAGS | align, text
        )
        chosen_px = px
        # width counts too: a word wider than the box overflows sideways
        if bounds.height() <= base_rect.height() and bounds.width() <= base_rect.width() + 1:
            break

    rect = QtCore.QRectF(base_rect)
    if bounds is not None and bounds.width() > rect.width() + 1:
        extra = bounds.width() - rect.width()
        if align & int(QtCore.Qt.AlignLeft):
            rect.adjust(0, 0, extra, 0)
        else:
            rect.adjust(-extra / 2, 0, extra / 2, 0)
    if bounds is not None and bounds.height() > rect.height():
        rect.setHeight(float(bounds.height()))

    fit_cache[block_id] = ((text, geometry, font_name), chosen_px, rect)
    return chosen_px, rect


def _colors(block) -> tuple[QtGui.QColor, QtGui.QColor]:
    """The game's own panel and text colours, so the translation blends in
    (speaker colours, yellow thoughts, ...). Falls back to white on dark."""
    bg = QtGui.QColor(*(block.bg or (12, 12, 18)))
    fg = QtGui.QColor(*(block.fg or (255, 255, 255)))
    if abs(fg.lightness() - bg.lightness()) < 60:
        fg = QtGui.QColor(255, 255, 255) if bg.lightness() < 128 else QtGui.QColor(0, 0, 0)
    return bg, fg


def draw_translation(
    painter: QtGui.QPainter, fit_cache: dict, tb, sx: float, sy: float,
    font_name: str, min_font_px: int, x_off: float = 0.0, y_off: float = 0.0,
) -> None:
    """Paint one block's Thai over its original English. Nothing is painted
    while the translation is pending (or identical to the source), so the
    game's own text stays readable."""
    block = tb.block
    if not tb.thai or tb.thai == block.text:
        return
    base = QtCore.QRectF(
        x_off + block.x1 * sx, y_off + block.y1 * sy,
        max((block.x2 - block.x1) * sx, 1.0), max((block.y2 - block.y1) * sy, 1.0),
    )
    # paragraphs read left-aligned from the top like the original; a single
    # label (button, name plate) stays centred
    # a two-line item name is still a label: centre it, keep it on one line
    paragraph = "\n" in block.text and is_dialogue(" ".join(block.text.split()))
    align = int(QtCore.Qt.AlignLeft | QtCore.Qt.AlignTop) if paragraph else int(QtCore.Qt.AlignCenter)
    text = wrappable(tb.thai)
    max_px = int(block.line_h * sy * _FONT_PER_LINE_H)
    font_px, rect = fit_font_and_rect(
        fit_cache, block.id, text, base, font_name, min_font_px, max_px, align
    )
    font = QtGui.QFont(font_name)
    font.setPixelSize(font_px)
    bg, fg = _colors(block)
    pad = max(2.0, block.line_h * sy * 0.12)
    # OCR boxes often stop short of a sentence's last dots, which would peek
    # out beside the translation
    sentence = paragraph or block.text.rstrip()[-1:] in ".!?…"
    pad_right = max(pad, block.line_h * sx * 0.75) if sentence else pad
    painter.fillRect(rect.united(base).adjusted(-pad, -pad, pad_right, pad), bg)
    painter.setFont(font)
    painter.setPen(fg)
    painter.drawText(rect, _WRAP_FLAGS | align, text)


class OverlayWindow(QtWidgets.QWidget):
    def __init__(self, monitor: MonitorInfo, font_name: str = "Leelawadee UI", min_font_px: int = 11) -> None:
        super().__init__()
        self._monitor = monitor
        self._font_name = font_name
        self._default_font = font_name
        self._min_font_px = min_font_px
        self._frame: FrameResult | None = None
        # Per-block cache of the fitted (font_px, expanded_rect) for the
        # last text drawn there, keyed by block id -- spec section 13:
        # "แคชผลคำนวณขนาดฟอนต์ต่อบล็อก" (recomputing a font-fit via
        # QFontMetrics on every repaint for every block would be wasteful;
        # only redo it when that block's text actually changes).
        self._fit_cache: dict = {}

        self.setWindowFlags(
            QtCore.Qt.FramelessWindowHint
            | QtCore.Qt.WindowStaysOnTopHint
            | QtCore.Qt.Tool
            | QtCore.Qt.WindowTransparentForInput
        )
        self.setAttribute(QtCore.Qt.WA_TranslucentBackground)
        self.setAttribute(QtCore.Qt.WA_ShowWithoutActivating)
        self.setGeometry(monitor.left, monitor.top, monitor.width, monitor.height)

    def showEvent(self, event: QtGui.QShowEvent) -> None:  # noqa: N802 - Qt override
        super().showEvent(event)
        hwnd = int(self.winId())
        make_click_through(hwnd)
        if not exclude_from_capture(hwnd):
            # Caller should already have a fallback strategy in this case
            # (spec section 15) -- overlay.py just can't guarantee it here.
            pass

    def update_frame(self, frame: FrameResult) -> None:
        """Qt slot. MUST only be called on the GUI thread -- connect the
        pipeline's on_frame callback to this via a queued Qt signal, never
        call it directly from the capture/translate threads."""
        self._frame = frame
        font_name = frame.font or self._default_font
        if font_name != self._font_name:
            self._font_name = font_name
            self._fit_cache.clear()
        self.update()

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:  # noqa: N802 - Qt override
        frame = self._frame
        if frame is None or not frame.blocks:
            return

        sx = self.width() / max(frame.capture_width, 1)
        sy = self.height() / max(frame.capture_height, 1)

        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        try:
            for tb in frame.blocks:
                self._draw_block(painter, tb, sx, sy)
        finally:
            painter.end()

    def _draw_block(self, painter: QtGui.QPainter, tb, sx: float, sy: float) -> None:
        draw_translation(painter, self._fit_cache, tb, sx, sy, self._font_name, self._min_font_px)
