"""Moans, gasps and curses that are a whole line. The translation model
spells noises out letter by letter ("Nnh..." -> "เอ็นเอ็นเอช") and gets short
curses badly wrong ("Fuck you!" -> "ลามก!"); a fixed table is instant and
always the same.
"""
from __future__ import annotations

import re

from gametrans import composed, phrases, tones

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
    (r"n+g+h*", "อึก"),
    (r"m+f+", "อื้ม"),
    (r"chu+", "จุ๊บ"),
    (r"smooch", "จุ๊บ"),
    (r"slurp", "ซู้ด"),
    (r"gulp", "เอื๊อก"),
    (r"pant", "แฮ่ก"),
    (r"sigh", "เฮ้อ"),
    (r"moan", "อ๊า"),
    (r"gasp", "เฮือก"),
    (r"sniff", "ฟืด"),
    (r"giggle", "คิกๆ"),
    (r"squelch", "แจ๊ะ"),
    (r"thud", "ตึง"),
    (r"creak", "เอี๊ยด"),
    (r"smack", "เพียะ"),
    (r"sob", "ฮือ"),
    (r"sniffle", "ซืด"),
    (r"whimper", "หงิง"),
    (r"groan", "อือ"),
    (r"grunt", "ฮึ"),
    (r"shiver", "สั่น"),
    (r"twitch", "กระตุก"),
    (r"throb", "ตุบๆ"),
    (r"splurt", "ปรี๊ด"),
    (r"gush", "พรวด"),
    (r"plap", "ตั้บ"),
    (r"glug", "อึก"),
    (r"lick", "แผล็บ"),
    (r"mwah", "จุ๊บ"),
    (r"peck", "จุ๊บ"),
    (r"s+h{2,}", "ชู่ว์"),
    (r"psst", "ชิชิ"),
    (r"ahem", "อะแฮ่ม"),
    (r"e{2,}k", "ว้าย"),
    (r"ar+gh+", "อ๊ากก"),
    (r"gr{2,}", "กรร"),
    (r"bleh", "แบร่"),
    (r"pf+t+", "พรืด"),
    (r"heh", "หึ"),
    (r"teehee", "คิกๆ"),
    (r"achoo", "ฮัดชิ้ว"),
    (r"cough", "แค่กๆ"),
    (r"hic", "อึ้ก"),
    (r"z{3,}", "คร่อก"),
    (r"snore", "คร่อก"),
    (r"munch", "หม่ำ"),
    (r"chomp", "งั่ม"),
    (r"crunch", "กร๊อบ"),
    (r"sip", "ซด"),
    (r"burp", "เอิ๊ก"),
    (r"bang", "ปัง"),
    (r"thump", "ตุบ"),
    (r"splash", "ตูม"),
    (r"crash", "โครม"),
    (r"clatter", "โครมคราม"),
    (r"rustle", "สวบสาบ"),
    (r"click", "คลิก"),
    (r"beep", "ปี๊บ"),
    (r"buzz", "หึ่ง"),
    (r"ding", "ติ๊ง"),
    (r"dong", "ต่อง"),
    (r"ring", "กริ๊ง"),
    (r"knock", "ก๊อก"),
    (r"slam", "ปึง"),
    (r"snap", "แป๊ะ"),
    (r"drip", "ติ๋ง"),
    (r"squeak", "เอี๊ยด"),
    (r"swoosh", "ฟิ้ว"),
    (r"whoosh", "ฟิ้ว"),
    (r"boom", "ตู้ม"),
    (r"clap", "แปะ"),
    (r"slap", "เพียะ"),
    (r"rumble", "ครืน"),
    (r"tap", "แตะ"),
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
    "creep": "ไอ้โรคจิต",
    "you creep": "ไอ้โรคจิต",
    "pervert": "ไอ้โรคจิต",
    "you pervert": "ไอ้โรคจิต",
    "skank": "อีร่าน",
    "you slut": "อีร่าน",
    "you whore": "อีกะหรี่",
    "moron": "ไอ้โง่",
    "you moron": "ไอ้โง่เอ๊ย",
    "jackass": "ไอ้งั่ง",
    "dipshit": "ไอ้ควาย",
    "scumbag": "ไอ้สารเลว",
    "go to hell": "ไปลงนรกซะ",
    "drop dead": "ไปตายซะ",
    "bite me": "แล้วไง จะทำไม",
    "up yours": "ไปตายซะมึง",
    "screw off": "ไสหัวไป",
    "screw that": "ช่างแม่ง",
    "my ass": "เชื่อก็ควายแล้ว",
    "no shit": "ก็แหงสิวะ",
    "tough shit": "ช่วยไม่ได้โว้ย",
    "eat shit": "ไปแดกขี้ซะ",
    "holy crap": "เชี่ยเอ๊ย",
    "what the hell": "อะไรวะเนี่ย",
    "for fuck's sake": "โว้ย พอกันที",
    "just the tip": "แค่หัวพอ",
    "yes master": "ได้เลย นายท่าน",
    "beg for it": "อ้อนวอนสิ",
    "you wimp": "ไอ้ขี้ขลาด",
    "coward": "ไอ้ขี้ขลาด",
    "pathetic": "น่าสมเพช",
    "you're worthless": "มึงมันไร้ค่า",
    "gross": "ยี้ ทุเรศ",
    "airhead": "อีสมองกลวง",
    "fatso": "ไอ้อ้วน",
    "hag": "อีแก่",
    "old fart": "ไอ้แก่",
    "butthead": "ไอ้งั่ง",
    "nitwit": "ไอ้ทึ่ม",
    "prick": "ไอ้เวร",
    "you prick": "ไอ้เวรเอ๊ย",
    "wanker": "ไอ้ขี้ว่าว",
    "twat": "อีโง่",
    "bollocks": "ตอแหล",
    "bugger off": "ไสหัวไป",
    "oops": "อุ๊ย",
    "you homewrecker": "อีตัวทำบ้านแตก",
    "yes mistress": "ได้เลย นายหญิง",
}
_CENSORED = (
    (r"f[*@#]+c?k", "fuck"), (r"p[*@#]+s+y", "pussy"), (r"c[*@#]+c?k", "cock"),
    (r"d[*@#]+c?k", "dick"), (r"sh[*@#]+t", "shit"), (r"b[*@#]+t?ch", "bitch"),
)


