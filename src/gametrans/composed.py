"""Vocabulary built from parts: the forms a word list alone misses ("licking
her pussy", "*giggles softly*", "Max Stamina +5").
"""
from __future__ import annotations

# ---------------------------------------------------------------- prompt hints

# part -> (raw, normal, polite, whose)
_PARTS = {
    "cock": ("ควย", "ไอ้นั่น", "อวัยวะเพศ", ("my", "your", "his")),
    "dick": ("ควย", "ไอ้นั่น", "อวัยวะเพศ", ("my", "your", "his")),
    "balls": ("ไข่", "ลูกอัณฑะ", "ตรงนั้น", ("my", "your", "his")),
    "pussy": ("หี", "น้องสาว", "ตรงนั้น", ("my", "your", "her")),
    "clit": ("เม็ดแตด", "ติ่ง", "จุดอ่อนไหว", ("my", "your", "her")),
    "tits": ("นม", "หน้าอก", "หน้าอก", ("my", "your", "her")),
    "boobs": ("นม", "หน้าอก", "หน้าอก", ("my", "your", "her")),
    "breasts": ("นม", "หน้าอก", "หน้าอก", ("my", "your", "her")),
    "nipples": ("หัวนม", "หัวนม", "ยอดอก", ("my", "your", "her")),
    "ass": ("ตูด", "ก้น", "ก้น", ("my", "your", "his", "her")),
    "butt": ("ก้น", "ก้น", "ก้น", ("my", "your", "his", "her")),
    "butthole": ("รูตูด", "รูก้น", "ทางด้านหลัง", ("my", "your", "her")),
}
_OWNER = {"my": "ของฉัน", "your": "ของเธอ", "his": "ของเขา", "her": "ของเธอ"}

# verb -> ((english forms), raw, normal, polite, parts)
_ALL = tuple(_PARTS)
_VERBS = {
    "lick": (("lick", "licking", "licked"), "เลีย", "เลีย", "ใช้ลิ้นกับ",
             ("cock", "dick", "balls", "pussy", "clit", "nipples", "tits", "ass", "butthole")),
    "suck": (("suck", "sucking", "sucked"), "ดูด", "ดูด", "ใช้ปากกับ",
             ("cock", "dick", "balls", "clit", "nipples", "tits", "boobs", "breasts")),
    "touch": (("touch", "touching", "touched"), "จับ", "สัมผัส", "สัมผัส", _ALL),
    "rub": (("rub", "rubbing", "rubbed"), "ถู", "ถู", "ลูบ",
            ("cock", "dick", "balls", "pussy", "clit", "nipples", "tits", "ass")),
    "squeeze": (("squeeze", "squeezing", "squeezed"), "บีบ", "บีบ", "บีบ",
                ("balls", "tits", "boobs", "breasts", "nipples", "ass", "butt")),
    "grab": (("grab", "grabbing", "grabbed"), "ขยำ", "คว้า", "จับ",
             ("cock", "dick", "balls", "tits", "boobs", "breasts", "ass", "butt")),
    "kiss": (("kiss", "kissing", "kissed"), "จูบ", "จูบ", "จุมพิต",
             ("cock", "pussy", "tits", "breasts", "nipples", "ass")),
    "finger": (("finger", "fingering", "fingered"), "เอานิ้วแหย่", "ใช้นิ้วกับ", "ใช้นิ้วสัมผัส",
               ("pussy", "clit", "ass", "butthole")),
    "fondle": (("fondle", "fondling", "fondled"), "ลูบคลำ", "ลูบคลำ", "ลูบไล้",
               ("balls", "tits", "boobs", "breasts", "ass")),
    "spank": (("spank", "spanking", "spanked"), "ตี", "ตี", "ตี", ("ass", "butt")),
    "stroke": (("stroke", "stroking", "stroked"), "ชัก", "ลูบ", "ลูบ", ("cock", "dick", "balls")),
    "play with": (("play with", "playing with", "played with"), "เล่น", "เล่นกับ", "สัมผัส",
                  ("cock", "dick", "balls", "pussy", "clit", "tits", "boobs", "breasts", "nipples")),
}


def _hints() -> tuple[dict[str, str], dict[str, tuple[str, str]]]:
    raw: dict[str, str] = {}
    milder: dict[str, tuple[str, str]] = {}

    def put(english: str, strong: str, normal: str, polite: str) -> None:
        raw[english] = strong
        if (normal, polite) != (strong, strong):
            milder[english] = (normal, polite)

    for part, (strong, normal, polite, owners) in _PARTS.items():
        for owner in owners:
            who = _OWNER[owner]
            put(f"{owner} {part}", strong + who, normal + who, polite + who)
    for forms, v_strong, v_normal, v_polite, parts in _VERBS.values():
        for part in parts:
            strong, normal, polite, owners = _PARTS[part]
            for owner in owners:
                who = _OWNER[owner]
                for form in forms:
                    put(f"{form} {owner} {part}", v_strong + strong + who,
                        v_normal + normal + who, v_polite + polite + who)
    return raw, milder


