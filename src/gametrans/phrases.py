"""Short lines and labels that need no model. Each is used only when it is the
WHOLE text on screen, so nothing here can bend the translation of a longer
sentence.

The Thai avoids ฉัน / ครับ / ค่ะ: a table cannot know who is speaking.

LINES  speech: matched ignoring case, commas and closing punctuation
CRUDE  the same, as english|raw|normal|polite
LABELS menus, items, places, stats: matched only without punctuation, so
       "Sleep" the button is translated here and "Sleep." the line is not
"""
from __future__ import annotations

_LINES = """
# everyday scene talk
dinner's ready|ข้าวเย็นเสร็จแล้ว
time for bed|ได้เวลานอนแล้ว
wake up|ตื่นได้แล้ว
get up|ลุกขึ้นได้แล้ว
you're late|มาสายนะ
i'm late|สายแล้ว
let's go|ไปกันเถอะ
let's eat|กินกันเถอะ
let's see|ไหนดูซิ
let me think|ขอคิดก่อน
let me explain|ขออธิบายก่อน
you first|เชิญก่อนเลย
after you|เชิญก่อน
your turn|ถึงตาเธอแล้ว
my turn|ตาเราแล้ว
once more|อีกครั้ง
one more time|อีกรอบนึง
that's all|แค่นี้แหละ
that's it|แค่นั้นแหละ
there you go|นั่นไง
here you go|เอ้านี่
here it is|นี่ไง
over here|ทางนี้
over there|ตรงโน้น
this way|ทางนี้
what a day|วันนี้หนักจริงๆ
so tired|เหนื่อยจัง
so hot|ร้อนจัง
so cold|หนาวจัง
i'm full|อิ่มแล้ว
that was close|เกือบไปแล้ว
phew that was close|เฮ้อ เกือบไปแล้ว
never again|จะไม่มีอีกแล้ว
just this once|แค่ครั้งเดียวนะ
keep it a secret|เก็บเป็นความลับนะ
don't tell anyone|อย่าบอกใครนะ
i won't tell|ไม่บอกใครหรอก
you promised|สัญญาแล้วนะ
i knew it|ว่าแล้วเชียว
told you so|บอกแล้วใช่ไหม
my mistake|ผิดเองแหละ
good point|ก็น่าคิด
no comment|ไม่ขอพูด
suit me|แบบนี้ก็ดี
of all things|อะไรจะขนาดนั้น

# greetings and leaving
hello there|สวัสดีจ้ะ
hi|หวัดดี
hi there|หวัดดีจ้ะ
hey|นี่
hey there|ว่าไง
hey you|นี่ เธอ
yo|ว่าไง
good morning|อรุณสวัสดิ์
good afternoon|สวัสดีตอนบ่าย
good evening|สวัสดีตอนเย็น
good night|ราตรีสวัสดิ์
goodnight|ราตรีสวัสดิ์
sweet dreams|ฝันดีนะ
sleep well|หลับฝันดีนะ
goodbye|ลาก่อน
good bye|ลาก่อน
bye|บาย
bye bye|บ๊ายบาย
see you|แล้วเจอกัน
see you later|ไว้เจอกันนะ
see you soon|แล้วเจอกันเร็วๆ นี้
see you tomorrow|พรุ่งนี้เจอกัน
see ya|เจอกัน
later|ไว้เจอกัน
take care|ดูแลตัวเองนะ
welcome|ยินดีต้อนรับ
welcome back|กลับมาแล้วเหรอ
welcome home|กลับบ้านมาแล้วเหรอ
i'm home|กลับมาแล้ว
i'm back|กลับมาแล้ว
long time no see|ไม่เจอกันนานเลย
how are you|เป็นยังไงบ้าง
how are you doing|เป็นไงบ้าง
how's it going|เป็นไงบ้าง
what's up|ว่าไง
nice to meet you|ยินดีที่ได้รู้จัก
have a nice day|ขอให้เป็นวันที่ดีนะ
have a good one|โชคดีนะ
good luck|โชคดีนะ
# thanks and apologies
thanks|ขอบใจ
thank you|ขอบคุณ
thank you so much|ขอบคุณมากเลย
thanks a lot|ขอบใจมาก
thanks for everything|ขอบคุณสำหรับทุกอย่าง
you're welcome|ไม่เป็นไร
no problem|ไม่มีปัญหา
don't mention it|ไม่ต้องเกรงใจ
my pleasure|ด้วยความยินดี
sorry|ขอโทษ
i'm sorry|ขอโทษ
i'm so sorry|ขอโทษจริงๆ
so sorry|ขอโทษจริงๆ
my apologies|ต้องขออภัย
excuse me|ขอโทษนะ
pardon|ว่าไงนะ
it's okay|ไม่เป็นไร
it's fine|ไม่เป็นไรหรอก
that's okay|ไม่เป็นไร
no worries|ไม่ต้องห่วง
never mind|ช่างมันเถอะ
forget it|ลืมมันไปซะ
forgive me|ยกโทษให้ด้วย
# agreeing and refusing
yes|ใช่
yeah|ใช่
yep|ใช่
yup|ใช่
nope|ไม่
no way|ไม่มีทาง
of course|แน่นอน
of course not|ไม่ใช่แน่นอน
sure|ได้สิ
sure thing|ได้เลย
okay|โอเค
ok|โอเค
alright|ก็ได้
all right|ก็ได้
got it|เข้าใจแล้ว
understood|รับทราบ
i see|อย่างนี้นี่เอง
i understand|เข้าใจ
i don't understand|ไม่เข้าใจ
i don't know|ไม่รู้สิ
i dunno|ไม่รู้สิ
no idea|ไม่รู้เลย
who knows|ใครจะรู้
maybe|อาจจะ
maybe not|อาจจะไม่
probably|น่าจะ
probably not|คงไม่
definitely|แน่นอน
absolutely|แน่นอนที่สุด
absolutely not|ไม่มีทางเด็ดขาด
not really|ก็ไม่เชิง
not at all|ไม่เลย
not yet|ยังก่อน
not now|ตอนนี้ไม่ได้
not today|วันนี้ไม่ได้
i guess|ก็คงงั้น
i guess so|ก็คงอย่างนั้น
i think so|คิดว่าใช่
i hope so|หวังว่าอย่างนั้น
if you say so|ถ้าว่าอย่างนั้นก็ตามนั้น
fair enough|ก็มีเหตุผล
deal|ตกลง
it's a deal|ตกลงตามนั้น
no deal|ไม่ตกลง
agreed|เห็นด้วย
exactly|ใช่เลย
indeed|จริงด้วย
true|จริง
that's true|ก็จริง
that's right|ถูกต้อง
you're right|เธอพูดถูก
you're wrong|เธอเข้าใจผิดแล้ว
suit yourself|ตามใจ
whatever|ช่างเถอะ
as you wish|ตามที่ต้องการเลย
# questions
really|จริงเหรอ
are you sure|แน่ใจเหรอ
you sure|แน่ใจนะ
what|อะไร
what now|อะไรอีกล่ะ
what is it|มีอะไรเหรอ
what's wrong|เป็นอะไรไป
what happened|เกิดอะไรขึ้น
what's going on|เกิดอะไรขึ้นเนี่ย
what do you mean|หมายความว่าไง
what do you want|ต้องการอะไร
what are you doing|ทำอะไรอยู่
what did you say|ว่าไงนะ
say what|อะไรนะ
why|ทำไม
why not|ทำไมจะไม่ล่ะ
how|ยังไง
how so|ยังไงเหรอ
how come|ทำไมล่ะ
who|ใคร
who's there|ใครน่ะ
who are you|เธอเป็นใคร
where|ที่ไหน
where are you going|จะไปไหน
when|เมื่อไหร่
which one|อันไหน
is that so|อย่างนั้นเหรอ
is that all|แค่นั้นเหรอ
are you okay|เป็นอะไรหรือเปล่า
you okay|โอเคไหม
you alright|ไหวไหม
can i help you|มีอะไรให้ช่วยไหม
may i come in|ขอเข้าไปได้ไหม
ready|พร้อมไหม
you ready|พร้อมหรือยัง
# asking and telling
wait|เดี๋ยว
wait a minute|เดี๋ยวก่อน
wait a second|แป๊บนึง
just a moment|สักครู่นะ
just a sec|แป๊บนะ
hold on|รอเดี๋ยว
hang on|เดี๋ยวก่อน
stop|หยุดนะ
stop it|หยุดได้แล้ว
stop that|เลิกทำแบบนั้น
don't do that|อย่าทำแบบนั้น
please stop|หยุดเถอะ ขอร้อง
please don't|อย่าเลยนะ
please|ได้โปรด
pretty please|นะ นะ ขอร้อง
help|ช่วยด้วย
help me|ช่วยด้วย
somebody help|ใครก็ได้ช่วยด้วย
let go|ปล่อยนะ
let go of me|ปล่อยนะ
get out|ออกไป
get out of here|ออกไปจากที่นี่
go away|ไปให้พ้น
leave me alone|อย่ามายุ่ง
back off|ถอยไป
stay back|อย่าเข้ามา
come here|มานี่สิ
come in|เข้ามาสิ
follow me|ตามมา
look|ดูสิ
look at me|มองตาสิ
listen|ฟังนะ
listen to me|ฟังให้ดี
be quiet|เงียบๆ หน่อย
shut up|หุบปาก
keep quiet|เงียบไว้
calm down|ใจเย็นๆ
relax|ใจเย็น ผ่อนคลายหน่อย
take it easy|ใจเย็นๆ
hurry up|เร็วเข้า
slow down|ช้าลงหน่อย
watch out|ระวัง
look out|ระวังตัว
be careful|ระวังด้วยนะ
don't worry|ไม่ต้องห่วง
don't be shy|ไม่ต้องอาย
don't be scared|ไม่ต้องกลัว
trust me|เชื่อใจได้เลย
believe me|เชื่อเถอะ
i promise|สัญญา
promise me|สัญญานะ
i swear|สาบานได้
# feelings
i love you|รักนะ
i love you too|รักเหมือนกัน
i like you|ชอบนะ
i miss you|คิดถึงนะ
i missed you|คิดถึงจัง
i hate you|เกลียดที่สุด
you're cute|เธอน่ารักจัง
you're beautiful|เธอสวยมาก
you look great|ดูดีมากเลย
so cute|น่ารักจัง
how cute|น่ารักอะไรขนาดนี้
how sweet|น่ารักจังเลย
how rude|เสียมารยาทจริง
how dare you|กล้าดียังไง
shame on you|น่าไม่อายจริงๆ
i'm scared|กลัวจัง
i'm tired|เหนื่อยจัง
i'm sleepy|ง่วงจัง
i'm hungry|หิวแล้ว
i'm bored|เบื่อจัง
i'm fine|สบายดี
i'm okay|ไม่เป็นไร
i'm busy|ติดธุระอยู่
i'm serious|พูดจริงนะ
i'm kidding|ล้อเล่นน่า
just kidding|ล้อเล่นน่ะ
you're kidding|ล้อเล่นใช่ไหม
you're joking|ล้อกันเล่นแน่ๆ
seriously|เอาจริงดิ
that's enough|พอได้แล้ว
enough|พอที
i'm done|พอกันที
i give up|ยอมแพ้แล้ว
i can't|ไม่ไหว
i can't take it anymore|ทนไม่ไหวแล้ว
this is bad|แย่แล้วสิ
this is so embarrassing|น่าอายชะมัด
how embarrassing|น่าอายจัง
i'm so embarrassed|อายจะตายอยู่แล้ว
what a relief|โล่งอกไปที
thank goodness|โชคดีจริงๆ
thank god|ขอบคุณสวรรค์
what a shame|น่าเสียดาย
too bad|แย่หน่อยนะ
that's terrible|แย่มากเลย
that's great|เยี่ยมเลย
that's amazing|สุดยอดไปเลย
great|เยี่ยม
awesome|เจ๋งไปเลย
amazing|สุดยอด
perfect|เพอร์เฟกต์
nice|ดีเลย
cool|เจ๋ง
good job|เก่งมาก
well done|ทำได้ดีมาก
congratulations|ยินดีด้วย
happy birthday|สุขสันต์วันเกิด
cheers|ชนแก้ว
enjoy|ขอให้สนุกนะ
surprise|เซอร์ไพรส์
oh well|ช่วยไม่ได้นะ
oh dear|ตายแล้ว
oh my|ตายจริง
my god|พระเจ้าช่วย
good grief|ให้ตายเถอะ
goodness|คุณพระช่วย
no kidding|ไม่จริงน่า
unbelievable|ไม่อยากจะเชื่อ
impossible|เป็นไปไม่ได้
ridiculous|ไร้สาระสิ้นดี
nonsense|เหลวไหล
# intimate talk
kiss me|จูบหน่อยสิ
hold me|กอดแน่นๆ หน่อย
hug me|กอดหน่อยสิ
touch me|สัมผัสตรงนี้สิ
touch me more|สัมผัสอีกสิ
don't touch me|อย่ามาแตะตัว
don't look|อย่ามองนะ
don't stare|อย่าจ้องแบบนั้น
don't stop|อย่าหยุดนะ
keep going|ทำต่อไป
more|อีก
more please|ขออีก
harder|แรงอีก
faster|เร็วอีก
slower|ช้าๆ หน่อย
deeper|ลึกอีก
right there|ตรงนั้นแหละ
just like that|แบบนั้นแหละ
like this|แบบนี้เหรอ
not there|ตรงนั้นไม่ได้
it feels good|รู้สึกดีจัง
that feels good|ดีจังเลย
so good|ดีมากเลย
so warm|อุ่นจัง
so soft|นุ่มจัง
be gentle|เบาๆ นะ
it hurts|เจ็บ
that hurts|เจ็บนะ
does it hurt|เจ็บไหม
not here|ตรงนี้ไม่ได้
someone might see|เดี๋ยวมีคนเห็น
someone's coming|มีคนมา
lock the door|ล็อกประตูสิ
close your eyes|หลับตาสิ
open your eyes|ลืมตาสิ
sit down|นั่งลง
lie down|นอนลง
stand up|ลุกขึ้น
turn around|หันหลังสิ
show me|ให้ดูหน่อยสิ
let me see|ขอดูหน่อย
take off your clothes|ถอดเสื้อผ้าสิ
strip|ถอดซะ
good boy|เด็กดี
good girl|เด็กดี
naughty|ซนจริงๆ
naughty girl|เด็กซน
you're so naughty|เธอนี่ซนจริงๆ
you're teasing me|แกล้งกันใช่ไหม
stop teasing|เลิกแกล้งได้แล้ว
"""

