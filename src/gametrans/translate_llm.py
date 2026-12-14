"""Primary translator: Typhoon-Translate 1.5 (4B, GGUF) served by a local
llama-server on 127.0.0.1. Chosen over NLLB-200 from a side-by-side on game
dialogue (tools/bakeoff_llm.py, DECISIONS.md): far better Thai at about the
same latency on an RTX 3080.

The model takes plain text plus a numbered rule list, so game vocabulary it
gets wrong is added as a rule -- only when the term is in the sentence, to
keep prompts short.

No guardrails are built into the model; it translates adult game text as
written.
"""
from __future__ import annotations

import atexit
import hashlib
import json
import logging
import re
import subprocess
import threading
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Mapping, Sequence

from gametrans import composed, tones
from gametrans.interjections import uncensor
from gametrans.llm_server import LlamaServerProcess, is_server_running
from gametrans.vocab_hints import VOCAB

logger = logging.getLogger("gametrans.translate_llm")

_CONTEXT_LINES = 2
_CONTEXT_MAX_CHARS = 200

_HEAD = (
    "Translate the following English text into Thai, strictly following the rules "
    "below and return only the translated text."
)
_RULES = (
    "The text is from an adult visual novel game. Use natural spoken Thai.",
    tones.RULES["raw"],  # replaced per level in build_prompt
    "Keep names, numbers, and currency letters such as P or PP unchanged.",
    "Do not add ครับ or ค่ะ.",
    "Address the listener as เธอ.",
    "Translate idioms and slang by their meaning, never word for word.",
    "Leave no English words except names.",
)
# a button or item name gets its own instructions: told it is a visual novel
# line, the model spells the English sounds in Thai ("ฟรอสต์ แวนด์")
_LABEL_HEAD = (
    "Translate this video game item or menu name into Thai. Translate the meaning; "
    "do not spell the English sounds in Thai. Return only the Thai name."
)
# words the model got wrong or drifted on; matched as whole words
_HINTS = {
    "horny": "มีอารมณ์",
    "turned on": "มีอารมณ์",
    "pervert": "โรคจิต",
    "balance": "ยอดคงเหลือ",
    "purchase": "ซื้อ",
    "cum": "น้ำกาม",
    # explicit vocabulary: without these the model invents unrelated words
    "going to cum": "จะเสร็จแล้ว",
    "gonna cum": "จะเสร็จแล้ว",
    "cumming": "เสร็จ",
    "came all over": "แตกใส่",
    "came inside": "แตกใน",
    "creampie": "แตกใน",
    "orgasm": "ถึงจุดสุดยอด",
    "have sex": "มีเซ็กส์",
    "fuck me": "เย็ดฉัน",
    "fuck you harder": "เย็ดเธอแรงขึ้น",
    "cock": "ควย",
    "dick move": "นิสัยเสีย",
    "my dick": "ควยของฉัน",
    "your dick": "ควยของคุณ",
    "his dick": "ควยของเขา",
    "suck my": "อม",
    "pussy": "หี",
    "blowjob": "อมควย",
    "blow job": "อมควย",
    "slut": "ร่าน",
    "lick": "เลีย",
    "nipple": "หัวนม",
    "nipples": "หัวนม",
    "tits": "นม",
    "boobs": "นม",
    "masturbate": "ช่วยตัวเอง",
    "masturbating": "ช่วยตัวเอง",
    "handjob": "ใช้มือช่วย",
    "hand job": "ใช้มือช่วย",
    "boner": "ควยแข็ง",
    "erection": "อาการแข็งตัว",
    "clit": "เม็ดแตด",
    "anal": "ทางประตูหลัง",
    "in heat": "ติดสัด",
    "jerk off": "ชักว่าว",
    "knock me up": "ทำฉันท้อง",
    "lewd": "ลามก",
    "such a tease": "ชอบยั่ว",
    # "fuck" alone is usually a curse, so only the sexual forms
    "want to fuck": "อยากเย็ด",
    "wanna fuck": "อยากเย็ด",
    "fucked": "เย็ดกัน",
    "fucked up": "ทำพัง",
    "so fucked": "ซวยแล้ว",
    "fucking me": "เย็ดฉัน",
    "finger me": "ใช้นิ้วแหย่ฉัน",
    "orgasms": "ถึงจุดสุดยอด",
    "cum inside": "แตกใน",
    # idioms the model takes literally
    "suit yourself": "ตามใจเธอ",
    "give me a break": "พอเลยน่า",
    "call it a day": "พอแค่นี้สำหรับวันนี้",
    "my bad": "ฉันผิดเอง",
    "cut it out": "พอได้แล้ว",
    "hook up": "มีอะไรกัน",
    "stamina": "พลังกาย",
    "out of your league": "สูงเกินเอื้อม",
    "get lost": "ไสหัวไป",
    "get lost, creep": "ไสหัวไป ไอ้โรคจิต",
    "strip for me": "แก้ผ้าให้ฉันดู",
    "sucking": "ดูด",
    # profanity inside a sentence
    "fucking idiot": "ไอ้โง่เอ๊ย",
    "piece of shit": "ไอ้สวะ",
    "get your shit together": "ตั้งสติหน่อย",
    "fuck with me": "ลองดีกับฉัน",
    "give a fuck": "สนห่าอะไร",
    "shut the fuck up": "หุบปากไปเลย",
    "full of shit": "ตอแหล",
    "bullshit": "ตอแหล",
    "holy shit": "เชี่ยเอ๊ย",
    "little shit": "ไอ้ตัวแสบ",
    "shit": "ชิบหาย",
    "motherfucker": "ไอ้สัตว์",
    "son of a bitch": "ไอ้ชาติหมา",
    "bitch": "อีเวร",
    "bastard": "ไอ้สารเลว",
    "asshole": "ไอ้เวร",
    "dumbass": "ไอ้โง่",
    "douchebag": "ไอ้เฮงซวย",
    "cunt": "อีสารเลว",
    "whore": "กะหรี่",
    "filthy whore": "กะหรี่สกปรก",
    "mating press": "ท่ากดทับ",
    "such a dick": "นิสัยเหี้ย",
    "a jerk": "คนนิสัยแย่",
    "piss off": "ไสหัวไป",
    "pissed off": "โมโห",
    "screw this": "ช่างแม่ง",
    "screw you": "ไปตายซะ",
    "screw it in": "ขันให้แน่น",
    "kiss my ass": "ไปตายซะ",
    "retarded": "ปัญญาอ่อน",
    "you're dead": "เธอตายแน่",
    "deepthroat": "อมลึกถึงคอ",
    "deep throat": "อมลึกถึงคอ",
    "show more skin": "โชว์เนื้อหนังมากขึ้น",
    "bad girl": "สาวดื้อ",
    "suspicion": "ความสงสัย",
    "dexterity": "ความคล่องแคล่ว",
    # more body, act, item and insult words the model got wrong
    "areola": "ลานหัวนม",
    "areolas": "ลานหัวนม",
    "his shaft": "แท่งควยของเขา",
    "his member": "ควยของเขา",
    "nether lips": "กลีบหี",
    "crotch": "เป้า",
    "her folds": "กลีบหีของเธอ",
    "my privates": "ของสงวนของฉัน",
    "butthole": "รูตูด",
    "her rack": "หน้าอกของเธอ",
    "went down on": "ใช้ปากให้",
    "titjob": "ใช้นมหนีบ",
    "tit job": "ใช้นมหนีบ",
    "footjob": "ใช้เท้าช่วย",
    "foot job": "ใช้เท้าช่วย",
    "doggy style": "ท่าหมา",
    "squirted": "น้ำพุ่ง",
    "squirting": "น้ำพุ่ง",
    "ride my cock": "ขย่มควยฉัน",
    "grind against": "ถูไถ",
    "eat me out": "เลียหีให้ฉัน",
    "suck on": "ดูด",
    "spank": "ตีก้น",
    "pound me": "กระแทกฉัน",
    "choke me": "บีบคอฉัน",
    "milk you dry": "รีดน้ำเธอให้หมดตัว",
    "rock hard": "แข็งโป๊ก",
    "i'm getting hard": "ฉันเริ่มแข็งแล้ว",
    "edge me": "ทำให้ฉันค้างไว้ก่อนเสร็จ",
    "a virgin": "ซิง",
    "on the pill": "กินยาคุม",
    "simp": "พวกคลั่งรักเขาข้างเดียว",
    "nympho": "คนติดเซ็กส์",
    "insatiable": "ไม่รู้จักพอ",
    "lube": "เจลหล่อลื่น",
    "thong": "จีสตริง",
    "skimpy": "วาบหวิว",
    "love hotel": "โรงแรมม่านรูด",
    "nudes": "รูปโป๊",
    "a nude": "รูปโป๊",
    "livestream": "ไลฟ์สด",
    "livestreaming": "กำลังไลฟ์สด",
    "camgirl": "สาวไลฟ์แคม",
    "want more skin": "อยากให้โชว์เนื้อหนังมากขึ้น",
    "netorare": "โดนแย่งคนรัก",
    "arousal": "อารมณ์ทางเพศ",
    "libido": "ความต้องการทางเพศ",
    "your corruption": "ค่าใจแตกของเธอ",
    "dirty old man": "ตาแก่ลามก",
    "prude": "คนหัวโบราณ",
    "minx": "ยัยตัวแสบ",
    "gold digger": "ผู้หญิงจับคนรวย",
    "he's a player": "เขาเป็นคนเจ้าชู้",
    "man-whore": "ผู้ชายสำส่อน",
    "skank": "อีร่าน",
    "hussy": "ยัยใจง่าย",
    "sick freak": "ไอ้โรคจิต",
    "peeping tom": "ไอ้ถ้ำมอง",
    "molester": "ไอ้โรคจิตชอบลวนลาม",
    "jackass": "ไอ้งั่ง",
    "dipshit": "ไอ้ควาย",
    "piece of trash": "ไอ้สวะ",
    "cut the crap": "เลิกตอแหลได้แล้ว",
    "full of crap": "ตอแหลทั้งเพ",
    "fuck this shit": "ช่างแม่งแล้ว",
    "pain in the ass": "ตัวน่ารำคาญฉิบหาย",
    "kick his ass": "อัดมันให้น่วม",
    "move your ass": "รีบขยับตูดหน่อย",
    "got some nerve": "กล้าดียังไง",
    "made out on": "จูบนัวกันบน",
    "made out with": "จูบนัวกับ",
    "unloaded on my": "แตกใส่",
    "unloaded on her": "แตกใส่เธอ",
    "his balls": "ไข่ของเขา",
    "my balls": "ไข่ของฉัน",
    "filthy pig": "ไอ้หมูสกปรก",
    "spread your legs": "อ้าขา",
    "not so rough": "อย่ารุนแรงนัก",
    "be gentle": "ทำเบาๆ นะ",
    "cum for me": "เสร็จให้ฉันดูสิ",
    "on your knees": "คุกเข่าลง",
    "say you want it": "พูดมาสิว่าอยากได้",
    "hymen": "เยื่อพรหมจรรย์",
    "foreskin": "หนังหุ้มปลาย",
    "g-spot": "จุดจีสปอต",
    "pre-cum": "น้ำหล่อลื่น",
    "love juices": "น้ำหล่อลื่น",
    "pubic hair": "ขนเพชร",
    "morning wood": "ควยโด่ตอนเช้า",
    "hard-on": "ควยแข็ง",
    "huge knockers": "นมใหญ่เบิ้ม",
    "her jugs": "เต้าของเธอ",
    "threesome": "เซ็กส์สามคน",
    "orgy": "เซ็กส์หมู่",
    "gangbang": "รุมเย็ด",
    "masturbation": "การช่วยตัวเอง",
    "foreplay": "การเล้าโลม",
    "oral sex": "ออรัลเซ็กส์",
    "rimjob": "เลียตูด",
    "voyeur": "พวกถ้ำมอง",
    "exhibitionist": "คนชอบโชว์",
    "dry humping": "ถูไถกันทั้งเสื้อผ้า",
    "impregnate me": "ทำให้ฉันท้อง",
    "cowgirl position": "ท่าผู้หญิงอยู่บน",
    "missionary position": "ท่ามิชชันนารี",
    "cuckold": "คนถูกสวมเขา",
    "sugar daddy": "เสี่ยเลี้ยง",
    "pimp": "แมงดา",
    "strip club": "บาร์เปลื้องผ้า",
    "lap dance": "เต้นยั่วบนตัก",
    "hentai": "เฮนไต",
    "drugged drink": "เครื่องดื่มที่ใส่ยา",
    "fetish": "ความชอบเฉพาะทาง",
    "kinks": "รสนิยมบนเตียง",
    "kinky": "หื่นแปลกๆ",
    "turn me on": "ทำให้ฉันมีอารมณ์",
    "turns me on": "ทำให้ฉันมีอารมณ์",
    "turned me on": "ทำให้ฉันมีอารมณ์",
    "perverted": "โรคจิต",
    "perv": "โรคจิต",
    "hickey": "รอยดูด",
    "hickeys": "รอยดูด",
    "topless": "เปลือยอก",
    "buck naked": "แก้ผ้าล่อนจ้อน",
    "skinny dipping": "แก้ผ้าเล่นน้ำ",
    "got laid": "ได้นอนกับคนแล้ว",
    "spread your cheeks": "แหวกก้น",
    "on all fours": "คลานสี่ขา",
    "wrap your lips around": "ใช้ปากอม",
    "ravish": "จัดหนัก",
    "straddled": "นั่งคร่อม",
    "swallow my load": "กลืนน้ำของฉันให้หมด",
    "blew his load": "แตกจนหมด",
    "blow my load": "แตก",
    "going to nut": "จะแตกแล้ว",
    "don't cum yet": "อย่าเพิ่งแตก",
    "bareback": "แบบสด",
    "knocked up": "ท้อง",
    "missed my period": "ประจำเดือนขาด",
    "well endowed": "ของใหญ่มาก",
    "flat-chested": "อกแบน",
    "huge bust": "หน้าอกใหญ่เบิ้ม",
    "voluptuous": "อวบอั๋น",
    "sicko": "ไอ้โรคจิต",
    "mistress": "นายหญิง",
    "sex toy": "ของเล่นบนเตียง",
    "booty call": "นัดมานอนด้วย",
    "netflix and chill": "ดูหนังแล้วต่อด้วยมีอะไรกัน",
    "sleeps around": "มั่วไปทั่ว",
    "two-timer": "คนคบซ้อน",
    "ogling": "จ้องตาเป็นมัน",
    "jerking off": "ชักว่าว",
    "stroking himself": "ชักว่าวอยู่",
    "touching yourself": "ช่วยตัวเอง",
    "fingering herself": "เอานิ้วแหย่ตัวเอง",
    "sniff": "ดม",
    "spanking": "การตีก้น",
    "slipped a finger inside": "สอดนิ้วเข้าไปข้างใน",
    "cheeks of her ass": "แก้มก้นของเธอ",
    "deep inside": "ลึกเข้าไปข้างใน",
    "going down on": "ใช้ปากให้",
    "making out": "จูบนัวกัน",
    "heavy petting": "ลูบคลำกันหนักๆ",
    "sexting": "แชตเสียว",
    "dirty talk": "พูดจาหื่นๆ",
    "one more round": "อีกสักยก",
    "morning after pill": "ยาคุมฉุกเฉิน",
    "birth control": "ยาคุม",
    "morning sickness": "อาการแพ้ท้อง",
    "pregnancy test": "ที่ตรวจครรภ์",
    "brothel": "ซ่อง",
    "hooker": "กะหรี่",
    "call girl": "สาวไซด์ไลน์",
    "stripper": "นักเต้นเปลื้องผ้า",
    "pole dancing": "เต้นรูดเสา",
    "peepshow": "โชว์ถ้ำมอง",
    "glory hole": "รูสวรรค์",
    "pervy": "หื่น",
    "lecherous": "หื่นกาม",
    "horny bastard": "ไอ้หื่น",
    "your bulge": "เป้าตุงของเธอ",
    "his bulge": "เป้าตุงของเขา",
    "let's make out": "มาจูบนัวกัน",
    "wanna make out": "อยากจูบนัวกันไหม",
    "take it all in your mouth": "อมให้หมด",
}

