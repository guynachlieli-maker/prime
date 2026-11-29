"""Timeline v2 - full edit with transitions (xfade), photo scenes, gfx, subs, sfx."""
import json

FPS = 30
q = lambda x: round(round(x * FPS) / FPS, 4)
segs = []


def clip(id, src, i, o, speed=1.0, zoom=1.0, tr=None, voice=True, vertical=False, noauto=False, shake=0, crash=None, ja=0.0, vol=0.0, fit=False):
    segs.append(dict(id=id, kind="clip", src="2026112" + src if len(src) < 12 else src, i=i, o=o, speed=speed, zoom=zoom, tr=tr, voice=voice,
                     vertical=vertical, noauto=noauto, shake=shake, crash=crash, ja=ja, vol=vol, dur=q((o - i) / speed)))


def photo(id, imgs, dur, layout="polaroid", caption="", tr=None, rot=0, emoji=None, caption2=None, extra=None):
    segs.append(dict(id=id, kind="photo", imgs=imgs if isinstance(imgs, list) else [imgs], layout=layout, caption=caption, caption2=caption2,
                     rot=rot, emoji=emoji or [], tr=tr, voice=False, dur=q(dur), extra=extra or {}))


def card(id, dur, tr=None):
    segs.append(dict(id=id, kind="card", dur=q(dur), tr=tr, voice=False))


V = "0261129_"  # helper prefix, clip names are 20261129_HHMMSS
def N(hms): return "20261129_" + hms


# ================= HOOK =================
clip("hk1", N("074039"), 13.0, 13.6, crash=(0.0, 0.3), zoom=1.0)
clip("hk2", N("081356"), 2.6, 3.2, vertical=True, voice=False, crash=(0.0, 0.25))
clip("hk3", N("093904"), 11.2, 11.8, crash=(0.0, 0.3))
clip("hk4", N("090841"), 0.0, 1.8, crash=(0.0, 0.3))
# ================= CH1 leaving home =================
clip("a1", N("071515"), 2.35, 3.85, tr=("fadewhite", 0.2))
clip("a2", N("071515"), 4.40, 5.85, zoom=1.13)
clip("a3", N("071515"), 5.90, 7.30)
# drive speed ramp
clip("dr1", N("073220"), 0.0, 2.0, speed=1.0, voice=False, tr=("slideleft", 0.3))
clip("dr2", N("073220"), 2.0, 4.0, speed=2.0, voice=False)
clip("dr3", N("073220"), 4.0, 8.0, speed=4.0, voice=False)
photo("p_red", "075711", 3.4, "polaroid", "אדום. עוד אדום. ועוד אחד 🚦", tr=("pixelize", 0.3), rot=-2.5, emoji=["🚗", "⏱️", "😩"])
photo("p_dog1", "080224", 2.2, "polaroid", "הנוסע ברכב לידנו 🐶", tr=("wipeleft", 0.25), rot=2, emoji=["🐶", "🐾"])
photo("p_dog2", "080226", 3.0, "full", "ואז הוא הסתכל עליי. שיפוט.", tr=("zoomin", 0.3), rot=-1.5, emoji=["👀"])
# ================= CH2 pickup =================
clip("c1", N("074039"), 0.2, 3.8, tr=("radial", 0.35))
clip("c2", N("074039"), 5.3, 12.5, zoom=1.1, crash=None)
clip("u", N("074106"), 0.9, 6.9, tr=("slideup", 0.25))
# ================= CH3 Savidor =================
clip("s1", N("080500"), 0.0, 3.8)
clip("s2", N("080500"), 4.85, 8.6, zoom=1.1)
photo("p_sold", "080549", 3.4, "polaroid", "חצי רציף במדים. כולנו באותו סרט.", tr=("zoomin", 0.3), rot=2, emoji=["🎒", "🪖"])
photo("p_entry", "080554", 3.0, "polaroid", "כניסה. אין דרך חזרה 🚪", tr=("slideleft", 0.25), rot=-2, emoji=["🚪"])
photo("p_wait", ["081333", "081343"], 3.6, "split2", "מחכים לרכבת… ופתאום היא באה 🚆", tr=("wipeleft", 0.25), rot=1.5, emoji=["⏳", "🚆"])
# ================= CH4 train =================
clip("t", N("081356"), 0.0, 5.9, speed=1.5, vertical=True, voice=False, tr=("smoothleft", 0.3))
photo("p_shh", "082212", 3.2, "polaroid", "ששש… אני צרוד, אל תפריעו 🤫", tr=("pixelize", 0.3), rot=2, emoji=["🤫", "😶"])
photo("p_doc", ["083021", "0830211"], 4.6, "doc", "הדוקטור מ'בחזרה לעתיד' יושב מולי ברכבת", tr=("circleclose", 0.3), rot=-2, emoji=["⚡", "🧪"])
photo("p_seat", "085516", 3.0, "polaroid", "מושב פנוי? בחלומות 💺", tr=("slideright", 0.25), rot=1.5, emoji=["💺", "😴"])
clip("w", N("085453"), 0.0, 4.56, tr=("dissolve", 0.35))
# ================= CH5 Jerusalem =================
clip("e", N("090841"), 0.0, 4.6)
photo("p_mural", "091659", 3.4, "full", "ירושלים. בשלוש שפות. ואני בלי כוח.", tr=("circleopen", 0.35), rot=0, emoji=["🕍", "✨"])
clip("j1", N("092047"), 0.0, 4.0, voice=False, tr=("slideleft", 0.3), vol=0)
photo("p_crane", "092414", 3.2, "polaroid", "ירושלים בונה. ואנחנו רק מחפשים מגורים.", tr=("hlslice", 0.3), rot=-2, emoji=["🏗️"])
clip("j2a", N("092106"), 1.5, 5.5, speed=1.6, vertical=True, tr=("fadeblack", 0.25))
clip("j2b", N("092106"), 10.0, 11.4, speed=0.4, vertical=True, voice=False)
# ================= CH6 friends =================
clip("j3", N("092152"), 0.0, 8.5, tr=("zoomin", 0.3))
clip("j4", N("092343"), 0.0, 6.2, noauto=True, tr=("wipeleft", 0.25))
clip("j5", N("092851"), 0.0, 6.0, tr=("slideup", 0.25))
clip("j6", N("092909"), 0.0, 6.0, tr=("radial", 0.3))
photo("p_play", "092838", 3.2, "polaroid", "בית החייל. החצר של העתיד שלנו.", tr=("circleopen", 0.3), rot=1.5, emoji=["🏡"])
clip("j8", N("093904"), 0.0, 11.9, tr=("hlslice", 0.3))
photo("p_collage", ["093032", "093033", "093038", "093040", "093055"], 6.4, "collage", "הצוות הכי טוב בעולם", tr=("pixelize", 0.3), rot=0, emoji=["💚", "🎉"])
clip("j7", N("093502"), 0.3, 3.6, tr=("fadewhite", 0.25))
card("end", 3.8, tr=("circleclose", 0.35))

