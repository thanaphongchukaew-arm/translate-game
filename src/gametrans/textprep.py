"""Protect text spans a translator must not touch (numbers, formats,
placeholders, glossary terms) before translation, and restore them
afterwards. See spec section 8.6.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Mapping

_TOKEN_FMT = "[P{}]"
_TOKEN_RE = re.compile(r"\[P(\d+)\]")
# Token format history (see DECISIONS.md phase 3): originally used the
# Unicode brackets "⟦P0⟧" on the theory that an exotic character
# would never collide with real game text. Verified against the real
# NLLB tier-1 model and that was wrong in the opposite way -- the model's
# sentencepiece vocabulary doesn't contain those characters at all, so
# they get replaced with <unk> ("⁇") and the placeholder is destroyed
# every single time. Plain ASCII "[P0]" survives MOST of the time (it
# doesn't survive 100% of the time either -- small NMT models sometimes
# drop bracketed content entirely depending on sentence context). That
# residual unreliability is exactly what guards.check_translation's
# lost_numbers/unresolved_placeholder checks exist to catch.

# Combined into ONE alternation and matched in a single pass over the
# original text. This matters: chaining separate .sub() calls would let a
# later pattern (e.g. the plain-number catch-all) re-match digits that are
# part of a placeholder token an earlier pattern just inserted, producing
# corrupt nested tokens. Order within the alternation is significant —
# regex tries alternatives left-to-right at each position, so more specific
# patterns must come before the generic number catch-all.
_PROTECT_RE = re.compile(
    r"\{[^{}]*\}"                        # {0}, {name}
    r"|%[sd%]"                           # %s %d %%
    r"|<[^<>]+>"                         # <name>
    r"|\d+/\d+"                          # 120/200
    r"|[+-]\d+(?:\.\d+)?%"               # +3%, -5%
    r"|[+-]\d+(?:\.\d+)?"                # +3, -5
    r"|\bx\d+(?:\.\d+)?\b"               # x2
    r"|\d+(?:\.\d+)?%"                   # 50%
    r"|\d+(?:\.\d+)?",                   # plain numbers (catch-all, last)
    re.IGNORECASE,
)

_HAS_LETTER_RE = re.compile(r"[^\W\d_]", re.UNICODE)
# amounts with a unit ("1000PP", "50G", "x11"): nothing to translate
_AMOUNTS_RE = re.compile(r"^[\W_]*(?:[xX]?\d[\d.,/]*[A-Za-z]{0,3}(?![A-Za-z])[\W_]*)+$")
# one or two letters are cut-off text or an icon, apart from these words
_FRAGMENT_RE = re.compile(r"^(?:(?![A-Za-z])\S)*[A-Za-z]{1,2}(?:(?![A-Za-z])\S)*$")
_SHORT_WORDS = frozenset("ah go hi me my no oh ok on so up we".split())


@dataclass(frozen=True)
class Prepared:
    text: str
    restore: Callable[[str], str]
    skip: bool


def _sentence_case_if_all_caps(text: str) -> str:
    if len(text) > 3 and text.isupper() and _HAS_LETTER_RE.search(text):
        # words holding digits are amounts or codes ("6,160P"): keep them
        cased = " ".join(w if any(c.isdigit() for c in w) else w.lower() for w in text.split(" "))
        return text[0] + cased[1:]
    return text


def _untranslatable(text: str) -> bool:
    if _AMOUNTS_RE.match(text):
        return True
    if not _FRAGMENT_RE.match(text):
        return False
    return "".join(c for c in text if c.isalpha()).lower() not in _SHORT_WORDS


def prepare(text: str, glossary: Mapping[str, str]) -> Prepared:
    mapping: dict[str, str] = {}
    counter = 0
    # OCR keeps the on-screen line breaks; they are wrapping, not sentences
    flat = " ".join(text.split())
    if _untranslatable(flat):
        return Prepared(text=flat, restore=lambda translated: translated, skip=True)
    working = _sentence_case_if_all_caps(flat)

    def _protect_sub(m: re.Match[str]) -> str:
        nonlocal counter
        token = _TOKEN_FMT.format(counter)
        mapping[token] = m.group(0)
        counter += 1
        return token

    working = _PROTECT_RE.sub(_protect_sub, working)

    for term in sorted(glossary, key=len, reverse=True):
        if not term:
            continue
        thai = glossary[term]
        pat = re.compile(rf"(?<!\w){re.escape(term)}(?!\w)", re.IGNORECASE)

        def _sub(m: re.Match[str], thai: str = thai) -> str:
            nonlocal counter
            token = _TOKEN_FMT.format(counter)
            mapping[token] = thai
            counter += 1
            return token

        working = pat.sub(_sub, working)

    stripped = _TOKEN_RE.sub("", working)
    skip = not _HAS_LETTER_RE.search(stripped)

    def restore(translated: str) -> str:
        def _sub(m: re.Match[str]) -> str:
            return mapping.get(m.group(0), m.group(0))

        return _TOKEN_RE.sub(_sub, translated)

    return Prepared(text=working, restore=restore, skip=skip)
