"""Render icon.svg / icon_small.svg into icon.ico and icon.png."""
import io
from pathlib import Path

from PIL import Image
from PySide6 import QtCore, QtGui, QtSvg

here = Path(__file__).resolve().parent


def render(name: str, size: int) -> Image.Image:
    image = QtGui.QImage(size, size, QtGui.QImage.Format_ARGB32)
    image.fill(QtCore.Qt.transparent)
    painter = QtGui.QPainter(image)
    painter.setRenderHints(QtGui.QPainter.Antialiasing | QtGui.QPainter.TextAntialiasing)
    QtSvg.QSvgRenderer(str(here / name)).render(painter)
    painter.end()
    buf = QtCore.QBuffer()
    buf.open(QtCore.QIODevice.WriteOnly)
    image.save(buf, "PNG")
    return Image.open(io.BytesIO(bytes(buf.data()))).convert("RGBA")


app = QtGui.QGuiApplication([])
sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256]
frames = [render("icon_small.svg" if s <= 32 else "icon.svg", s) for s in sizes]
frames[-1].save(here / "icon.png")
frames[-1].save(here.parent / "src/gametrans/data/icon.ico", sizes=[(s, s) for s in sizes], append_images=frames[:-1])