# ---- compute start times (with overlaps)
t = 0.0
for k, s in enumerate(segs):
    ov = q(s["tr"][1]) if s.get("tr") else 0.0
    s["ov"] = ov
    s["t0"] = q(t - ov) if k else 0.0
    s["t1"] = q(s["t0"] + s["dur"])
    t = s["t1"]
TOTAL = segs[-1]["t1"]
SEG = {s["id"]: s for s in segs}


def T(seg, src_t):
    s = SEG[seg]
    return round(s["t0"] + (src_t - s["i"]) / s["speed"], 4)


gfx, subs, sfx, music = [], [], [], []


def add(type, t0, t1, **kw): gfx.append(dict(type=type, t0=round(t0, 3), t1=round(t1, 3), **kw))
def sub(seg, a, b, text, hi=()): subs.append(dict(t0=T(seg, a), t1=T(seg, b), text=text, hi=list(hi)))
def S0(x): return SEG[x]["t0"]
def S1(x): return SEG[x]["t1"]


# crash zoom for c2 laugh handled in builder: relative time in seg
SEG["c2"]["crash"] = (9.4 - 5.3, 0.3)
SEG["j8"]["crash"] = (4.5, 1.5, 0.6, 6.0)  # zoom attempt then snap back (failed zoom gag)

# photo scenes -> base (rendered separately), flagged
for s in segs:
    if s["kind"] == "photo":
        add("photo", s["t0"], s["t1"], id=s["id"], imgs=s["imgs"], layout=s["layout"], caption=s["caption"], caption2=s["caption2"], rot=s["rot"], emoji=s["emoji"], base=True, extra=s["extra"])

# ---------------- HOOK ----------------
add("pop", 0.0, S1("hk4") + .9, text="איך הגעתי לפה?", emoji="🤔", x=50, y=17, size=118, rot=-3)
add("bars", 0.0, S1("hk4"), amount=1)
add("title", S0("a1") - .1, S0("a2") + .35, l1="מרמת גן", l2="לקורס בירושלים")
add("burst", S0("a1") - .1, S0("a1") + .9, x=50, y=30)
add("leak", S1("hk4") - .35, S1("hk4") + .6)
add("lower", S0("a1") + .9, S0("a2") + 2.4, name="גיא נחליאלי", role="הווֹלוֹג של הדרך לקורס")
add("clock", S0("a1"), S1("a3"), text="07:15", note="אין כוח")
add("wipe", S0("a2") + 0.2 - 0.6, S0("a2") + 0.2 + 0.6, n="1", text="עוזב את הבית", emoji="🏠", color="y")