# hand-written entries win over composed ones
_HINTS = {**VOCAB, **composed.HINTS, **_HINTS}


# phrases that mean something else only in a sex scene
_SCENE_HINTS = {
    "not so hard": "อย่าแรงนัก",
    "about to cum": "จะเสร็จแล้ว",
    "i'm coming": "ฉันจะเสร็จแล้ว",
    "i'm gonna come": "ฉันจะเสร็จแล้ว",
    "i'm so close": "ฉันใกล้เสร็จแล้ว",
    "i'm so wet": "ฉันแฉะมาก",
    "put it in": "ใส่เข้ามา",
    "suck it": "อมมัน",
    "gonna shoot": "จะแตกแล้ว",
    "about to explode": "จะแตกแล้ว",
    "i'm on the edge": "ฉันใกล้เสร็จแล้ว",
    "i'm dripping": "ฉันแฉะเยิ้มแล้ว",
    "going to explode": "จะแตกแล้ว",
    "i'm sore": "ฉันระบมไปหมด",
    "his seed": "น้ำเชื้อของเขา",
    "i came already": "เสร็จไปแล้ว",
    "did you just come": "เพิ่งเสร็จไปใช่ไหม",
    "don't make me come": "อย่าเพิ่งทำให้เสร็จ",
    "i'm about to burst": "จะแตกแล้ว",
    "keep it in": "คาไว้ข้างใน",
    "fooling around": "นัวเนียกัน",
    "fooled around": "นัวเนียกัน",
    "fool around": "นัวเนียกัน",
    "submissive": "ชอบเป็นฝ่ายถูกคุม",
    "make out": "จูบนัว",
    "my load": "น้ำของฉัน",
}
_SEXUAL_SCENE_RE = re.compile(
    r"(?<!\w)(breasts?|tits|boobs|nipples?|pussy|cock|panties|naked|sex|cum|cumming|moan\w*|horny|turned on|"
    r"inside me|touch(ing)? me|so (hard|big)|suck(ing)?|lick(ing)?|hold it)(?!\w)",
    re.IGNORECASE,
)


