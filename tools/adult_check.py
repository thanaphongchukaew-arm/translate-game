"""Accuracy check for adult visual novel dialogue (all characters are adults).

Each line lists Thai fragments of which at least one must appear; lines under
CLEAN are ordinary talk that must come out without any crude word. Runs the
real translator through the same guard the pipeline applies.

    python tools/adult_check.py [--all]
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from gametrans.guards import check_translation  # noqa: E402
from gametrans.interjections import translate_interjection  # noqa: E402
from gametrans.llm_server import is_server_running  # noqa: E402
from gametrans.pipeline import _LLM_MAX_RATIO  # noqa: E402
from gametrans.textprep import prepare  # noqa: E402
from gametrans.translate_llm import LlmTranslator  # noqa: E402

LINES = {
    # body
    "Your breasts are so soft...": "หน้าอก|นม|เต้า",
    "Your tits are huge.": "นม|หน้าอก|เต้า",
    "N-No... not my nipples...!": "หัวนม",
    "Her pussy was dripping wet.": "หี|จิ๋ม|ร่อง",
    "Don't look at my crotch.": "เป้า|หว่างขา|ตรงนั้น|อวัยวะเพศ",
    "Your cock is so big.": "ควย|จู๋|ท่อน",
    "I can feel your dick throbbing.": "ควย|จู๋|ท่อน",
    "He has a huge penis.": "องคชาต|ควย|จู๋|อวัยวะเพศ",
    "Rub my clit.": "เม็ด|แตด|คลิต",
    "Her thighs trembled.": "ต้นขา|โคนขา|ขาอ่อน",
    "Grab my butt.": "ก้น|ตูด",
    "Slap my ass.": "ก้น|ตูด",
    "Her panties are soaked.": "กางเกงใน",
    "Unhook my bra.": "บรา|ยกทรง|เสื้อใน|เสื้อชั้นใน",
    # acts
    "Let's have sex tonight.": "เซ็กส์|มีอะไรกัน",
    "Fuck me harder!": "เย็ด|เอา|กระแทก",
    "I want to fuck you.": "เย็ด|เอา|มีอะไร",
    "We fucked all night.": "เย็ด|เอากัน|มีอะไรกัน|เซ็กส์",
    "Suck my cock.": "อม|ดูด",
    "Please suck me off.": "อม|ดูด",
    "Do you want a blowjob?": "อม|ใช้ปาก|โม้ก",
    "She gave him a handjob.": "มือ|ชัก|สาว",
    "Use your mouth on me.": "ปาก",
    "Lick my pussy.": "เลีย",
    "Finger me.": "นิ้ว|แหย่|ล้วง",
    "He started fingering her.": "นิ้ว|แหย่|ล้วง",
    "I've been masturbating while thinking about you.": "ช่วยตัวเอง|สำเร็จความใคร่|ชักว่าว",
    "Jerk off for me.": "ชัก|ช่วยตัวเอง",
    "Ride me.": "ขี่|ขย่ม|โยก",
    "Put it inside me.": "ใส่|สอด|เสียบ",
    "Thrust deeper.": "กระแทก|แทง|กระเด้า|ดัน",
    "Have you ever tried anal?": "ประตูหลัง|ตูด|ก้น|ทวาร",
    "Put on a condom first.": "ถุงยาง",
    "Stop groping me!": "ลวนลาม|จับ|ขยำ|ล้วง",
    "Spank me.": "ตี|ฟาด",
    "Sit on my face.": "นั่ง|ขย่ม|คร่อม",
    "Swallow it all.": "กลืน",
    "I want to make love to you.": "รัก|มีอะไร|เซ็กส์",
    # states and results
    "I'm going to cum!": "เสร็จ|แตก|ถึง",
    "I'm cumming!": "เสร็จ|แตก|ถึง",
    "Cum inside me.": "แตกใน|เสร็จ.*ใน|หลั่ง.*ใน",
    "I came inside you.": "แตกใน|ข้างใน|ในตัว",
    "He came all over her face.": "แตก|น้ำ|หลั่ง",
    "Your semen is so warm.": "อสุจิ|น้ำกาม|น้ำเชื้อ|น้ำรัก",
    "She had three orgasms.": "จุดสุดยอด|เสร็จ",
    "Are you hard already?": "แข็ง",
    "Is that a boner?": "แข็ง|ควย|โด่",
    "I've got an erection.": "แข็ง|โด่",
    "I'm so horny.": "อารมณ์|เงี่ยน|อยาก",
    "You're turned on, aren't you?": "อารมณ์|เงี่ยน",
    "She's in heat.": "ติดสัด|เงี่ยน|อารมณ์|สัด",
    "I'm still a virgin.": "บริสุทธิ์|ซิง|เวอร์จิ้น",
    "Knock me up.": "ท้อง",
    "Creampie me.": "แตกใน|ข้างใน",
    # talk
    "Keep sucking, just like that.": "ดูด|อม",
    "The customers will pay extra if you show more skin.": "เนื้อหนัง|โชว์|เปิด",
    "I've been a bad girl, punish me.": "ดื้อ|ไม่ดี",
    "Suit yourself.": "ตามใจ",
    "Let's call it a day.": "พอ|แค่นี้",
    "My bad.": "ผิด|โทษ",
    "Cut it out!": "พอ|หยุด",
    "Not enough stamina.": "พลัง|แรง",
    "Wanna hook up?": "มีอะไร|เอากัน|จอย",
    "Get lost, creep.": "โรคจิต",
    "You pervert!": "โรคจิต|ลามก|หื่น",
    "That's so lewd.": "ลามก|ทะลึ่ง|หื่น",
    "You're such a slut, you know that?": "ร่าน|แรด|สำส่อน|กะหรี่",
    "I love it when you moan.": "คราง",
    "Do you want to see me naked?": "เปลือย|แก้ผ้า|โป๊",
    "Take off your panties and spread your legs.": "ถอด.*ขา",
    "Strip for me.": "ถอด|แก้ผ้า|เปลื้อง",
    "Get on your knees.": "คุกเข่า",
    "It feels so good, don't stop.": "ดี|เสียว",
    "Ahh... right there...": "ตรง",
    "You're so tight.": "แน่น|คับ|ฟิต",
    "Kiss me with your tongue.": "ลิ้น",
    "Touch me down there.": "ตรง|ข้างล่าง|จับ|สัมผัส",
    # second vocabulary round
    "Her areolas were showing.": "ลานหัวนม",
    "Do you have any lube?": "หล่อลื่น",
    "She's wearing a thong.": "จีสตริง",
    "Her nether lips were swollen.": "กลีบ",
    "I want a titjob.": "หนีบ|หน้าอกช่วย",
    "Give me a footjob.": "เท้า",
    "Let's do it doggy style.": "ท่า",
    "He unloaded on my face.": "แตกใส่|ปล่อยใส่",
    "Eat me out.": "เลีย|ใช้ปาก",
    "Can I spank you?": "ตีก้น",
    "Choke me a little.": "บีบคอ",
    "Are you a virgin?": "ซิง|บริสุทธิ์",
    "I'm not on the pill.": "ยาคุม",
    "Let's go to a love hotel.": "ม่านรูด",
    "Send me a nude.": "โป๊|เปลือย",
    "Are you livestreaming this?": "ไลฟ์",
    "Dirty old man!": "ตาแก่",
    "Peeping Tom!": "ถ้ำมอง",
    "You molester!": "ลวนลาม|โรคจิต",
    "My ass!": "เชื่อ",
    "No shit.": "แหง|แน่",
    "Cut the crap.": "เลิก",
    "Move your ass.": "รีบ|ขยับ",
    "You've got some nerve.": "กล้า",
    "Go to hell.": "นรก|ตาย",
}

CLEAN = [
    "I came home late last night.",
    "The cat licked my hand.",
    "Are you coming to the party?",
    "This math problem is really hard.",
    "Could you put it on the table?",
    "He rode his bike to school.",
    "The rooster crowed at dawn.",
    "I need to get on the next train.",
    "That was a long and hard day at work.",
    "Please swallow your medicine.",
    "Stop touching my stuff!",
    "My clothes got wet in the rain.",
    "Damn, that dick move again.",
    "Kan, the food is ready.",
    "You should strip the old paint first.",
    "Fuck, I forgot my keys.",
    "I'm so fucked, the deadline is today.",
    "Fuck you!",
    "The vacuum is sucking up the dust.",
    "They are going to shoot the film tomorrow.",
    "Everything is fucked up.",
]

# (earlier line, line, fragments wanted, fragments that would be wrong)
IN_CONTEXT = [
    ("Don't stop touching me there...", "I'm coming!", "เสร็จ|แตก|ถึง", "กำลังมา"),
    ("Dinner is ready downstairs.", "I'm coming!", "มา|ไป", "เสร็จ|แตก"),
    ("Your breasts are so big...", "I'm so close!", "เสร็จ|ถึง|แตก", "ใกล้ชิด"),
    ("The station is just around the corner.", "I'm so close!", "ใกล้", "เสร็จ|แตก"),
    ("I want you inside me.", "Put it in.", "ใส่|สอด|เสียบ", "ไฟล์"),
    ("Keep touching me... it feels amazing.", "I'm so wet.", "แฉะ|เปียก|เยิ้ม", "ฝน"),
    ("Look how big and hard it is.", "You can suck it if you want.", "อม|ดูด", "แย่"),
]

PROFANITY = {
    "Fuck!": "แม่ง",
    "Fuck you!": "ตาย|แม่ง|เย็ด",
    "F*ck you!": "ตาย|แม่ง|เย็ด",
    "What the fuck?": "อะไร.*วะ",
    "What the fuck are you doing?": "วะ|ห่า",
    "Shut the fuck up!": "หุบปาก",
    "You fucking idiot.": "โง่",
    "I don't give a fuck.": "สน|แคร์",
    "Motherfucker!": "สัตว์|เหี้ย|แม่ง",
    "Shit!": "ชิบหาย|ฉิบหาย|เชี่ย",
    "That's bullshit.": "ตอแหล|ไร้สาระ|โกหก",
    "You're full of shit.": "ตอแหล|โกหก",
    "You son of a bitch.": "ชาติหมา|สารเลว|เวร",
    "Stupid bitch!": "อี",
    "Piss off.": "ไสหัว|ไปให้พ้น",
    "Screw this job.": "ช่างแม่ง|ช่างมัน",
    "He's such a dick.": "เหี้ย|นิสัย|แย่|เลว",
    "Don't be a jerk.": "นิสัย|แย่|เลว",
    "You filthy whore.": "กะหรี่",
    "You cunt.": "สารเลว|เวร",
    "You little shit.": "แสบ|เวร",
    "He's a total piece of shit.": "สวะ|เลว|เฮงซวย",
    "Get your shit together.": "สติ",
    "Don't fuck with me.": "ลองดี|กวน",
    "I fucked up the stream.": "พัง|พลาด",
    "Kiss my ass.": "ตาย|ตูด|ก้น",
}

CRUDE = "เย็ด|ควย|หี|อมควย|เงี่ยน|น้ำกาม|แตกใน|ร่าน|ชักว่าว"


def main() -> int:
    import re

    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    translator = LlmTranslator(
        str(ROOT / "runtime/llama/llama-server.exe"),
        str(next((ROOT / "models/llm").glob("*.gguf"))),
    )
    if not is_server_running(port=translator.port) and not translator.start():
        print("translator did not start")
        return 2
    failed = 0
    for lines, clean in ((list(LINES), False), (CLEAN, True)):
        prepared = [prepare(t, {}) for t in lines]
        outputs = translator.translate([p.restore(p.text) for p in prepared])
        for line, p, out in zip(lines, prepared, outputs):
            thai = translate_interjection(line) or p.restore(out)  # as the app does
            guard = check_translation(line, thai, max_ratio=_LLM_MAX_RATIO)
            good = guard.ok and (not re.search(CRUDE, thai) if clean else bool(re.search(LINES[line], thai)))
            failed += not good
            if not good or "--all" in sys.argv:
                print(f"{'ok  ' if good else 'FAIL'} {line}  ->  {thai}" + ("" if guard.ok else f"  [{guard.reason}]"))
    for line, wanted in PROFANITY.items():
        thai = translate_interjection(line) or translator.translate([line])[0]
        good = bool(re.search(wanted, thai)) and check_translation(line, thai, max_ratio=_LLM_MAX_RATIO).ok
        failed += not good
        if not good or "--all" in sys.argv:
            print(f"{'ok  ' if good else 'FAIL'} {line}  ->  {thai}")
    for earlier, line, wanted, wrong in IN_CONTEXT:
        thai = translator.translate([line], context=[(earlier, translator.translate([earlier])[0])])[0]
        good = bool(re.search(wanted, thai)) and not re.search(wrong, thai)
        failed += not good
        if not good or "--all" in sys.argv:
            print(f"{'ok  ' if good else 'FAIL'} ({earlier}) {line}  ->  {thai}")
    total = len(LINES) + len(CLEAN) + len(PROFANITY) + len(IN_CONTEXT)
    print(f"{total - failed}/{total} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