HINTS, MILDER_HINTS = _hints()

# ---------------------------------------------------------------- stat changes

_STAT_SHAPES = (
    ("max {}", "{}สูงสุด"), ("min {}", "{}ต่ำสุด"), ("{} level", "ระดับ{}"),
    ("{} points", "แต้ม{}"), ("{} exp", "EXP {}"), ("{} bonus", "โบนัส{}"),
)


def stats(base: dict[str, str]) -> dict[str, str]:
    """"Max Stamina", "Lust Level", ... for every plain stat."""
    out = dict(base)
    for name, thai in base.items():
        if " " in name:
            continue
        for english, shape in _STAT_SHAPES:
            out.setdefault(english.format(name), shape.format(thai))
    return out


# ---------------------------------------------------------- *actions* and noises

# verb|thai -- only used between asterisks, so it cannot clash with a button
_ACTIONS = """
moan|คราง
groan|ครางต่ำ
whimper|ครางหงิง
gasp|สะดุ้งเฮือก
pant|หอบ
sigh|ถอนหายใจ
giggle|หัวเราะคิก
laugh|หัวเราะ
chuckle|หัวเราะหึๆ
snicker|หัวเราะเยาะ
smile|ยิ้ม
grin|ยิ้มกว้าง
smirk|ยิ้มมุมปาก
pout|ทำปากยื่น
frown|ขมวดคิ้ว
blush|หน้าแดง
cry|ร้องไห้
sob|สะอื้น
sniffle|สูดจมูก
sniff|ดม
scream|กรีดร้อง
shout|ตะโกน
yell|ตะคอก
whisper|กระซิบ
mumble|พึมพำ
mutter|บ่นอุบอิบ
murmur|กระซิบกระซาบ
stammer|พูดตะกุกตะกัก
hum|ฮัมเพลง
whistle|ผิวปาก
yawn|หาว
snore|กรน
cough|ไอ
sneeze|จาม
hiccup|สะอึก
burp|เรอ
gulp|กลืนน้ำลาย
swallow|กลืน
slurp|ดูดเสียงดัง
sip|จิบ
lick|เลีย
suck|ดูด
kiss|จูบ
smooch|จุ๊บ
peck|จุ๊บเบาๆ
bite|กัด
nibble|งับเบาๆ
chew|เคี้ยว
munch|เคี้ยวหม่ำ
drool|น้ำลายไหล
spit|ถ่มน้ำลาย
breathe|หายใจ
inhale|สูดหายใจเข้า
exhale|ผ่อนลมหายใจ
shiver|สั่นสะท้าน
tremble|ตัวสั่น
quiver|สั่นระริก
shudder|สะท้าน
twitch|กระตุก
jerk|สะดุ้ง
flinch|ผงะ
squirm|บิดตัว
wriggle|ดิ้นยุกยิก
writhe|บิดเร่า
arch|แอ่นตัว
thrust|กระแทก
grind|บดเบียด
ride|ขย่ม
bounce|เด้ง
sway|โยกตัว
rock|โยก
squeeze|บีบ
grab|คว้า
grope|ลวนลาม
fondle|ลูบคลำ
rub|ถู
stroke|ลูบ
caress|ลูบไล้
pat|ตบเบาๆ
slap|ตบ
spank|ตีก้น
pinch|หยิก
poke|จิ้ม
tickle|จั๊กจี้
scratch|เกา
massage|นวด
hug|กอด
cuddle|กอดซุก
snuggle|ซุกตัว
nuzzle|ซุกไซ้
embrace|โอบกอด
push|ผลัก
pull|ดึง
drag|ลาก
pin|กดตรึง
straddle|นั่งคร่อม
kneel|คุกเข่า
bow|โค้งคำนับ
nod|พยักหน้า
shrug|ยักไหล่
wink|ขยิบตา
blink|กะพริบตา
stare|จ้อง
glare|จ้องเขม็ง
gaze|จ้องมอง
peek|แอบมอง
glance|ชำเลือง
squint|หรี่ตา
point|ชี้
wave|โบกมือ
clap|ปรบมือ
cheer|โห่ร้องดีใจ
jump|กระโดด
skip|กระโดดโลดเต้น
dance|เต้น
stretch|บิดขี้เกียจ
fidget|อยู่ไม่สุข
pace|เดินวนไปมา
stumble|สะดุด
trip|สะดุดล้ม
fall|ล้ม
sit|นั่งลง
stand|ยืนขึ้น
lean|เอนตัว
turn|หันไป
walk|เดิน
run|วิ่ง
tiptoe|ย่องเบาๆ
knock|เคาะ
tap|แตะ
click|คลิก
buzz|สั่นครืด
ring|ดังกริ๊ง
beep|ดังปี๊บ
creak|ดังเอี๊ยด
thud|ดังตุบ
bang|ดังปัง
crash|ดังโครม
splash|สาดกระเซ็น
drip|หยดติ๋งๆ
squirt|พุ่งกระฉูด
gush|ทะลักออกมา
throb|เต้นตุบๆ
pulse|เต้นเป็นจังหวะ
faint|เป็นลม
collapse|ทรุดลง
relax|ผ่อนคลาย
struggle|ดิ้นรน
resist|ขัดขืน
freeze|ตัวแข็งทื่อ
"""