_CRUDE = """
damn you|ไอ้บ้าเอ๊ย|ให้ตายสิ เธอนี่|ร้ายจริงๆ เลย
damn it all|ฉิบหายหมดแล้ว|ให้ตายสิ|แย่จริงๆ
oh damn|ฉิบหายแล้ว|ให้ตายสิ|แย่แล้ว
hell|ฉิบหาย|ให้ตายสิ|แย่จัง
hell no|ไม่มีทางเว้ย|ไม่มีทาง|ไม่เอาแน่
hell yeah|เออ แน่นอนสิวะ|แน่นอนสิ|ใช่เลย
oh hell|ซวยแล้วไง|ให้ตายสิ|แย่แล้ว
heck|บ้าเอ๊ย|ให้ตายสิ|แย่จัง
what the heck|อะไรกันวะ|อะไรกันเนี่ย|อะไรกันนี่
who the hell are you|มึงเป็นใครวะ|แกเป็นใครกันแน่|คุณเป็นใครกันแน่
what the hell are you doing|ทำเหี้ยอะไรของมึง|ทำบ้าอะไรของเธอ|ทำอะไรอยู่น่ะ
are you insane|บ้าไปแล้วเหรอวะ|บ้าไปแล้วเหรอ|สติดีอยู่หรือเปล่า
are you crazy|บ้าหรือไงวะ|บ้าหรือเปล่า|คิดอะไรอยู่
you're crazy|มึงมันบ้า|เธอมันบ้า|เธอนี่พิลึกจริง
you idiot|ไอ้โง่เอ๊ย|ตาบ้า|ซื่อบื้อจริง
idiot|ไอ้โง่|คนบ้า|ซื่อบื้อ
stupid|โง่ชะมัด|บ้าจริง|ไม่ฉลาดเลย
you're so stupid|มึงนี่โง่ฉิบหาย|เธอนี่โง่จริง|คิดหน่อยสิ
moron|ไอ้โง่|โง่จริง|ซื่อบื้อ
imbecile|ไอ้ปัญญานิ่ม|คนโง่|ซื่อบื้อ
loser|ไอ้ขี้แพ้|คนขี้แพ้|คนไม่เอาไหน
you loser|ไอ้ขี้แพ้เอ๊ย|คนขี้แพ้|คนไม่เอาไหน
freak|ไอ้ตัวประหลาด|คนประหลาด|คนแปลก
you freak|ไอ้โรคจิตเอ๊ย|คนโรคจิต|คนแปลก
weirdo|ไอ้พิลึก|คนพิลึก|คนแปลก
you weirdo|ไอ้พิลึกเอ๊ย|คนพิลึก|คนแปลก
jerk|ไอ้บ้า|คนนิสัยเสีย|คนใจร้าย
you jerk|ไอ้เวรเอ๊ย|คนนิสัยเสีย|คนใจร้าย
you pig|ไอ้หมูเอ๊ย|คนลามก|คนนิสัยไม่ดี
pig|ไอ้หมู|คนลามก|คนนิสัยไม่ดี
you animal|ไอ้สัตว์|ไอ้คนป่าเถื่อน|คนป่าเถื่อน
monster|ไอ้ปีศาจ|คนใจร้าย|คนใจร้าย
you monster|ไอ้สัตว์นรก|คนใจยักษ์|คนใจร้าย
trash|ไอ้สวะ|คนเฮงซวย|คนแย่ๆ
you trash|ไอ้สวะเอ๊ย|คนเฮงซวย|คนแย่ๆ
scum|ไอ้เดนคน|คนเลว|คนไม่ดี
you scum|ไอ้เดนคน|คนเลว|คนไม่ดี
filthy|สกปรกฉิบหาย|สกปรกจริง|ไม่สะอาดเลย
how disgusting|ทุเรศฉิบหาย|น่าขยะแขยง|ไม่น่ารักเลย
you're disgusting|มึงมันทุเรศ|เธอมันน่ารังเกียจ|เธอทำตัวไม่น่ารักเลย
you're the worst|มึงมันแย่ที่สุด|เธอแย่ที่สุด|เธอใจร้ายที่สุด
you suck|มึงมันห่วย|เธอมันห่วย|เธอไม่ได้เรื่อง
this sucks|ห่วยแตกฉิบหาย|แย่ชะมัด|ไม่ดีเลย
that sucks|ซวยฉิบหาย|แย่จัง|น่าเสียดาย
i hate this|เกลียดเรื่องเหี้ยนี่|เกลียดเรื่องแบบนี้|ไม่ชอบแบบนี้เลย
fuck this|ช่างแม่ง|ช่างมัน|พอกันที
fuck it|ช่างแม่งมัน|ช่างมันเถอะ|ช่างเถอะ
fuck yes|เออ โคตรดี|ใช่เลย|ดีมาก
fuck yeah|โคตรมันเลย|สุดยอด|เยี่ยมเลย
fuck no|ไม่มีทางเว้ย|ไม่มีทาง|ไม่เอา
fucking hell|เชี่ยเอ๊ย|ให้ตายสิ|แย่แล้ว
oh my fucking god|เชี่ย อะไรกันเนี่ย|โอ้พระเจ้า|โอ้พระเจ้า
you fucking idiot|ไอ้โง่ฉิบหาย|ไอ้โง่เอ๊ย|ซื่อบื้อจริงๆ
you fucker|ไอ้เวรตะไล|ไอ้บ้า|คนแย่
fucker|ไอ้เวร|ไอ้บ้า|คนแย่
dickhead|ไอ้หัวควย|ไอ้งั่ง|คนนิสัยเสีย
you dickhead|ไอ้หัวควยเอ๊ย|ไอ้งั่งเอ๊ย|คนนิสัยเสีย
shithead|ไอ้หัวขี้|ไอ้บ้า|คนแย่
crap this|ช่างหัวมัน|ช่างมัน|พอกันที
freaking hell|เชี่ยจริง|ให้ตายสิ|แย่จัง
sleazebag|ไอ้หื่น|คนหื่น|คนไม่น่าไว้ใจ
lecher|ไอ้บ้ากาม|คนหื่น|คนเจ้าชู้
you lecher|ไอ้บ้ากาม|คนหื่น|คนเจ้าชู้
horndog|ไอ้หื่นกาม|คนหื่น|คนคิดลึก
you horndog|ไอ้หื่นกามเอ๊ย|คนหื่น|คนคิดลึก
homewrecker|อีตัวทำบ้านแตก|คนแย่งแฟนชาวบ้าน|มือที่สาม
cheater|ไอ้คนนอกใจ|คนนอกใจ|คนไม่ซื่อสัตย์
traitor|ไอ้ทรยศ|คนทรยศ|คนทรยศ
"""

