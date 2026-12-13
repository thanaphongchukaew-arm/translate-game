"""Pack dist/GameTranslator into dist/GameTranslator-share.zip to give to other people.

Only the files listed here go in: the app folder also collects the owner's own
data (translation_cache.json holds text read from their screen, logs, overrides).
"""
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "dist" / "GameTranslator"
OUT = ROOT / "dist" / "GameTranslator-share.zip"
FILES = ("GameTranslator.exe", "LICENSES.md", "config.default.json", "glossary.json")
DIRS = ("_internal", "models", "presets", "profiles", "runtime")
STORED = {".gguf", ".bin"}  # model weights barely compress

README = """วิธีใช้ GameTranslator (แปลข้อความในเกมเป็นภาษาไทย ทำงานออฟไลน์)

1. แตก zip ทั้งหมดก่อน (คลิกขวา > Extract All) ห้ามเปิดจากข้างใน zip
2. เข้าโฟลเดอร์ GameTranslator แล้วดับเบิลคลิก GameTranslator.exe
3. ถ้า Windows ขึ้น "Windows protected your PC" ให้กด More info > Run anyway
   (ขึ้นเพราะโปรแกรมไม่ได้เซ็นใบรับรอง)
4. ตั้งเกมเป็น Borderless Windowed แล้วกด "เริ่มแปล" ในโปรแกรม

เครื่องที่ใช้ได้
- Windows 10 (2004 ขึ้นไป) หรือ Windows 11
- การ์ดจอ NVIDIA ที่มี VRAM ว่างประมาณ 4-5 GB
  (ไม่มีจะใช้ตัวแปลสำรอง คุณภาพต่ำกว่ามาก)
- พื้นที่ว่างประมาณ 6 GB

ใช้ส่วนตัวเท่านั้น ห้ามขายหรือใช้เชิงพาณิชย์ รายละเอียดใน LICENSES.md
"""

NOTICE = ("Gemma is provided under and subject to the Gemma Terms of Use found at "
          "ai.google.dev/gemma/terms\n"
          "NLLB-200 (Meta AI) is licensed CC-BY-NC-4.0: non-commercial use only.\n")


def main() -> None:
    paths = [APP / name for name in FILES]
    for d in DIRS:
        paths += sorted(p for p in (APP / d).rglob("*") if p.is_file())
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in paths:
            method = zipfile.ZIP_STORED if p.suffix in STORED else None
            z.write(p, f"GameTranslator/{p.relative_to(APP).as_posix()}", compress_type=method)
        z.writestr("GameTranslator/อ่านก่อนเปิด.txt", README.encode("utf-8-sig"))
        z.writestr("GameTranslator/NOTICE.txt", NOTICE)
    print(f"{OUT}  {len(paths)} files  {OUT.stat().st_size / 1e9:.2f} GB")


if __name__ == "__main__":
    main()
