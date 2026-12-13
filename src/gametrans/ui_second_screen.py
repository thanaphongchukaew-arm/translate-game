"""Display modes B (mirror) and C (panel) on a second monitor, spec
section 3A. Both pull from Pipeline.snapshot() on their own QTimer instead
of reacting to every on_frame signal, so their render rate (mirror_fps) is
decoupled from the OCR loop's rate and can never slow it down.
"""
from __future__ import annotations

import time

from PySide6 import QtCore, QtGui, QtWidgets

from gametrans.overlay import draw_translation
from gametrans.pipeline import FrameResult, Pipeline
from gametrans.platform_win import MonitorInfo, exclude_from_capture


def _frame_to_qimage(frame, copy: bool = True) -> QtGui.QImage:
    h, w, ch = frame.shape
    # frame is BGR (from capture.py); QImage.Format_BGR888 matches directly.
    image = QtGui.QImage(frame.data, w, h, ch * w, QtGui.QImage.Format_BGR888)
    return image.copy() if copy else image


class MirrorWindow(QtWidgets.QWidget):
    """Mode B: the captured game frame with the Thai translation drawn over
    the original text, on a second monitor. Never the capture target itself
    (ui_main.py picks a different monitor). Deliberately NOT excluded from
    screen capture, so it can be screenshotted or streamed."""

    def __init__(self, output_monitor: MonitorInfo, mirror_fps: int = 60, font_name: str = "Leelawadee UI",
                 min_font_px: int = 11) -> None:
        super().__init__()
        self._output_monitor = output_monitor
        self._pipeline: Pipeline | None = None
        # The raw frame (fast, every capture) and the text blocks (at OCR's
        # pace) are pulled separately, so the picture stays fluid while the
        # translation catches up.
        self._latest_raw = None
        self._latest_blocks: tuple = ()
        self._default_font = font_name
        self._min_font_px = min_font_px
        self._latest_font = font_name
        self._fit_cache: dict = {}
        self._paint_count = 0
        self._fps_since = time.monotonic()
        self.measured_fps = 0.0

        self.setWindowTitle("Game Translator - Output")
        self.setGeometry(output_monitor.left, output_monitor.top, output_monitor.width, output_monitor.height)
        # we fill every pixel ourselves: skip Qt's background erase
        self.setAttribute(QtCore.Qt.WA_OpaquePaintEvent)

        self._timer = QtCore.QTimer(self)
        # the default coarse timer has ~16ms jitter, which caps out near 40fps
        self._timer.setTimerType(QtCore.Qt.PreciseTimer)
        self._timer.timeout.connect(self._pull_and_repaint)
        self.set_fps(mirror_fps)

    def set_fps(self, fps: int) -> None:
        self._timer.start(max(1, round(1000 / max(fps, 1))))

    def attach_pipeline(self, pipeline: Pipeline) -> None:
        self._pipeline = pipeline

    def _pull_and_repaint(self) -> None:
        now = time.monotonic()
        if now - self._fps_since >= 1.0:
            self.measured_fps = self._paint_count / (now - self._fps_since)
            self._paint_count, self._fps_since = 0, now
        if self._pipeline is None:
            return
        changed = False
        raw = self._pipeline.snapshot_raw_frame()
        if raw is not None and raw is not self._latest_raw:
            self._latest_raw = raw
            changed = True
        result = self._pipeline.snapshot()
        if result is not None and result.blocks is not self._latest_blocks:
            self._latest_blocks = result.blocks
            self._latest_font = result.font or self._default_font
            changed = True
        # a still game screen costs nothing
        if changed:
            self.update()

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:  # noqa: N802 - Qt override
        raw = self._latest_raw
        painter = QtGui.QPainter(self)
        try:
            if raw is None:
                painter.fillRect(self.rect(), QtGui.QColor(10, 10, 14))
                painter.setPen(QtGui.QColor(180, 180, 180))
                painter.drawText(self.rect(), QtCore.Qt.AlignCenter, "รอภาพจากเกม...")
                return

            self._paint_count += 1
            height, width = raw.shape[0], raw.shape[1]
            scale = min(self.width() / max(width, 1), self.height() / max(height, 1))
            target = QtCore.QRectF(
                (self.width() - width * scale) / 2, (self.height() - height * scale) / 2,
                width * scale, height * scale,
            )
            if target.width() < self.width() or target.height() < self.height():
                painter.fillRect(self.rect(), QtGui.QColor(0, 0, 0))
            # no copy: `raw` is only read, and stays referenced while drawn.
            # Nearest-neighbour scaling is both faster and crisp for pixel art.
            painter.drawImage(target, _frame_to_qimage(raw, copy=False))

            painter.setRenderHint(QtGui.QPainter.Antialiasing)
            for tb in self._latest_blocks:
                if tb.block.x1 >= width or tb.block.y1 >= height:
                    continue  # stale block from a different resolution
                draw_translation(
                    painter, self._fit_cache, tb, scale, scale, self._latest_font, self._min_font_px,
                    target.x(), target.y(),
                )
        finally:
            painter.end()


class PanelWindow(QtWidgets.QWidget):
    """Mode C: a scrolling list of recent translated lines, newest at the
    bottom. A block is appended once it's had a stable text value (not
    re-added every frame for the same id+text)."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Game Translator - Output")
        self.resize(420, 640)

        layout = QtWidgets.QVBoxLayout(self)
        self.list_widget = QtWidgets.QListWidget()
        self.list_widget.setWordWrap(True)
        layout.addWidget(self.list_widget)

        self._seen: set[tuple[int, str]] = set()
        self._max_items = 200

    def showEvent(self, event: QtGui.QShowEvent) -> None:  # noqa: N802 - Qt override
        # unlike the mirror, this window opens on the primary screen, which
        # may be the captured one: keep it out of the capture (no feedback)
        super().showEvent(event)
        exclude_from_capture(int(self.winId()))

    def on_frame(self, frame: FrameResult) -> None:
        """Call from the GUI thread only (connect via a queued Qt signal,
        same as OverlayWindow.update_frame)."""
        for tb in frame.blocks:
            if not tb.thai or tb.thai == tb.block.text:  # pending or untranslatable
                continue
            key = (tb.block.id, tb.thai)
            if key in self._seen:
                continue
            self._seen.add(key)
            item = QtWidgets.QListWidgetItem(tb.thai)
            self.list_widget.addItem(item)

        while self.list_widget.count() > self._max_items:
            self.list_widget.takeItem(0)
        if len(self._seen) > 5 * self._max_items:
            self._seen.clear()
        self.list_widget.scrollToBottom()
