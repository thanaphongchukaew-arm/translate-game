"""Cleanup of raw OCR text (spec section 8.3).

Rule of thumb: only change something when the change is clearly safer than
leaving it alone -- a confusable-character fix must turn an unknown token
into a common English word. Names, codes and numbers are left alone.

The word list is SymSpell's frequency_dictionary_en_82_765 (MIT, see
LICENSES.md) plus a few game words it lacks.
"""
from __future__ import annotations

import functools
import re
import string
from pathlib import Path

from gametrans.interjections import is_sound

_FREQ_PATH = Path(__file__).parent / "data" / "en_freq.txt"

# common in games, missing or rare in the frequency list; listed so they are
# never "corrected" or split apart
_EXTRA_WORDS = """
    chapstick peeptube salesman lotion stabilizer dexterity placeholder
    deepthroat
    upgrade upgrades cooldown respawn loot gacha waifu livestream webcam
    senpai onee sensei traveler travelers reconnecting stamina armor metaverse faq exp
"""

# a confusable fix must produce a word at least this common
_COMMON = 100_000
# both halves of a glued token must be at least this common
_SPLIT_COMMON = 200_000
_SPLIT_MIN_LEN = 10

# (misread, meant): pairs pixel fonts actually produce
_CONFUSIONS = (
    ("9", "g"), ("0", "o"), ("1", "l"), ("1", "i"), ("5", "s"), ("8", "b"), ("|", "l"),
    ("i", "l"), ("l", "i"), ("rn", "m"), ("vv", "w"), ("cl", "d"), ("ii", "il"),
    ("ii", "li"), ("h", "n"),
)


@functools.lru_cache(maxsize=1)
def _frequencies() -> dict[str, int]:
    freq: dict[str, int] = {}
    try:
        with _FREQ_PATH.open(encoding="utf-8-sig") as fh:
            for line in fh:
                word, _, count = line.partition(" ")
                if count:
                    freq[word] = int(count)
    except OSError:
        pass
    for word in _EXTRA_WORDS.split():
        freq[word] = max(freq.get(word, 0), _COMMON)
    return freq


def is_word(token: str) -> bool:
    return token.lower() in _frequencies()


_QUOTE_MAP = str.maketrans({
    "‘": "'", "’": "'",
    "“": '"', "”": '"',
    "–": "-", "—": "-",
    "…": "...",
})

# The multilingual recognizer reads icons and arrows as CJK/box characters.
# Keep Latin text, punctuation, currency and a few symbols games use.
_JUNK_RE = re.compile(r"[^ -ɏ -⁯₠-⃏★☆♡♥♪\n]")
_ELLIPSIS_RE = re.compile(r"\.(?:[ \t]*\.)+")
_ELLIPSIS_GLUED_RE = re.compile(r"\.\.\.(?=[A-Za-z])")
_HYPHEN_BREAK_RE = re.compile(r"(\w+)-\s+(\w+)")
# A punctuation mark is never followed directly by a letter in correct English.
_MISSING_SPACE_AFTER_PUNCT_RE = re.compile(r"([,!?;])([A-Za-z])")
# "anythin9", "bein9": a 9 after lowercase letters is a misread g
_NINE_AS_G_RE = re.compile(r"(?<=[a-z])9(?![0-9])")
# pixel "I" is often read as a colon at the start of a line
_LEADING_COLON_I_RE = re.compile(r"^[:!|] (?=[a-z])")
# pixel "8" is read as "S": "S00" -> "800" (needs a real zero, so "Soo" stays)
_S_AS_EIGHT_RE = re.compile(r"(?<![A-Za-z0-9])S(?=O?0)([0O]{2,})(?![A-Za-z0-9])")
_NUMERIC_RE = re.compile(r"(?<![\w])[0-9Oo][0-9Oo,]*(?![\w])")
# a button icon read as a lone letter: "H CAM"
_ICON_PREFIX_RE = re.compile(r"^(?![AaIi] )[^\W\d_] (?=[^\W\d_]{3,}$)", re.MULTILINE)
# Stylized text loses the gap between words: "TheNew"
_CAMEL_RE = re.compile(r"\b([A-Za-z][a-z]{2,})([A-Z][a-z]{2,})\b")
_WORD_RE = re.compile(r"[A-Za-z0-9|]+(?:'[A-Za-z]+)?")


