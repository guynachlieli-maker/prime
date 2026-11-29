"""Timeline for the draft edit: segments (video/photo/card), gfx items, sfx cues."""
import json

S = "/workspace/prime/vlog/source/"
P = "/workspace/prime/vlog/assets/photos_small/"

# kind: clip | photo | card ; for clip: src, i (in), o (out), speed, zoom, voice
segs = [
    dict(id="hook", kind="clip", src="20261129_090841", i=0.0, o=1.9, zoom=1.08),
    dict(id="a1", kind="clip", src="20261129_071515", i=2.35, o=3.85, zoom=1.0),
    dict(id="a2", kind="clip", src="20261129_071515", i=4.40, o=5.85, zoom=1.13),
    dict(id="a3", kind="clip", src="20261129_071515", i=5.90, o=7.30, zoom=1.0),
    dict(id="drive", kind="clip", src="20261129_073220", i=0.0, o=8.0, speed=2.0, voice=False),
    dict(id="p_red", kind="photo", img="075711", dur=2.0, rot=-2.5, caption="אדום. עוד אדום. ועוד אחד 🚦", pos="bottom"),
    dict(id="p_dog1", kind="photo", img="080224", dur=1.0, rot=2, caption="הנוסע ברכב לידנו 🐶", pos="bottom"),
    dict(id="p_dog2", kind="photo", img="080226", dur=1.5, rot=-1.5, caption="ואז הוא הסתכל עליי. שיפוט.", pos="bottom"),
    dict(id="c1", kind="clip", src="20261129_074039", i=0.2, o=3.8, zoom=1.0),
    dict(id="c2", kind="clip", src="20261129_074039", i=5.3, o=12.5, zoom=1.1),
    dict(id="u", kind="clip", src="20261129_074106", i=0.9, o=6.9, zoom=1.0),
    dict(id="s1", kind="clip", src="20261129_080500", i=0.0, o=3.8, zoom=1.0),
    dict(id="s2", kind="clip", src="20261129_080500", i=4.85, o=8.6, zoom=1.1),
    dict(id="p_sold", kind="photo", img="080549", dur=2.0, rot=2, caption="חצי רציף במדים. כולנו באותו סרט.", pos="bottom"),
    dict(id="p_entry", kind="photo", img="080554", dur=2.0, rot=-2, caption="כניסה. אין דרך חזרה 🚪", pos="bottom"),
    dict(id="p_track", kind="photo", img="081333", dur=1.5, rot=1.5, caption="מחכים לרכבת…", pos="bottom"),
    dict(id="p_train", kind="photo", img="081343", dur=1.5, rot=-1.5, caption="היא באה! 🚆", pos="bottom"),
    dict(id="t", kind="clip", src="20261129_081356", i=0.0, o=5.9, speed=1.5, voice=False, vertical=True),
    dict(id="p_shh", kind="photo", img="082212", dur=2.0, rot=2, caption="ששש… אני צרוד, אל תפריעו 🤫", pos="bottom"),
    dict(id="p_man", kind="photo", img="083021", dur=2.5, rot=-2, caption="עדכון מהקרון: הוא באמצע משהו חשוב 📱", pos="bottom"),
    dict(id="p_seat", kind="photo", img="085516", dur=1.5, rot=1.5, caption="מושב פנוי? בחלומות 💺", pos="bottom"),
    dict(id="w", kind="clip", src="20261129_085453", i=0.0, o=4.56, zoom=1.0),
    dict(id="e", kind="clip", src="20261129_090841", i=0.0, o=4.6, zoom=1.0),
    dict(id="end", kind="card", dur=3.0),
]

t = 0.0
for s in segs:
    s.setdefault("speed", 1.0)
    s.setdefault("voice", True)
    raw = s["dur"] if "dur" in s else (s["o"] - s["i"]) / s["speed"]
    s["dur"] = round(round(raw * 30) / 30, 4)
    s["t0"] = round(t, 4)
    t += s["dur"]
    s["t1"] = round(t, 4)
TOTAL = round(t, 4)
SEG = {s["id"]: s for s in segs}


def T(seg, src_t):
    s = SEG[seg]
    return round(s["t0"] + (src_t - s["i"]) / s["speed"], 4)


gfx = []


def add(type, t0, t1, **kw):
    gfx.append(dict(type=type, t0=round(t0, 3), t1=round(t1, 3), **kw))


# ---- photos (full-screen scenes)
for s in segs:
    if s["kind"] == "photo":
        add("photo", s["t0"], s["t1"], img=s["img"], rot=s["rot"], caption=s["caption"], idx=segs.index(s))

# ---- hook
add("pop", 0.15, 1.9, text="איך הגעתי לפה?", emoji="🤔", x=50, y=20, size=120, rot=-3)
# ---- title over first jump-cut
add("title", SEG["a1"]["t0"] + 0.0, SEG["a2"]["t0"] + 0.25, l1="מרמת גן", l2="לקורס בירושלים")
add("lower", SEG["a1"]["t0"] + 0.9, SEG["a1"]["t0"] + 4.2, name="גיא נחליאלי", role="הווֹלוֹג של הדרך לקורס")
add("chapter", SEG["a2"]["t0"] + 0.1, SEG["a2"]["t0"] + 2.6, n="1", text="עוזב את הבית")
add("clock", SEG["a1"]["t0"], SEG["a3"]["t1"], text="07:15", note="אין כוח")