def _matching_terms(text: str, table: Mapping[str, str]) -> list[tuple[str, str]]:
    lowered = text.lower()
    return [
        (term, thai) for term, thai in table.items()
        if term and term.lower() in lowered and re.search(rf"(?<!\w){re.escape(term)}(?!\w)", text, re.IGNORECASE)
    ]


def _drop_covered(found: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """"going to cum" wins over "cum": two rules for one word confuse the model."""
    return [
        (term, thai) for term, thai in found
        if not any(
            term != other and re.search(rf"(?<!\w){re.escape(term)}(?!\w)", other, re.IGNORECASE)
            for other, _ in found
        )
    ]


def is_dialogue(text: str) -> bool:
    """A spoken line, as opposed to a button or an item name."""
    words = text.split()
    return len(words) >= 4 or (len(words) >= 2 and text.rstrip()[-1:] in ".!?…~)")


def build_messages(
    text: str,
    glossary: Mapping[str, str] | None = None,
    context: Sequence[tuple[str, str]] = (),
    tone: str = tones.DEFAULT,
    speaker: str | None = None,
) -> list[dict]:
    """Earlier dialogue goes in as already-answered turns, so the model knows
    who and what "it", "that" or "I'm coming" refers to without translating
    the old lines again."""
    messages: list[dict] = []
    recent = [source for source, _ in context][-_CONTEXT_LINES:]
    sexual_scene = any(_SEXUAL_SCENE_RE.search(line) for line in [*recent, text])
    if is_dialogue(text):
        earlier = [
            (source, thai) for source, thai in context
            # not the sentence itself, nor a half-typed copy of it
            if not text.startswith(source) and not source.startswith(text) and len(source) <= _CONTEXT_MAX_CHARS
        ]
        for source, thai in earlier[-_CONTEXT_LINES:]:
            messages.append({"role": "user", "content": build_prompt(source, glossary, tone=tone)})
            messages.append({"role": "assistant", "content": thai})
    prompt = build_prompt(text, glossary, sexual_scene, tone, speaker if is_dialogue(text) else None)
    messages.append({"role": "user", "content": prompt})
    return messages


def cache_key(
    text: str,
    earlier: Sequence[str] = (),
    tone: str = tones.DEFAULT,
    speaker: str | None = None,
    terms: Mapping[str, str] | None = None,
    game: str = "",
) -> str:
    """The sentence, tagged with whatever would change its translation here:
    scene, language level, a male speaker, or one of this game's own terms.
    Untagged sentences are shared by everything."""
    key = context_key(text, earlier)
    if tone != tones.DEFAULT and _matching_terms(text, dict.fromkeys(tones.depends_on_tone(), "")):
        key += f"  [{tones.LABELS[tone]}]"
    if speaker == "m" and is_dialogue(text):
        key += "  [ชาย]"
    if terms and _matching_terms(text, terms):
        key += f"  [{game}]"
    return key


def context_key(text: str, earlier: Sequence[str]) -> str:
    """Cache key: a phrase that means something else in a sex scene is cached
    separately there, so neither scene inherits the other's translation."""
    plain = text.replace("\u2019", "'")
    if _matching_terms(plain, _SCENE_HINTS) and any(
        _SEXUAL_SCENE_RE.search(line) for line in earlier[-_CONTEXT_LINES:]
    ):
        return f"{text}  [18+]"
    return text


def rules_id() -> str:
    """Changes whenever the prompt rules do, so old cached output is redone."""
    rules = json.dumps([_RULES, _LABEL_HEAD, _HINTS, _SCENE_HINTS, tones.TABLES], ensure_ascii=False, sort_keys=True)
    return hashlib.sha1(rules.encode("utf-8")).hexdigest()[:12]


def build_prompt(
    text: str,
    glossary: Mapping[str, str] | None = None,
    sexual_scene: bool = False,
    tone: str = tones.DEFAULT,
    speaker: str | None = None,
) -> str:
    hints = {**_HINTS, **tones.hints(tone)}
    if sexual_scene:
        hints.update(_SCENE_HINTS)
        text_for_match = text.replace("\u2019", "'")
    else:
        text_for_match = text
    for term, thai in (glossary or {}).items():
        hints[term.lower()] = thai
    for_term = 'Translate "{}" as "{}".'.format
    matched = [for_term(term, thai) for term, thai in _drop_covered(_matching_terms(text_for_match, hints))]
    if not is_dialogue(text):
        return "\n".join([_LABEL_HEAD, *matched, text])
    base = [tones.RULES[tone] if rule == tones.RULES["raw"] else rule for rule in _RULES]
    if speaker == "m":  # Thai "I" depends on it; a woman is the model's default
        base.append("The speaker is a man: translate I and me as ผม.")
    rules = base + matched
    numbered = "\n".join(f"{i}. {rule}" for i, rule in enumerate(rules, 1))
    return f"{_HEAD}\nRules:\n{numbered}\nSource Text:\n{text}"


def _kill_with_parent(process: subprocess.Popen) -> None:
    """Windows job object: llama-server dies even if this app is killed, so
    it can never linger holding several GB of VRAM."""
    try:
        import ctypes
        from ctypes import wintypes

        class BASIC(ctypes.Structure):
            _fields_ = [
                ("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
                ("SchedulingClass", wintypes.DWORD),
            ]

        class EXTENDED(ctypes.Structure):
            _fields_ = [
                ("BasicLimitInformation", BASIC), ("IoInfo", ctypes.c_uint64 * 6),
                ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t),
            ]

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateJobObjectW.restype = wintypes.HANDLE
        kernel32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        kernel32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        job = kernel32.CreateJobObjectW(None, None)
        info = EXTENDED()
        info.BasicLimitInformation.LimitFlags = 0x2000  # KILL_ON_JOB_CLOSE
        kernel32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info))
        kernel32.AssignProcessToJobObject(job, int(process._handle))  # noqa: SLF001
        _jobs.append(job)  # the handle must stay open for the app's lifetime
    except Exception as exc:  # noqa: BLE001 - best effort only
        logger.warning("translate_llm: could not tie llama-server to this process (%s)", exc)


