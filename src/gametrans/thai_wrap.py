"""Thai line breaking. Thai has no spaces between words and Qt on Windows
does not find the word boundaries itself, so a long sentence would not wrap
(it got cut off). Windows ships ICU with a Thai dictionary; we ask it where
a line may break and put a zero-width space there.
"""
from __future__ import annotations

import ctypes
import functools
import logging

logger = logging.getLogger("gametrans.thai_wrap")

ZWSP = "​"
_UBRK_LINE = 2
_DONE = -1


@functools.lru_cache(maxsize=1)
def _icu():
    try:
        lib = ctypes.WinDLL("icu.dll")
        lib.ubrk_open.restype = ctypes.c_void_p
        lib.ubrk_open.argtypes = [
            ctypes.c_int, ctypes.c_char_p, ctypes.c_wchar_p, ctypes.c_int32, ctypes.POINTER(ctypes.c_int),
        ]
        lib.ubrk_first.argtypes = [ctypes.c_void_p]
        lib.ubrk_next.argtypes = [ctypes.c_void_p]
        lib.ubrk_close.argtypes = [ctypes.c_void_p]
        return lib
    except (OSError, AttributeError) as exc:  # not Windows 10 1903+
        logger.warning("thai_wrap: Windows ICU unavailable (%s) -- long Thai lines may not wrap", exc)
        return None


@functools.lru_cache(maxsize=2048)
def wrappable(text: str) -> str:
    """`text` with zero-width spaces at every Thai line-break opportunity."""
    lib = _icu()
    if lib is None or not any("฀" <= c <= "๿" for c in text):
        return text
    # ICU counts UTF-16 units; emoji and other astral characters take two
    units = text.encode("utf-16-le")
    length = len(units) // 2
    status = ctypes.c_int(0)
    iterator = lib.ubrk_open(_UBRK_LINE, b"th", text, length, ctypes.byref(status))
    if status.value > 0 or not iterator:
        return text
    try:
        cuts = []
        lib.ubrk_first(iterator)
        while (pos := lib.ubrk_next(iterator)) != _DONE:
            cuts.append(pos)
    finally:
        lib.ubrk_close(iterator)
    pieces, start = [], 0
    for cut in cuts:
        pieces.append(units[start * 2:cut * 2].decode("utf-16-le"))
        start = cut
    out = ""
    for piece in pieces:
        if out and not out[-1].isspace() and "฀" <= out[-1] <= "๿":
            out += ZWSP
        out += piece
    return out
