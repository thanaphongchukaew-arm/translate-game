"""Run PyInstaller, working around a `dis` bug in CPython 3.10.0 (bpo-45757)
that makes it crash with "IndexError: tuple index out of range": an opcode
without an argument did not reset a pending EXTENDED_ARG. Fixed in 3.10.1;
the patch is a no-op there.
"""
import dis
import sys


def _unpack_opargs(code):
    extended_arg = 0
    for i in range(0, len(code), 2):
        op = code[i]
        if op >= dis.HAVE_ARGUMENT:
            arg = code[i + 1] | extended_arg
            extended_arg = (arg << 8) if op == dis.EXTENDED_ARG else 0
        else:
            arg = None
            extended_arg = 0
        yield (i, op, arg)


if sys.version_info[:3] == (3, 10, 0):
    dis._unpack_opargs = _unpack_opargs

from PyInstaller.__main__ import run

run()
