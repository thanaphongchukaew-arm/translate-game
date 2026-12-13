"""Re-translate the lines collected from real play and show what changed.

    python tools/game_check.py [game_lines.json] [--tone raw|normal|polite]
                               [--profile rec] [--all]

Without a path it reads game_lines.json here and in dist\\GameTranslator.
A line is listed when it differs from its wanted text, or from what the last
run produced; --all lists every line.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from gametrans import testset, tones  # noqa: E402
from gametrans.interjections import translate_interjection  # noqa: E402
from gametrans.llm_server import is_server_running  # noqa: E402
from gametrans.profiles import load_all_profiles  # noqa: E402
from gametrans.textprep import prepare  # noqa: E402
from gametrans.translate_llm import LlmTranslator  # noqa: E402


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("path", nargs="?")
    ap.add_argument("--tone", default=tones.DEFAULT, choices=list(tones.LABELS))
    ap.add_argument("--profile", default="rec")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()

    paths = [Path(args.path)] if args.path else [
        ROOT / testset.DEFAULT_PATH, ROOT / "dist/GameTranslator" / testset.DEFAULT_PATH,
    ]
    paths = [p for p in paths if p.exists()]
    if not paths:
        print("no collected lines yet (translation manager -> 'เก็บเป็นข้อทดสอบ')")
        return 0

    glossary_file = ROOT / "glossary.json"
    glossary = json.loads(glossary_file.read_text(encoding="utf-8")).get("entries", {}) if glossary_file.exists() else {}
    profile = load_all_profiles(ROOT / "profiles").get(args.profile)
    terms = dict(getattr(profile, "terms", {}) or {})

    translator = LlmTranslator(
        str(ROOT / "runtime/llama/llama-server.exe"),
        str(next((ROOT / "models/llm").glob("*.gguf"))),
        glossary=glossary,
    )
    if not is_server_running(port=translator.port) and not translator.start():
        print("translator did not start")
        return 2

    for path in paths:
        entries = testset.load(path)
        matched = wanted = changed = 0
        for entry in entries:
            en, want, last = entry["en"], entry.get("want", ""), entry.get("last", "")
            now = translate_interjection(en, args.tone)
            if now is None:
                p = prepare(en, {})
                now = en if p.skip else p.restore(
                    translator.translate([p.restore(p.text)], tone=args.tone, terms=terms)[0]
                )
            wanted += bool(want)
            matched += bool(want) and now == want
            moved = bool(last) and now != last
            changed += moved
            entry["last"] = now
            if args.all or moved or (want and now != want):
                print(f"{en}\n    now : {now}")
                if moved:
                    print(f"    was : {last}")
                if want:
                    print(f"    want: {want}")
        testset.save(entries, path)
        print(f"{path}: {len(entries)} lines, {changed} changed since last run, "
              f"{matched}/{wanted} exactly as wanted")
    return 0


if __name__ == "__main__":
    sys.exit(main())