# ---------------- DRIVE ----------------
add("map", S0("dr1"), S1("dr3"), a="רמת גן", b="ירושלים", p0=0.0, p1=0.3)
add("pop", S0("dr1") + .5, S0("dr1") + 2.4, text="קדימה לדרך", emoji="🚗", x=50, y=22, size=96, rot=2)
add("speedlines", S0("dr3"), S1("dr3"))
add("leak", S1("dr3") - .3, S1("dr3") + .4)

# ---------------- CH2 ----------------
add("wipe", S0("c1") - 0.2, S0("c1") + 1.0, n="2", text="אוספים נוסעים", emoji="🧳", color="p")
add("stat", S0("c2") + 0.3, S0("c2") + 3.8, rows=[["מזוודות באוטו", 2, "🧳"], ["מקום פנוי", 0, "%"]])
add("pop", T("c2", 9.4), T("c2", 11.5), text="חוסר מקום באוטו", emoji="😂", x=50, y=22, size=100, rot=-3)
add("flash", T("c2", 9.4), T("c2", 9.4) + .2)

# ---------------- CH3 ----------------
add("wipe", S0("s1") - 0.1, S0("s1") + 1.1, n="3", text="סבידור מרכז", emoji="🚉", color="y")
add("pop", S0("s1") + 1.3, S0("s1") + 3.0, text="סבידור!", emoji="🚉", x=50, y=20, size=130, rot=2)
add("pop", T("s2", 5.0), T("s2", 7.5), text="דרמה", emoji="🎭", x=50, y=20, size=110, rot=-3)
add("clock", S0("w"), S1("w"), text="08:54", note="אין קליטה")
add("pop", S0("w") + 2.3, S1("w") - .1, text="הנוף: ים של כלום", emoji="🌾", x=50, y=20, size=90, rot=-2)

# ---------------- CH4 ----------------
add("wipe", S0("t") - 0.1, S0("t") + 1.1, n="4", text="על הרכבת", emoji="🚆", color="p")
add("pop", S0("t") + 1.2, S1("t") - .1, text="רכבת 1301", emoji="🚆", x=50, y=12, size=90, rot=0)

# ---------------- CH5 ----------------
add("wipe", S0("e") - 0.1, S0("e") + 1.1, n="5", text="ירושלים", emoji="🕍", color="y")
add("confetti", S0("e") + 0.3, S0("e") + 3.0)
add("clock", S0("e"), S1("e"), text="09:08", note="שרדתי")
add("map", S0("e") + 1.0, S0("e") + 4.5, a="רמת גן", b="ירושלים", p0=0.3, p1=1.0, corner=True)
add("pop", S0("j1") + .3, S1("j1") - .5, text="עוד קצת… ירושלים!", emoji="🚶", x=50, y=16, size=84, rot=-2)
add("pop", T("j2a", 1.8), T("j2a", 5.3), text="היא בורחת לי!", emoji="🏃", x=50, y=12, size=96, rot=2)
add("pop", S0("j2b") + .2, S1("j2b"), text="SLOW MO", emoji="🎬", x=50, y=12, size=88, rot=0)

# ---------------- CH6 friends ----------------
add("wipe", S0("j3") - 0.1, S0("j3") + 1.1, n="6", text="המפגש עם החברים", emoji="🤝", color="p")
add("pop", T("j3", 5.0), T("j3", 8.0), text="'יום בחיים'", emoji="😎", x=50, y=14, size=96, rot=-2)
add("pop", S0("j4") + 0.8, S0("j4") + 3.8, text="הפתעה!", emoji="🎉", x=50, y=14, size=110, rot=3)
add("confetti", S0("j4") + 0.8, S0("j4") + 3.5)
add("pop", S0("j5") + 0.2, S0("j5") + 2.2, text="בית החייל", emoji="🏡", x=50, y=14, size=96, rot=-2)
add("pop", S0("j6") + 0.3, S0("j6") + 2.6, text="אורחת מיוחדת", emoji="⭐", x=50, y=14, size=96, rot=2)
add("zoomfail", T("j8", 4.5), T("j8", 7.4))
add("pop", T("j8", 6.1), T("j8", 8.4), text="אי אפשר 🙅", emoji="", x=50, y=14, size=110, rot=-3)
add("pop", T("j8", 10.2), S1("j8") - .05, text="בוולוג שלי 🎥", emoji="", x=50, y=14, size=96, rot=2)
add("pop", S0("j7") + .1, S1("j7") - .1, text="הפסקה טכנית", emoji="🚽", x=50, y=14, size=100, rot=-2)
add("end", S0("end"), S1("end"), l1="הקורס מתחיל…", l2="בפרק הבא", l3="לייק ✋ ועקוב אחריי")