_LABELS = """
# more places, things and menu words
inbox|กล่องข้อความ
messages|ข้อความ
notifications|การแจ้งเตือน
contacts|รายชื่อติดต่อ
calendar|ปฏิทิน
schedule|ตารางเวลา
journal|บันทึกประจำวัน
notes|บันทึกย่อ
wallet|กระเป๋าเงิน
bank|ธนาคาร
work shift|กะทำงาน
part-time job|งานพาร์ตไทม์
day off|วันหยุด
overtime|ล่วงเวลา
salary|เงินเดือน
payment|การชำระเงิน
receipt|ใบเสร็จ
refund|คืนเงิน
subscription|การสมัครสมาชิก
membership|สมาชิกภาพ
donate|บริจาค
donation|เงินบริจาค
chat room|ห้องแชต
private show|โชว์ส่วนตัว
public show|โชว์สาธารณะ
go live|เริ่มไลฟ์
end stream|จบไลฟ์
set price|ตั้งราคา
banned|ถูกแบน
blocked|ถูกบล็อก
online|ออนไลน์
offline|ออฟไลน์
password|รหัสผ่าน
username|ชื่อผู้ใช้
log in|เข้าสู่ระบบ
log out|ออกจากระบบ
sign up|สมัครสมาชิก
laundry|ซักผ้า
dishes|ล้างจาน
trash can|ถังขยะ
drawer|ลิ้นชัก
closet|ตู้เก็บของ
bed|เตียง
sofa|โซฟา
desk|โต๊ะทำงาน
mirror|กระจก
window|หน้าต่าง
door|ประตู
stairs|บันได
elevator|ลิฟต์
locker room|ห้องล็อกเกอร์
changing room|ห้องแต่งตัว
dorm|หอพัก

# menus and settings
ring|แหวน
knock|เคาะ
lick|เลีย
slap|ตบ
sip|จิบ
tap|แตะ
snap|ดีดนิ้ว
slam|กระแทก
crash|ขัดข้อง
noise|เสียงรบกวน
more|เพิ่มเติม
ready|พร้อม
relax|ผ่อนคลาย
later|ภายหลัง
new|ใหม่
new item|ไอเทมใหม่
game over|จบเกม
try again|ลองอีกครั้ง
retry|ลองใหม่
restart|เริ่มใหม่
title screen|หน้าแรก
return to title|กลับหน้าแรก
quit game|ออกจากเกม
save game|บันทึกเกม
save slot|ช่องบันทึก
saved|บันทึกแล้ว
loading|กำลังโหลด
please wait|กรุณารอสักครู่
press any key|กดปุ่มใดก็ได้
click to continue|คลิกเพื่อไปต่อ
click to start|คลิกเพื่อเริ่ม
tap to start|แตะเพื่อเริ่ม
start|เริ่ม
stop|หยุด
ok|ตกลง
done|เสร็จสิ้น
accept|ยอมรับ
decline|ปฏิเสธ
refuse|ปฏิเสธ
agree|เห็นด้วย
disagree|ไม่เห็นด้วย
submit|ส่ง
send|ส่ง
receive|รับ
claim|รับรางวัล
collect|เก็บ
open|เปิด
closed|ปิดอยู่
enter|เข้า
leave|ออกไป
return|กลับ
go|ไป
go back|ย้อนกลับ
continue story|อ่านเรื่องต่อ
skip all|ข้ามทั้งหมด
skip unread|ข้ามที่ยังไม่อ่าน
auto mode|โหมดอัตโนมัติ
text log|ประวัติข้อความ
backlog|ประวัติบทสนทนา
preferences|การตั้งค่า
display|การแสดงผล
screen mode|โหมดหน้าจอ
resolution|ความละเอียด
brightness|ความสว่าง
master volume|เสียงรวม
music volume|เสียงเพลง
sound volume|เสียงเอฟเฟกต์
voice volume|เสียงพากย์
mute|ปิดเสียง
unmute|เปิดเสียง
key bindings|กำหนดปุ่ม
accessibility|การช่วยการเข้าถึง
on|เปิด
off|ปิด
enabled|เปิดใช้
disabled|ปิดใช้
low|ต่ำ
medium|กลาง
high|สูง
slow|ช้า
normal|ปกติ
fast|เร็ว
instant|ทันที
easy|ง่าย
hard|ยาก
difficulty|ระดับความยาก
tutorial|สอนการเล่น
hint|คำใบ้
hints|คำใบ้
tips|เคล็ดลับ
warning|คำเตือน
error|ข้อผิดพลาด
notice|ประกาศ
news|ข่าวสาร
update|อัปเดต
version|เวอร์ชัน
credits screen|รายชื่อทีมงาน
extras|เนื้อหาพิเศษ
cg gallery|คลังภาพ
scene replay|ดูฉากซ้ำ
music room|ห้องฟังเพลง
# character and progress
character|ตัวละคร
characters|ตัวละคร
relationship|ความสัมพันธ์
relationships|ความสัมพันธ์
status|สถานะ
level|เลเวล
level up|เลเวลอัป
experience|ค่าประสบการณ์
exp|ค่าประสบการณ์
points|คะแนน
score|คะแนน
rank|อันดับ
progress|ความคืบหน้า
goal|เป้าหมาย
goals|เป้าหมาย
objective|เป้าหมาย
objectives|เป้าหมาย
task|งาน
tasks|งาน
quests|ภารกิจ
main quest|ภารกิจหลัก
side quest|ภารกิจรอง
reward|รางวัล
rewards|รางวัล
completed|สำเร็จแล้ว
incomplete|ยังไม่สำเร็จ
failed|ล้มเหลว
success|สำเร็จ
failure|ล้มเหลว
new quest|ภารกิจใหม่
quest complete|ภารกิจสำเร็จ
achievement unlocked|ปลดล็อกความสำเร็จ
unlock|ปลดล็อก
required|ต้องมี
requirements|เงื่อนไข
requirements not met|ยังไม่ครบเงื่อนไข
bonus|โบนัส
penalty|บทลงโทษ
health|พลังชีวิต
strength|ความแข็งแรง
intelligence|สติปัญญา
wisdom|ไหวพริบ
agility|ความว่องไว
endurance|ความอดทน
luck|โชค
charisma|เสน่ห์ดึงดูด
confidence|ความมั่นใจ
willpower|พลังใจ
mood|อารมณ์
happiness|ความสุข
fatigue|ความเหนื่อยล้า
hunger|ความหิว
hygiene|ความสะอาด
reputation|ชื่อเสียง
popularity|ความนิยม
followers|ผู้ติดตาม
subscribers|สมาชิก
viewers|ผู้ชม
views|ยอดดู
likes|ยอดไลก์
tips received|ทิปที่ได้
income|รายได้
expenses|รายจ่าย
rent|ค่าเช่า
debt|หนี้
savings|เงินเก็บ
cost|ราคา
price|ราคา
total|รวม
discount|ส่วนลด
free|ฟรี
paid|จ่ายแล้ว
unpaid|ยังไม่จ่าย
# shop, items and clothes
store|ร้านค้า
market|ตลาด
cart|ตะกร้า
add to cart|ใส่ตะกร้า
checkout|ชำระเงิน
order|สั่งซื้อ
orders|คำสั่งซื้อ
delivery|การจัดส่ง
delivered|ส่งถึงแล้ว
in stock|มีสินค้า
out of stock|สินค้าหมด
quantity|จำนวน
item|ไอเทม
gift|ของขวัญ
gifts|ของขวัญ
give gift|ให้ของขวัญ
key item|ไอเทมสำคัญ
consumables|ของใช้สิ้นเปลือง
equipment|อุปกรณ์
clothes|เสื้อผ้า
clothing|เครื่องแต่งกาย
outfit|ชุด
outfits|ชุด
wardrobe|ตู้เสื้อผ้า
accessories|เครื่องประดับ
shirt|เสื้อเชิ้ต
t-shirt|เสื้อยืด
dress|ชุดเดรส
skirt|กระโปรง
pants|กางเกง
shorts|กางเกงขาสั้น
jeans|กางเกงยีนส์
uniform|เครื่องแบบ
school uniform|ชุดนักเรียนนักศึกษา
swimsuit|ชุดว่ายน้ำ
bikini|บิกินี
pajamas|ชุดนอน
nightgown|ชุดนอนกระโปรง
underwear|ชุดชั้นใน
lingerie|ชุดชั้นในเซ็กซี่
bra|บรา
panties|กางเกงในผู้หญิง
boxers|กางเกงบ็อกเซอร์
socks|ถุงเท้า
stockings|ถุงน่อง
shoes|รองเท้า
heels|รองเท้าส้นสูง
boots|รองเท้าบูต
glasses|แว่นตา
towel|ผ้าเช็ดตัว
apron|ผ้ากันเปื้อน
condom|ถุงยางอนามัย
lubricant|เจลหล่อลื่น
vibrator|เครื่องสั่น
dildo|ดิลโด
handcuffs|กุญแจมือ
blindfold|ผ้าปิดตา
collar|ปลอกคอ
rope|เชือก
toy|ของเล่น
toys|ของเล่น
pill|ยาเม็ด
pills|ยาเม็ด
medicine|ยา
potion|ยาน้ำ
perfume|น้ำหอม
lotion|โลชั่น
soap|สบู่
shampoo|แชมพู
food|อาหาร
drink|เครื่องดื่ม
drinks|เครื่องดื่ม
water|น้ำ
coffee|กาแฟ
tea|ชา
beer|เบียร์
wine|ไวน์
snack|ขนม
breakfast|อาหารเช้า
lunch|อาหารกลางวัน
dinner|อาหารเย็น
key|กุญแจ
keys|กุญแจ
phone|โทรศัพท์
camera|กล้อง
computer|คอมพิวเตอร์
laptop|โน้ตบุ๊ก
book|หนังสือ
diary|ไดอารี
letter|จดหมาย
photo|รูปถ่าย
photos|รูปถ่าย
video|วิดีโอ
videos|วิดีโอ
# places
house|บ้าน
apartment|อพาร์ตเมนต์
room|ห้อง
my room|ห้องตัวเอง
bedroom|ห้องนอน
living room|ห้องนั่งเล่น
kitchen|ห้องครัว
bathroom|ห้องน้ำ
shower|ฝักบัว
bath|อ่างอาบน้ำ
hallway|โถงทางเดิน
basement|ห้องใต้ดิน
attic|ห้องใต้หลังคา
garage|โรงรถ
garden|สวน
balcony|ระเบียง
rooftop|ดาดฟ้า
office|ออฟฟิศ
school|โรงเรียน
classroom|ห้องเรียน
library|ห้องสมุด
gym|ฟิตเนส
pool|สระว่ายน้ำ
beach|ชายหาด
park|สวนสาธารณะ
street|ถนน
downtown|ใจกลางเมือง
city|เมือง
village|หมู่บ้าน
mall|ห้างสรรพสินค้า
cafe|คาเฟ่
restaurant|ร้านอาหาร
bar|บาร์
club|คลับ
hotel|โรงแรม
hospital|โรงพยาบาล
clinic|คลินิก
station|สถานี
train|รถไฟ
bus|รถบัส
car|รถยนต์
forest|ป่า
mountain|ภูเขา
lake|ทะเลสาบ
river|แม่น้ำ
dungeon|ดันเจียน
castle|ปราสาท
church|โบสถ์
shrine|ศาลเจ้า
onsen|ออนเซ็น
hot spring|บ่อน้ำพุร้อน
# time
today|วันนี้
tonight|คืนนี้
tomorrow|พรุ่งนี้
yesterday|เมื่อวาน
noon|เที่ยง
midnight|เที่ยงคืน
dawn|รุ่งเช้า
dusk|พลบค่ำ
next day|วันถัดไป
next week|สัปดาห์หน้า
week|สัปดาห์
month|เดือน
year|ปี
weekend|สุดสัปดาห์
holiday|วันหยุด
monday|วันจันทร์
tuesday|วันอังคาร
wednesday|วันพุธ
thursday|วันพฤหัสบดี
friday|วันศุกร์
saturday|วันเสาร์
sunday|วันอาทิตย์
spring|ฤดูใบไม้ผลิ
summer|ฤดูร้อน
autumn|ฤดูใบไม้ร่วง
winter|ฤดูหนาว
# actions
talk|พูดคุย
chat|แชต
call|โทร
text|ส่งข้อความ
ask|ถาม
answer|ตอบ
explain|อธิบาย
apologize|ขอโทษ
compliment|ชม
tease|หยอก
flirt|จีบ
kiss|จูบ
hug|กอด
touch|สัมผัส
look|มอง
peek|แอบมอง
spy|แอบดู
follow|ตามไป
ignore|เมินเฉย
help|ช่วยเหลือ
fight|ต่อสู้
run|วิ่ง
hide|ซ่อนตัว
search|ค้นหา
inspect|ตรวจดู
examine|ตรวจสอบ
take|หยิบ
give|ให้
read|อ่าน
write|เขียน
watch|ดู
listen|ฟัง
eat|กิน
cook|ทำอาหาร
clean|ทำความสะอาด
study|เรียน
train body|ออกกำลังกาย
exercise|ออกกำลังกาย
rest|พักผ่อน
nap|งีบหลับ
bathe|อาบน้ำ
change clothes|เปลี่ยนเสื้อผ้า
undress|ถอดเสื้อผ้า
stream|ไลฟ์สด
record|บันทึกภาพ
upload|อัปโหลด
download|ดาวน์โหลด
# people
friend|เพื่อน
best friend|เพื่อนสนิท
girlfriend|แฟนสาว
boyfriend|แฟนหนุ่ม
wife|ภรรยา
husband|สามี
roommate|รูมเมต
neighbor|เพื่อนบ้าน
landlord|เจ้าของบ้านเช่า
boss|หัวหน้า
coworker|เพื่อนร่วมงาน
teacher|อาจารย์
doctor|หมอ
nurse|พยาบาล
stranger|คนแปลกหน้า
customer|ลูกค้า
fan|แฟนคลับ
everyone|ทุกคน
unknown|ไม่ทราบ
"""


def _parse(block: str) -> list[list[str]]:
    return [line.split("|") for line in block.splitlines() if line and not line.startswith("#")]


LINES: dict[str, str] = {p[0]: p[1] for p in _parse(_LINES)}
LINES.update({p[0]: p[1] for p in _parse(_CRUDE)})
# level -> {line: thai} for the milder settings
CRUDE: dict[str, dict[str, str]] = {
    "normal": {p[0]: p[2] for p in _parse(_CRUDE)},
    "polite": {p[0]: p[3] for p in _parse(_CRUDE)},
}
LABELS: dict[str, str] = {p[0]: p[1] for p in _parse(_LABELS)}
