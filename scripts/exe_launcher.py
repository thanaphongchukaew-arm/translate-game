"""Entry point of the packaged GameTranslator.exe (see scripts/build_exe.ps1).

config, profiles/, presets/, models/ and runtime/ sit next to the .exe and are
referenced by relative paths, so chdir there before anything else.

`GameTranslator.exe --selftest` loads OCR and both translators without opening
a window and writes the result to selftest.txt next to the .exe.
"""
import os
import sys
import traceback
from pathlib import Path

os.chdir(Path(sys.executable).resolve().parent)

# A windowed .exe has no console: sys.stdout/stderr are None.
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")


def _selftest() -> int:
    lines: list[str] = []
    ok = True

    def check(name, fn):
        nonlocal ok
        try:
            lines.append(f"OK   {name}: {fn()}")
        except Exception:  # noqa: BLE001
            ok = False
            lines.append(f"FAIL {name}:\n{traceback.format_exc()}")

    from gametrans.config import load_config

    cfg = load_config(user_path="config.user.json", default_path="config.default.json")

    def ocr():
        import numpy as np
        from PIL import Image, ImageDraw, ImageFont

        from gametrans.ocr import get_engine, run_ocr

        img = Image.new("RGB", (640, 120), "black")
        font = ImageFont.truetype("arial.ttf", 36)
        ImageDraw.Draw(img).text((20, 35), "Press any button to start", fill="white", font=font)
        found = run_ocr(np.array(img)[:, :, ::-1].copy(), cfg=cfg)
        provider = get_engine(cfg["ocr"]["provider"], cfg["ocr"]["rec_model_path"])[1]
        if not found:
            raise RuntimeError("no text recognised")
        return f"provider={provider} text={[line.text for line in found]}"

    def llm():
        from gametrans.translate_llm import LlmTranslator

        c = cfg["llm"]
        translator = LlmTranslator(
            server_path=c["server_path"], model_path=c["model_path"],
            port=int(c["port"]), parallel=int(c["parallel"]), glossary={},
        )
        if not translator.start():
            raise RuntimeError("llama-server did not start")
        return translator.translate(["Where are you going?"])

    def nllb():
        from gametrans import translate_fast as tf

        translator = tf.NllbCTranslator(model_dir=cfg["fast"]["model_dir"])
        out = translator.translate(["Where are you going?"])
        device = next(iter(tf._translator_cache.values())).device
        return f"device={device} {out}"

    def gui():
        from PySide6 import QtWidgets

        import gametrans.ui_main  # noqa: F401
        import gametrans.capture  # noqa: F401
        import dxcam  # noqa: F401
        import mss  # noqa: F401

        QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv[:1])
        return "Qt and capture modules import"

    check("GUI", gui)
    check("OCR", ocr)
    check("LLM translate", llm)
    check("NLLB fallback", nllb)
    Path("selftest.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(_selftest())
    from gametrans.app import main

    sys.exit(main())
