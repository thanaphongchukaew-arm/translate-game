"""Idioms and gamer vocabulary the model takes literally. Each is added to the
prompt only when it appears in the line, matched as whole words, so only
phrases with one likely meaning in a game belong here ("boss" or "seal" alone
do not).
"""
from __future__ import annotations

_TABLE = """
# idioms
got your back|อยู่ข้างเธอ
have your back|อยู่ข้างเธอ
nailed it|ทำได้เยี่ยมมาก
cut me some slack|เบาๆ กับฉันหน่อย
give me some slack|เบาๆ กับฉันหน่อย
no cap|พูดจริงๆ นะ
pulling my leg|อำฉันเล่น
i'm all ears|ว่ามาเลย ฟังอยู่
get your hopes up|ตั้งความหวังไว้สูง
on my case|จู้จี้ฉัน
the last straw|ฟางเส้นสุดท้าย
a rain check|ขอเป็นโอกาสหน้า
barking up the wrong tree|เข้าใจผิดคนแล้ว
slipped my mind|ลืมไปสนิท
hang in there|สู้ๆ นะ อดทนไว้
blew me off|เบี้ยวนัดฉัน
jump to conclusions|ด่วนสรุป
wiped out|หมดแรง
rings a bell|คุ้นๆ อยู่
quit stalling|เลิกถ่วงเวลาได้แล้ว
on thin ice|ใกล้โดนดีแล้ว
a piece of cake|ง่ายนิดเดียว
got cold feet|ปอดขึ้นมา
messing with you|แกล้งเธอเล่น
in the loop|คอยอัปเดตให้รู้
a close call|เกือบไปแล้ว
don't sweat it|ไม่ต้องคิดมาก
hit the hay|เข้านอน
hit the sack|เข้านอน
under the table|แบบลับๆ
once in a blue moon|นานๆ ครั้ง
costs an arm and a leg|แพงหูฉี่
on the same page|เข้าใจตรงกัน
the ball is in your court|ถึงตาเธอตัดสินใจแล้ว
bite the bullet|กัดฟันทำ
spill the beans|หลุดความลับ
let the cat out of the bag|หลุดความลับ
up in the air|ยังไม่แน่นอน
call it quits|พอแค่นี้
a blessing in disguise|โชคดีในคราวเคราะห์
the elephant in the room|เรื่องที่ทุกคนเลี่ยงจะพูดถึง
add insult to injury|ซ้ำเติม
miss the boat|พลาดโอกาส
keep your chin up|อย่าเพิ่งท้อ
lose your temper|ฟิวส์ขาด
lost it|สติแตก
freaking out|สติแตก
chill out|ใจเย็นๆ
i'm down|เอาด้วย
i'm game|เอาด้วย
no biggie|เรื่องเล็ก
for real|จริงดิ
i'm beat|ฉันหมดแรงแล้ว
hit on me|จีบฉัน
hitting on|จีบ
stood me up|เบี้ยวนัดฉัน
ghosted me|หายเงียบไปจากฉัน
spaced out|เหม่อไป
drama queen|คนเล่นใหญ่
a total flop|ล้มไม่เป็นท่า
a total jerk|คนนิสัยแย่สุดๆ
make it up to me|ชดเชยให้ฉัน
a long shot|โอกาสริบหรี่
heads up|เตือนไว้ก่อนนะ
you wish|ฝันไปเถอะ
as if|ฝันไปเถอะ
get over it|ทำใจซะ
screwed up|ทำพัง
fall back|ถอย
hear back|รอคำตอบ
# games
the seal is|ผนึก
that blade|ดาบเล่มนั้น
the boss is|บอส
fire damage|ดาเมจไฟ
ice damage|ดาเมจน้ำแข็ง
damage taken|ความเสียหายที่ได้รับ
tanking|รับบทแทงก์
the tank|ตัวแทงก์
healer|ฮีลเลอร์
the raid|เรด
dungeon|ดันเจี้ยน
my build|บิลด์ของฉัน
this patch|แพตช์นี้
rare mount|สัตว์ขี่หายาก
got wrecked|โดนยับ
carry me|แบกฉัน
the carry|ที่ช่วยแบก
loot|ของดรอป
spawn point|จุดเกิด
pull yet|ดึงมอน
we wiped|ตี้แตก
rez me|ชุบฉัน
inv me|เชิญฉันเข้าตี้
lfg|หาตี้
pm me|ทักแชตส่วนตัวมา
dm me|ทักแชตส่วนตัวมา
afk|ไม่อยู่หน้าจอ
brb|เดี๋ยวมา
gg|จีจี
nerf|เนิร์ฟ
buffed|โดนบัฟ
cooldown|คูลดาวน์
aggro|แอกโกร
respawn|เกิดใหม่
stun|ทำให้มึน
stuns|ทำให้มึน
critical hit|คริติคอล
stacks up to|ซ้อนทับได้สูงสุด
the portal|ประตูมิติ
mages|จอมเวท
my lord|นายท่าน
this action|สิ่งนี้
hold the line|ต้านแนวไว้
sound the retreat|ส่งสัญญาณถอยทัพ
"""

VOCAB: dict[str, str] = dict(
    line.split("|") for line in _TABLE.splitlines() if line and not line.startswith("#")
)
