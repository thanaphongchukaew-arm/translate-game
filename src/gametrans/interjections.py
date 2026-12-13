"""Moans, gasps and curses that are a whole line. The translation model
spells noises out letter by letter ("Nnh..." -> "เอ็นเอ็นเอช") and gets short
curses badly wrong ("Fuck you!" -> "ลามก!"); a fixed table is instant and
always the same.
"""
from __future__ import annotations

import re

# one sound per entry; stretched spellings ("Ahhhh") are matched by pattern
_SOUNDS = (
    (r"a+h+n+", "อ๊าง"),
    (r"a+h+", "อ่า"),
    (r"a{2,}", "อ๊าา"),
    (r"h+a+h+", "ฮ้า"),
    (r"h+a{2,}", "ฮ้า"),
    (r"ha", "ฮะ"),
    (r"(ha){2,}", "ฮ่าๆ"),
    (r"(he){2,}h?", "เฮะๆ"),
    (r"m+p+h+", "อื้มม"),
    (r"m{2,}h*", "อืม"),
    (r"h+m+", "หืม"),
    (r"n{2,}h*|n+h+", "อื้อ"),
    (r"h+n+g*h*", "ฮึก"),
    (r"u+h+", "เอ่อ"),
    (r"u+m{1,}", "อืมม"),
    (r"o+h+", "โอ้"),
    (r"o{3,}h*", "โอ้ว"),
    (r"e+h+", "เอ๊ะ"),
    (r"h+u+h+", "ห๊ะ"),
    (r"w+h+a+", "ห๊ะ"),
    (r"ky+a+h*", "กรี๊ด"),
    (r"tsk", "ชิ"),
    (r"phew", "เฮ้อ"),
    (r"yawn", "หาว"),
    (r"(f-)?fu+ck", "บ้าเอ๊ย"),
)
# whole lines only: inside a sentence the same words are left to the model
_CURSES = {
    "fuck": "แม่งเอ๊ย",
    "fuck you": "ไปตายซะมึง",
    "fuck off": "ไสหัวไปเลย",
    "oh fuck": "ฉิบหายแล้ว",
    "what the fuck": "อะไรวะเนี่ย",
    "the fuck": "อะไรวะ",
    "shut the fuck up": "หุบปากไปเลยมึง",
    "shit": "ชิบหาย",
    "oh shit": "ชิบหายแล้ว",
    "holy shit": "เชี่ยเอ๊ย",
    "bullshit": "ตอแหล",
    "crap": "ซวยแล้ว",
    "oh crap": "ซวยแล้ว",
    "damn": "บ้าเอ๊ย",
    "damn it": "ให้ตายสิ",
    "dammit": "ให้ตายสิ",
    "goddammit": "ให้ตายสิวะ",
    "god damn it": "ให้ตายสิวะ",
    "motherfucker": "ไอ้สัตว์",
    "son of a bitch": "ไอ้ชาติหมา",
    "you son of a bitch": "มึงมันไอ้ชาติหมา",
    "bitch": "อีเวร",
    "you bitch": "อีเวร",
    "stupid bitch": "อีโง่",
    "you bastard": "ไอ้สารเลว",
    "bastard": "ไอ้สารเลว",
    "asshole": "ไอ้เวร",
    "you asshole": "ไอ้เวรเอ๊ย",
    "you dumbass": "ไอ้โง่เอ๊ย",
    "dumbass": "ไอ้โง่",
    "you cunt": "อีสารเลว",
    "you little shit": "ไอ้ตัวแสบ",
    "piss off": "ไสหัวไป",
    "screw you": "ไปตายซะ",
    "screw this": "ช่างแม่งแล้ว",
    "no fucking way": "ไม่จริงน่า ไม่มีทางเว้ย",
}
_CENSORED = (
    (r"f[*@#]+c?k", "fuck"), (r"p[*@#]+s+y", "pussy"), (r"c[*@#]+c?k", "cock"),
    (r"d[*@#]+c?k", "dick"), (r"sh[*@#]+t", "shit"), (r"b[*@#]+t?ch", "bitch"),
)


def uncensor(text: str) -> str:
    """"p*ssy" means nothing to the model; spell it out."""
    for pattern, word in _CENSORED:
        text = re.sub(rf"(?<![A-Za-z]){pattern}(?![A-Za-z])", word, text, flags=re.IGNORECASE)
    return text


def _curse(text: str) -> str | None:
    flat = " ".join(uncensor(text).split())
    body = flat.rstrip(" .!?~…")
    key = " ".join(body.replace(",", " ").lower().split())
    thai = _CURSES.get(key)
    return None if thai is None else thai + flat[len(body):]


_COMPILED = tuple((re.compile(pattern, re.IGNORECASE), thai) for pattern, thai in _SOUNDS)
_WORD_RE = re.compile(r"[A-Za-z]+(?:-[A-Za-z]+)*")


def _sound(word: str) -> str | None:
    for pattern, thai in _COMPILED:
        if pattern.fullmatch(word):
            return thai
    # stuttered: "A-ah", "M-mm"
    parts = word.split("-")
    if len(parts) > 1 and all(parts[-1].lower().startswith(p.lower()) for p in parts[:-1]):
        last = _sound(parts[-1])
        if last:
            return "-".join([last[:1]] * (len(parts) - 1) + [last])
    return None


def is_sound(word: str) -> bool:
    return _sound(word) is not None


def translate_interjection(text: str) -> str | None:
    """Thai for a line that is only noises or a curse, else None."""
    curse = _curse(text)
    if curse is not None:
        return curse
    words = _WORD_RE.findall(text)
    if not words or len(words) > 6 or not all(_sound(w) for w in words):
        return None
    # punctuation, hearts and tildes stay where they were
    return _WORD_RE.sub(lambda m: _sound(m.group(0)), " ".join(text.split()))