# ---- drive montage: route map + counter
add("map", SEG["drive"]["t0"], SEG["drive"]["t1"], a="רמת גן", b="ירושלים", p0=0.0, p1=0.25)
add("pop", SEG["drive"]["t0"] + 0.4, SEG["drive"]["t0"] + 2.2, text="קדימה לדרך", emoji="🚗", x=50, y=24, size=96, rot=2)

# ---- chapter 2 pickup
add("chapter", SEG["c1"]["t0"] + 0.1, SEG["c1"]["t0"] + 2.6, n="2", text="אוספים נוסעים")
add("stat", SEG["c2"]["t0"] + 0.3, SEG["c2"]["t0"] + 3.8, rows=[["מזוודות באוטו", 2, "🧳"], ["מקום פנוי", 0, "%"]])
add("pop", T("c2", 9.4), T("c2", 11.5), text="חוסר מקום באוטו", emoji="😂", x=50, y=22, size=100, rot=-3)
add("chapter", SEG["u"]["t0"] + 0.1, SEG["u"]["t0"] + 2.4, n="3", text="בדרך לסבידור")

# ---- station
add("pop", SEG["s1"]["t0"] + 0.1, SEG["s1"]["t0"] + 1.7, text="סבידור!", emoji="🚉", x=50, y=20, size=130, rot=2)
add("pop", T("s2", 5.0), T("s2", 7.4), text="דרמה", emoji="🎭", x=50, y=20, size=110, rot=-3)
add("chapter", SEG["p_sold"]["t0"] + 0.1, SEG["p_sold"]["t0"] + 1.9, n="4", text="על הרכבת")
add("pop", SEG["t"]["t0"] + 0.3, SEG["t"]["t1"] - 0.2, text="רכבת 1301", emoji="🚆", x=50, y=12, size=90, rot=0)

# ---- window / arrival
add("clock", SEG["w"]["t0"], SEG["w"]["t1"], text="08:54", note="אין קליטה")
add("pop", SEG["w"]["t0"] + 2.3, SEG["w"]["t1"], text="הנוף: ים של כלום", emoji="🌾", x=50, y=20, size=90, rot=-2)
add("clock", SEG["e"]["t0"], SEG["e"]["t1"], text="09:08", note="שרדתי")
add("chapter", SEG["e"]["t0"] + 0.1, SEG["e"]["t0"] + 2.2, n="5", text="ירושלים")
add("map", SEG["e"]["t0"] + 0.3, SEG["e"]["t0"] + 4.0, a="רמת גן", b="ירושלים", p0=0.25, p1=1.0, corner=True)
add("end", SEG["end"]["t0"], SEG["end"]["t1"], l1="הקורס מתחיל…", l2="בפרק הבא", l3="לייק ✋ ועקוב אחריי")


# ---- subtitles: (seg, src_start, src_end, text, emphasize word indexes)
subs = []


def sub(seg, a, b, text, hi=()):
    subs.append(dict(t0=T(seg, a), t1=T(seg, b), text=text, hi=list(hi)))


sub("hook", 0.0, 1.7, "הגענו לירושלים!", [2])
sub("a1", 2.4, 3.8, "בואו להגיע איתי", [0])
sub("a2", 4.45, 5.8, "לקורס", [0])
sub("a3", 5.95, 7.25, "בירושלים!", [0])
sub("c1", 0.4, 3.45, "הגענו, והיא התחילה סיפור מרגש של נטישה", [5])
sub("c2", 5.4, 7.0, "אחרי שנים רבות", [])
sub("c2", 7.0, 9.6, "וחוסר מקום באוטו", [1, 2])
sub("c2", 11.5, 12.4, "הגענו.", [0])
sub("u", 1.0, 2.6, "טוב חברים, אני מעדכן אתכם", [3])
sub("u", 2.6, 4.2, "כמו שהתחלנו את המסע", [])
sub("u", 4.2, 6.5, "לסבידור, תל אביב מרכז", [0])
sub("s1", 0.1, 1.9, "הגענו לסבידור מרכז!", [2, 3])
sub("s2", 5.0 - 0.14, 5.9, "איפה שכל החלומות", [2])
sub("s2", 5.9, 7.5, "הולכים למות.", [1])
sub("s2", 7.85, 8.5, "טוב, ביי.", [])
sub("w", 0.0, 2.3, "אין. אין. אין. אין.", [0, 1, 2, 3])
sub("e", 0.0, 1.8, "הגענו לירושלים!", [2])

# ---- sfx cues: (time, kind, gain)
sfx = [(0.0, "boom", 0.9)]
for s in segs:
    if s["id"] in ("hook",):
        continue
    if s["kind"] == "photo":
        sfx.append((s["t0"], "click", 0.8))
        sfx.append((s["t0"] + 0.02, "whoosh_s", 0.5))
    elif s["id"] in ("a1", "drive", "c1", "u", "s1", "t", "w", "e"):
        sfx.append((s["t0"] - 0.12, "whoosh", 0.7))
sfx.append((SEG["a1"]["t0"], "boom", 0.8))
for g in gfx:
    if g["type"] == "pop":
        sfx.append((g["t0"], "pop", 0.8))
    if g["type"] == "chapter":
        sfx.append((g["t0"], "ding", 0.6))
sfx.append((T("c2", 9.4), "scratch", 0.6))
sfx.append((SEG["end"]["t0"], "boom", 0.8))

json.dump(dict(total=TOTAL, segs=segs, gfx=gfx, subs=subs, sfx=sfx), open("/workspace/prime/vlog/work/timeline.json", "w"), ensure_ascii=False, indent=1)
print("TOTAL", TOTAL)
for s in segs:
    print(f"{s['t0']:6.2f}-{s['t1']:6.2f} {s['id']}")