_jobs: list = []
_servers: dict[tuple, LlamaServerProcess] = {}
_servers_lock = threading.Lock()


def _stop_servers() -> None:
    with _servers_lock:
        for server in _servers.values():
            server.stop()
        _servers.clear()


atexit.register(_stop_servers)


class LlmTranslator:
    """translate(texts) -> list[str]. Takes the original English (no
    placeholder protection needed, unlike the NMT fallback)."""

    name = "typhoon-translate1.5-4b"
    wants_raw_text = True
    wants_context = True  # context: (english, thai) pairs, oldest first
    tier = 2

    def __init__(
        self,
        server_path: str,
        model_path: str,
        port: int = 8089,
        parallel: int = 4,
        glossary: Mapping[str, str] | None = None,
        timeout_s: float = 20.0,
    ) -> None:
        # absolute: CreateProcess does not resolve "runtime/llama/x.exe"
        self.server_path = str(Path(server_path).resolve())
        self.model_path = str(Path(model_path).resolve())
        self.port = port
        self.parallel = max(1, parallel)
        self.glossary = dict(glossary or {})
        self.timeout_s = timeout_s
        self._pool = ThreadPoolExecutor(max_workers=self.parallel, thread_name_prefix="llm")

    @property
    def max_batch(self) -> int:
        return self.parallel

    def start(self) -> bool:
        """Start (or reuse) the server. False means: use the fallback."""
        if not Path(self.server_path).exists() or not Path(self.model_path).exists():
            logger.warning("translate_llm: llama-server or model missing (run scripts/download_models.ps1)")
            return False
        key = (self.server_path, self.model_path, self.port)
        with _servers_lock:
            server = _servers.get(key)
            if server is not None and server.is_running:
                return True
            if is_server_running(port=self.port):
                logger.warning("translate_llm: port %d is already serving something -- not using it", self.port)
                return False
            server = LlamaServerProcess(
                self.server_path, self.model_path, port=self.port,
                extra_args=["-ngl", "99", "-c", str(2048 * self.parallel), "--parallel", str(self.parallel)],
            )
            if not server.start(startup_timeout_s=90.0):
                server.stop()
                return False
            if server.process is not None:
                _kill_with_parent(server.process)
            _servers[key] = server
        return True

    def _one(
        self, text: str, context: Sequence[tuple[str, str]] = (), tone: str = tones.DEFAULT,
        speaker: str | None = None, terms: Mapping[str, str] | None = None,
    ) -> str:
        payload = json.dumps({
            "messages": build_messages(
                uncensor(text), {**self.glossary, **(terms or {})}, context, tones.normalize(tone), speaker,
            ),
            "temperature": 0,
            "max_tokens": min(400, 40 + 3 * len(text)),
        }).encode("utf-8")
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/v1/chat/completions",
            data=payload, headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_s) as response:
                data = json.loads(response.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"].strip()
        except (urllib.error.URLError, OSError, KeyError, IndexError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"llama-server call failed: {exc}") from exc

    def translate(
        self,
        texts: Sequence[str],
        context: Sequence[tuple[str, str]] = (),
        tone: str = tones.DEFAULT,
        speakers: Sequence[str | None] = (),
        terms: Mapping[str, str] | None = None,
    ) -> list[str]:
        """speakers: "m", "f" or None for each text."""
        who = list(speakers) or [None] * len(texts)
        return list(self._pool.map(
            lambda pair: self._one(pair[0], context, tone, pair[1], terms), zip(texts, who)
        ))
