"""Lines collected from real play, for tools/game_check.py. Stored next to the
app in game_lines.json (never committed: it quotes the game's script).

Each entry: en, want (what it should say, may be empty), got (what the app
showed when it was collected).
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

DEFAULT_PATH = "game_lines.json"
# cache keys carry their variant as trailing "  [...]" tags
_TAG_RE = re.compile(r"(?:  \[[^\]\n]*\])+$")


def source_text(key: str) -> str:
    return _TAG_RE.sub("", key)


def load(path: str | Path = DEFAULT_PATH) -> list[dict]:
    """A missing file is an empty set. A broken one raises, so that nothing
    collected is ever overwritten."""
    path = Path(path)
    if not path.exists():
        return []
    return list(json.loads(path.read_text(encoding="utf-8")))


def save(entries: list[dict], path: str | Path = DEFAULT_PATH) -> None:
    path = Path(path)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(entries, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def add(key: str, got: str, want: str, path: str | Path = DEFAULT_PATH) -> None:
    """One entry per sentence; collecting it again updates it."""
    en = source_text(key)
    entries = [e for e in load(path) if e.get("en") != en]
    entries.append({"en": en, "got": got, "want": "" if want == got else want})
    save(entries, path)