def _split_camel(text: str) -> str:
    def _sub(m: re.Match[str]) -> str:
        freq = _frequencies()
        if freq.get(m.group(0).lower(), 0):
            return m.group(0)
        if freq.get(m.group(1).lower(), 0) >= _SPLIT_COMMON and freq.get(m.group(2).lower(), 0) >= _SPLIT_COMMON:
            return f"{m.group(1)} {m.group(2)}"
        return m.group(0)

    return _CAMEL_RE.sub(_sub, text)


def _split_glued(token: str) -> str:
    """"REQUIREMENTSMET" -> "REQUIREMENTS MET"."""
    if len(token) < _SPLIT_MIN_LEN or not (token.isupper() or token.islower()):
        return token
    freq = _frequencies()
    low = token.lower()
    if low in freq:
        return token
    best, best_score = 0, 0
    for i in range(3, len(low) - 2):
        score = min(freq.get(low[:i], 0), freq.get(low[i:], 0))
        if score > best_score:
            best, best_score = i, score
    if best_score >= _SPLIT_COMMON:
        return f"{token[:best]} {token[best:]}"
    return token


def _restore_case(original: str, fixed: str) -> str:
    letters = [c for c in original if c.isalpha()]
    if letters and all(c.isupper() for c in letters):
        return fixed.upper()
    if original[:1].isupper() or original[:1] in "1|":
        return fixed.capitalize()
    return fixed


def _variants(word: str) -> set[str]:
    out: set[str] = set()
    for wrong, right in _CONFUSIONS:
        start = word.find(wrong)
        while start != -1:
            out.add(word[:start] + right + word[start + len(wrong):])
            start = word.find(wrong, start + 1)
        if wrong in word:
            out.add(word.replace(wrong, right))
    return out


@functools.lru_cache(maxsize=4096)
def fix_confusables(word: str) -> str:
    """Repair a misread word, only when the result is a common English word
    and the original is not a word at all ("W0rld" -> "World")."""
    core = word.strip(string.punctuation.replace("|", ""))
    if len(core) < 3 or is_sound(core):
        return word
    freq = _frequencies()
    low = core.lower()
    if low in freq:
        return word
    letters = sum(c.isalpha() for c in core)
    if letters < len(core) - letters or letters < 2:
        return word  # mostly digits: a code or a number, not a word
    if core.isalpha() and len(core) < 4:
        return word  # too short to guess safely (names, "Kan")
    first = _variants(low)
    candidates = [c for c in first if freq.get(c, 0) >= _COMMON]
    if not candidates:
        candidates = [c for v in first for c in _variants(v) if freq.get(c, 0) >= _COMMON]
    if not candidates:
        return word
    fixed = max(candidates, key=lambda c: freq[c])
    return word.replace(core, _restore_case(core, fixed), 1)


def _fix_numbers(text: str) -> str:
    """"1OO0" -> "1000" inside tokens that are clearly numbers."""
    def _sub(m: re.Match[str]) -> str:
        tok = m.group(0)
        if not any(c.isdigit() for c in tok):
            return tok
        return tok.translate(str.maketrans("Oo", "00"))

    return _NUMERIC_RE.sub(_sub, text)


def _merge_hyphenation(text: str) -> str:
    def _sub(m: re.Match[str]) -> str:
        joined = m.group(1) + m.group(2)
        return joined if is_word(joined) else m.group(0)

    return _HYPHEN_BREAK_RE.sub(_sub, text)


def clean_text(text: str) -> str:
    """Normalize punctuation and repair common OCR misreads."""
    if not text:
        return text

    text = _JUNK_RE.sub(" ", text.translate(_QUOTE_MAP))
    text = _ELLIPSIS_RE.sub("...", text)
    text = _ELLIPSIS_GLUED_RE.sub("... ", text)
    text = _merge_hyphenation(text)
    text = _MISSING_SPACE_AFTER_PUNCT_RE.sub(r"\1 \2", text)
    text = _NINE_AS_G_RE.sub("g", text)
    text = _S_AS_EIGHT_RE.sub(r"8\1", text)
    text = _fix_numbers(text)
    text = _split_camel(text)
    text = re.sub(r"[ \t]+", " ", text)
    text = "\n".join(line.strip() for line in text.split("\n")).strip()
    text = _LEADING_COLON_I_RE.sub("I ", text)
    text = _ICON_PREFIX_RE.sub("", text)

    def _word(m: re.Match[str]) -> str:
        tok = m.group(0)
        # a capitalized unknown word mid-sentence is most likely a name
        mid_name = m.start() > 0 and tok[:1].isupper() and not tok.isupper() and not is_word(tok)
        if mid_name:
            return tok
        return _split_glued(fix_confusables(tok))

    return _WORD_RE.sub(_word, text)