_ADVERBS = {
    "softly": "เบาๆ", "loudly": "เสียงดัง", "quietly": "เงียบๆ", "nervously": "อย่างประหม่า",
    "shyly": "อย่างเขินอาย", "happily": "อย่างมีความสุข", "weakly": "อย่างอ่อนแรง",
    "slowly": "ช้าๆ", "gently": "อย่างอ่อนโยน",
}
_DOUBLED = {
    "grin", "sob", "nod", "shrug", "hum", "sip", "rub", "grab", "pat", "clap", "skip", "pin", "trip",
    "drag", "tap", "spit", "drip", "throb", "sit", "run",
}


def _forms(verb: str) -> list[str]:
    stem = verb + verb[-1] if verb in _DOUBLED else verb
    if verb.endswith("y") and verb[-2] not in "aeiou":
        third, ing, past = verb[:-1] + "ies", verb + "ing", verb[:-1] + "ied"
    else:
        third = verb + ("es" if verb.endswith(("s", "ch", "sh", "x", "z")) else "s")
        if verb.endswith("e"):
            ing, past = verb[:-1] + "ing", verb + "d"
        else:
            ing, past = stem + "ing", stem + "ed"
    return [verb, third, ing, past]


ACTIONS: dict[str, str] = {
    form: thai
    for verb, thai in (line.split("|") for line in _ACTIONS.strip().splitlines())
    for form in _forms(verb)
}


def action(word: str, adverb: str = "") -> str | None:
    """Thai for the inside of "*giggles softly*", else None."""
    thai = ACTIONS.get(word.lower())
    if thai is None or (adverb and adverb.lower() not in _ADVERBS):
        return None
    return thai + _ADVERBS.get(adverb.lower(), "")

# ------------------------------------------------------- whole dirty-talk lines
# "Lick my pussy harder!" -- only when it is the whole line. No pronoun for the
# speaker in the Thai, since a table cannot know who is talking.

_REQUESTS = (
    ("{}", "{}ให้หน่อย"), ("please {}", "ได้โปรด{}ที"), ("{} please", "{}ให้ทีนะ"),
    ("{} more", "{}อีกสิ"), ("{} harder", "{}แรงๆ"), ("{} slowly", "ค่อยๆ {}"),
    ("{} gently", "{}เบาๆ"), ("{} now", "{}เดี๋ยวนี้"), ("{} like that", "{}แบบนั้นแหละ"),
)
_ASKING = (
    ("don't {v} my {p}", "อย่า{t}นะ"), ("stop {ing} my {p}", "เลิก{t}ได้แล้ว"),
    ("i want to {v} your {p}", "อยาก{t}ของเธอ"), ("can i {v} your {p}", "ขอ{t}ของเธอได้ไหม"),
    ("let me {v} your {p}", "ขอ{t}ของเธอหน่อย"),
)


def _lines() -> dict[str, tuple[str, str, str]]:
    out: dict[str, tuple[str, str, str]] = {}
    for verb, (forms, v_raw, v_normal, v_polite, parts) in _VERBS.items():
        for part in parts:
            p_raw, p_normal, p_polite, owners = _PARTS[part]
            if verb == "suck" and part in ("cock", "dick"):
                v1 = "อม"
            else:
                v1 = v_raw
            thai = (v1 + p_raw, v_normal + p_normal, v_polite + p_polite)
            if "my" in owners:
                for english, shape in _REQUESTS:
                    out[english.format(f"{verb} my {part}")] = tuple(shape.format(t) for t in thai)
            for english, shape in _ASKING:
                if ("your" if "your" in english else "my") in owners:
                    out[english.format(v=verb, ing=forms[1], p=part)] = tuple(shape.format(t=t) for t in thai)
    return out


LINES = _lines()
_LEVEL = {"raw": 0, "normal": 1, "polite": 2}


def line(key: str, tone: str) -> str | None:
    levels = LINES.get(key)
    return None if levels is None else levels[_LEVEL.get(tone, 0)]