# menu and button text: matched only when it is the whole line, never inside a
# sentence ("Wait." is speech and goes to the model)
_LABELS = {
    "load game": "โหลดเกม",
    "options": "ตั้งค่า",
    "controls": "ปุ่มควบคุม",
    "audio": "เสียง",
    "graphics": "กราฟิก",
    "volume": "ระดับเสียง",
    "music": "เพลง",
    "sound effects": "เสียงเอฟเฟกต์",
    "fullscreen": "เต็มจอ",
    "windowed": "โหมดหน้าต่าง",
    "language": "ภาษา",
    "confirm": "ยืนยัน",
    "cancel": "ยกเลิก",
    "apply": "นำไปใช้",
    "reset": "รีเซ็ต",
    "default": "ค่าเริ่มต้น",
    "next": "ถัดไป",
    "previous": "ก่อนหน้า",
    "close": "ปิด",
    "menu": "เมนู",
    "main menu": "เมนูหลัก",
    "pause": "หยุดชั่วคราว",
    "resume": "เล่นต่อ",
    "exit": "ออก",
    "help": "ช่วยเหลือ",
    "buy": "ซื้อ",
    "sell": "ขาย",
    "equip": "สวมใส่",
    "unequip": "ถอดออก",
    "use": "ใช้",
    "drop": "ทิ้ง",
    "locked": "ล็อกอยู่",
    "unlocked": "ปลดล็อกแล้ว",
    "sold out": "หมดแล้ว",
    "owned": "มีแล้ว",
    "quest": "ภารกิจ",
    "map": "แผนที่",
    "morning": "ตอนเช้า",
    "afternoon": "ตอนบ่าย",
    "evening": "ตอนเย็น",
    "night": "กลางคืน",
    "sleep": "นอน",
    "work": "ทำงาน",
    "wait": "รอ",
    "stats": "ค่าสถานะ",
    "skills": "ทักษะ",
    "achievements": "ความสำเร็จ",
    "profile": "โปรไฟล์",
    "delete": "ลบ",
    "overwrite": "บันทึกทับ",
    "empty slot": "ช่องว่าง",
    "auto save": "บันทึกอัตโนมัติ",
    "quick save": "บันทึกด่วน",
    "quick load": "โหลดด่วน",
    "hide ui": "ซ่อนเมนู",
    "voice": "เสียงพากย์",
    "text speed": "ความเร็วข้อความ",
    "replay": "เล่นซ้ำ",
    "money": "เงิน",
    "energy": "พลังงาน",
    "bdsm": "BDSM",
    "bondage": "การมัดเชือก",
    "porn": "หนังโป๊",
    "edging": "การกลั้นไม่ให้เสร็จ",
    "breeding": "ผสมพันธุ์",
}
# "Shame -2": the model reads these as words ("shameful -2")
_STATS = {
    "lust": "ความใคร่",
    "shame": "ความอาย",
    "arousal": "อารมณ์ทางเพศ",
    "corruption": "ความใจแตก",
    "obedience": "ความเชื่อฟัง",
    "libido": "ความต้องการทางเพศ",
    "affection": "ความสนิท",
    "suspicion": "ความสงสัย",
    "dexterity": "ความคล่องแคล่ว",
    "stamina": "พลังกาย",
    "charm": "เสน่ห์",
    "intimacy": "ความใกล้ชิด",
    "money": "เงิน",
    "energy": "พลังงาน",
    "stress": "ความเครียด",
    "love": "ความรัก",
    "trust": "ความไว้ใจ",
    "hp": "HP",
    "mp": "MP",
    "sp": "SP",
    "exp": "ค่าประสบการณ์",
    "xp": "ค่าประสบการณ์",
    "experience": "ค่าประสบการณ์",
    "health": "พลังชีวิต",
    "mana": "มานา",
    "level": "เลเวล",
    "strength": "ความแข็งแรง",
    "intelligence": "สติปัญญา",
    "wisdom": "ไหวพริบ",
    "agility": "ความว่องไว",
    "endurance": "ความอดทน",
    "luck": "โชค",
    "charisma": "เสน่ห์ดึงดูด",
    "confidence": "ความมั่นใจ",
    "willpower": "พลังใจ",
    "mood": "อารมณ์",
    "happiness": "ความสุข",
    "fatigue": "ความเหนื่อยล้า",
    "hunger": "ความหิว",
    "thirst": "ความกระหาย",
    "hygiene": "ความสะอาด",
    "reputation": "ชื่อเสียง",
    "popularity": "ความนิยม",
    "followers": "ผู้ติดตาม",
    "subscribers": "สมาชิก",
    "viewers": "ผู้ชม",
    "views": "ยอดดู",
    "likes": "ยอดไลก์",
    "income": "รายได้",
    "debt": "หนี้",
    "savings": "เงินเก็บ",
    "coins": "เหรียญ",
    "credits": "เครดิต",
    "gold": "ทอง",
    "tips": "ทิป",
    "points": "คะแนน",
    "score": "คะแนน",
    "attack": "พลังโจมตี",
    "defense": "พลังป้องกัน",
    "speed": "ความเร็ว",
    "perception": "ความช่างสังเกต",
    "dominance": "ความเป็นฝ่ายคุม",
    "submission": "ความยอมตาม",
    "sensitivity": "ความไวต่อสัมผัส",
    "desire": "ความปรารถนา",
    "passion": "ความเร่าร้อน",
    "jealousy": "ความหึง",
    "anger": "ความโกรธ",
    "fear": "ความกลัว",
    "guilt": "ความรู้สึกผิด",
    "pride": "ความภูมิใจ",
    "embarrassment": "ความเขินอาย",
    "innocence": "ความไร้เดียงสา",
    "purity": "ความบริสุทธิ์",
    "exhibitionism": "ความชอบโชว์",
    "fitness": "ความฟิต",
    "beauty": "ความงาม",
    "style": "สไตล์",
    "knowledge": "ความรู้",
    "cooking": "ฝีมือทำอาหาร",
    "cleaning": "ฝีมือทำความสะอาด",
    "hacking": "ทักษะแฮก",
    "stealth": "การพรางตัว",
    "persuasion": "การโน้มน้าว",
    "deception": "การหลอกลวง",
    "sanity": "สติ",
    "friendship": "มิตรภาพ",
    "romance": "ความโรแมนติก",
    "loyalty": "ความภักดี",
    "respect": "ความเคารพ",
    "alertness": "ความตื่นตัว",
    "heat": "ความร้อน",
    "noise": "เสียงรบกวน",
    "skill": "ทักษะ",
    "reward": "รางวัล",
    "heart rate": "ชีพจร",
    "sex appeal": "เสน่ห์ทางเพศ",
    "self control": "การควบคุมตัวเอง",
    "max stamina": "พลังกายสูงสุด",
    "max energy": "พลังงานสูงสุด",
}
_STAT_RE = re.compile(r"([A-Za-z]+(?: [A-Za-z]+){0,2})\s*:?\s*([+-]\s*\d+)")