# ---------------- SUBTITLES ----------------
sub("hk4", 0.0, 1.6, "הגענו לירושלים!", [2])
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
sub("s2", 4.85, 5.9, "איפה שכל החלומות", [2])
sub("s2", 5.9, 7.5, "הולכים למות.", [1])
sub("s2", 7.85, 8.5, "טוב, ביי.", [])
sub("w", 0.0, 2.3, "אין. אין. אין. אין.", [0, 1, 2, 3])
sub("e", 0.0, 1.8, "הגענו לירושלים!", [2])
sub("j2a", 1.5, 3.0, "היא בורחת לי!", [2])
sub("j2a", 3.1, 4.8, "רגע, חכי! חכי!", [1])
sub("j3", 0.0, 2.0, "לא תאמינו את מי פגשנו!", [3, 4])
sub("j3", 3.4, 5.0, "היי!", [0])
sub("j3", 5.5, 7.0, "אתה עושה ולוגים?", [2])
sub("j3", 7.0, 8.4, "כן! 'יום בחיים'", [1])
sub("j4", 0.0, 3.2, "לא תאמינו מי הצטרפה אלינו", [3, 4])
sub("j4", 5.0, 6.1, "שלום!", [0])
sub("j5", 0.0, 4.0, "הגענו לבית החייל", [2, 3])
sub("j5", 4.0, 6.0, "ותכף נלך למגורים", [])
sub("j6", 0.0, 2.2, "עכשיו נקבל אורחת מיוחדת", [3, 4])
sub("j6", 3.2, 4.8, "היי גיא!", [])
sub("j6", 5.1, 5.9, "היי!", [0])
sub("j8", 0.0, 3.2, "ועכשיו הגעתי לחבריי הספורטאים", [2, 3])
sub("j8", 4.5, 6.0, "אפשר לעשות זום על…", [3])
sub("j8", 6.0, 7.0, "לא, אי אפשר.", [0, 1])
sub("j8", 10.3, 11.8, "אתם בוולוג שלי", [2])
sub("j7", 0.5, 3.4, "נכנסתי שוב לשירותים להשתין", [3])

# ---------------- SFX ----------------
sfx.append((0.0, "boom", 0.9))
for k, s in enumerate(segs):
    if k == 0:
        continue
    if s["kind"] == "photo":
        sfx.append((s["t0"], "click", 0.8)); sfx.append((s["t0"] + .02, "whoosh_s", 0.5))
    elif s.get("tr"):
        sfx.append((s["t0"] + s["ov"] / 2, "whoosh", 0.7))
    elif s["id"] in ("hk2", "hk3", "hk4"):
        sfx.append((s["t0"], "hit", 0.8))
sfx.append((S0("a1") + .0, "boom", 0.9))
for g in gfx:
    if g["type"] == "pop":
        sfx.append((g["t0"], "pop", 0.7))
    if g["type"] == "wipe":
        sfx.append(((g["t0"] + g["t1"]) / 2 - .35, "whoosh", .8)); sfx.append(((g["t0"] + g["t1"]) / 2, "ding", .6))
    if g["type"] == "confetti":
        sfx.append((g["t0"], "pop", 0.9)); sfx.append((g["t0"] + .05, "tada", 0.5))
    if g["type"] == "flash":
        sfx.append((g["t0"], "scratch", .6))
sfx.append((T("j8", 6.0), "scratch", 0.8))
sfx.append((T("j8", 4.5), "riser", 0.6))
sfx.append((S0("p_doc") + 0.1, "zap", 0.7)); sfx.append((S0("p_doc") + 1.6, "zap", 0.7)); sfx.append((S0("p_doc") + 3.2, "zap", 0.8))
sfx.append((S0("end"), "boom", 0.9))

# music energy: (t_start, level)
music = [(0, 6), (S0("a1"), 3), (S0("dr1"), 3), (S0("p_red"), 3), (S0("c1"), 4), (S0("u"), 5), (S0("s1"), 3), (S0("p_wait"), 4), (S0("t"), 3),
         (S0("p_shh"), 4), (S0("w"), 5), (S0("e"), 6), (S0("j1"), 3), (S0("j3"), 3), (S0("j5"), 4), (S0("j8"), 3), (S0("p_collage"), 6), (S0("j7"), 3), (S0("end"), 7)]

json.dump(dict(total=TOTAL, segs=segs, gfx=gfx, subs=subs, sfx=sfx, music=music), open("/workspace/prime/vlog/work/timeline2.json", "w"), ensure_ascii=False, indent=1)
print("TOTAL", TOTAL)
for s in segs:
    print(f"{s['t0']:7.2f}-{s['t1']:7.2f} ov={s['ov']:.2f} {s['id']}")