_STATS = composed.stats(_STATS)
# "*giggles softly*"
_ACTION_RE = re.compile(r"\*\s*([A-Za-z]+)(?:\s+([A-Za-z]+))?\s*\*([.!?…~]*)")


def uncensor(text: str) -> str:
    """"p*ssy" means nothing to the model; spell it out."""
    for pattern, word in _CENSORED:
        text = re.sub(rf"(?<![A-Za-z]){pattern}(?![A-Za-z])", word, text, flags=re.IGNORECASE)
    return text


def _curse(text: str, tone: str) -> str | None:
    flat = " ".join(uncensor(text).split())
    body = flat.rstrip(" .!?~…")
    key = " ".join(body.replace(",", " ").replace("\u2019", "'").lower().split())
    thai = (
        tones.curse(key, tone) or _CURSES.get(key)
        or phrases.CRUDE.get(tone, {}).get(key) or phrases.LINES.get(key)
        or composed.line(key, tone)
    )
    if thai is None:
        return None
    end = flat[len(body):]
    return thai + ("" if end == "." else end)  # Thai takes no full stop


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


def translate_interjection(text: str, tone: str = tones.DEFAULT) -> str | None:
    """Thai for a line that is only noises, a curse, a menu label or a stat
    change, else None."""
    flat = " ".join(text.split())
    done = _ACTION_RE.fullmatch(flat)
    if done:
        thai = composed.action(done.group(1), done.group(2) or "")
        if thai:
            return f"*{thai}*{done.group(3)}"
    label = _LABELS.get(flat.lower()) or phrases.LABELS.get(flat.lower())
    if label is not None:
        return label
    stat = _STAT_RE.fullmatch(flat)
    if stat and stat.group(1).lower() in _STATS:
        return f"{_STATS[stat.group(1).lower()]} {stat.group(2)}"
    curse = _curse(text, tone)
    if curse is not None:
        return curse
    words = _WORD_RE.findall(text)
    if not words or len(words) > 6 or not all(_sound(w) for w in words):
        return None
    # punctuation, hearts and tildes stay where they were
    return _WORD_RE.sub(lambda m: _sound(m.group(0)), " ".join(text.split()))
