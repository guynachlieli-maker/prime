#!/usr/bin/env python3
"""Analyze a WhatsApp group chat export and write a rich stats JSON.

Usage:
    python analyze_chat.py CHAT.txt|CHAT.zip -o stats.json [--title "Group name"]
        [--lang he|en] [--date-order dmy|mdy] [--conv-gap 60] [--anonymize]
        [--include-quotes] [--curses-file words.txt] [--min-messages 1]

Works with Android ("12/11/2026, 19:31 - Name: text") and iOS
("[12/11/2026, 19:31:05] Name: text") exports, Hebrew or English, 24h or AM/PM.
Only aggregate numbers are written to the output; message text is never stored
unless --include-quotes is passed.
"""
import argparse
import datetime as dt
import json
import math
import re
import statistics
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

# ----------------------------------------------------------------------------
# Parsing
# ----------------------------------------------------------------------------
INVIS = "‎‏‪‫‬‭‮⁦⁧⁨⁩"
LINE_RE = re.compile(
    r"^[" + INVIS + r"]*\[?(\d{1,4}[./-]\d{1,2}[./-]\d{1,4}),?\s+"
    r"(\d{1,2}[:.]\d{2}(?::\d{2})?)\s*([AaPp]\.?\s?[Mm]\.?)?\]?\s*(?:[-–]\s*)?(.*)$",
    re.S,
)
SENDER_RE = re.compile(r"^([^:\n]{1,60}?): (.*)$", re.S)

MEDIA_HINT = re.compile(
    r"omitted|הושמט|לא נכללה|media not included|<attached:|\(file attached\)|\.(jpg|jpeg|png|webp|mp4|opus|m4a|pdf|docx?|xlsx?|vcf)\b",
    re.I,
)
MEDIA_KINDS = [  # order matters: first match wins
    ("sticker", r"sticker|סטיקר|מדבקה|\.webp"),
    ("gif", r"\bgif\b|גיף"),
    ("video", r"video|וידאו|סרטון|\.mp4"),
    ("audio", r"audio|voice|ptt|אודיו|הקלטה|קולית|\.opus|\.m4a"),
    ("image", r"image|photo|תמונה|\.jpe?g|\.png"),
    ("document", r"document|מסמך|\.pdf|\.docx?|\.xlsx?"),
    ("contact", r"contact|איש קשר|\.vcf"),
]
DELETED_RE = re.compile(
    r"this message was deleted|you deleted this message|ה?הודעה (?:זו|הזו) נמחקה|מחקת (?:את )?ה?הודעה (?:זו|הזו)", re.I
)
EDITED_RE = re.compile(r"<this message was edited>|<ההודעה נערכה>|‎?<הודעה זו נערכה>", re.I)
URL_RE = re.compile(r"https?://\S+|www\.\S+", re.I)
POLL_RE = re.compile(r"^(POLL:|סקר:)", re.I)
LOCATION_RE = re.compile(r"location:|מיקום:|maps\.google|goo\.gl/maps", re.I)
CALL_RE = re.compile(r"missed (?:voice|video) call|שיחה (?:קולית|מצולמת|וידאו|קול) שלא נענתה|שיחת (?:קול|וידאו) שלא נענתה|שיחה שלא נענתה", re.I)
JOIN_RE = re.compile(r"\b(joined|added)\b|הצטרף|הצטרפה|הוסיף|הוסיפה|נוסף|נוספה", re.I)
LEFT_RE = re.compile(r"\b(left|removed)\b|עזב|עזבה|הסיר|הסירה|הוסר|הוסרה", re.I)
LAUGH_RE = re.compile(r"ח{2,}|ה{3,}|haha|hehe|ahah|lol|lmao|rofl|😂|🤣|😹", re.I)

EMOJI_RE = re.compile(
    "(?:[\U0001F1E6-\U0001F1FF]{2}|"
    "[\U0001F300-\U0001FAFF☀-➿⭐⬆↔-↪⌀-⏿❤‼⁉™ℹ]"
    "(?:️|[\U0001F3FB-\U0001F3FF])?"
    "(?:‍[\U0001F300-\U0001FAFF☀-➿♀♂⚕⚖✈❤]️?)*)"
)

HE_STOP = set(
    """אני אתה את הוא היא אנחנו אתם אתן הם הן של על עם אל מה מי איך למה מתי איפה כל לא כן גם אבל או אם כי
    זה זאת זו אלה אלו יש אין היה היתה היו יהיה להיות רק כמו עוד כבר אז פה שם הנה ממש מאוד יותר פחות
    לי לך לו לה לנו לכם להם בו בה בי בך בנו כך אותו אותה אותי אותך אותנו אחד אחת שלי שלך שלו שלה שלנו
    מה? אוקיי אוקי טוב סבבה יאללה אחי אחלה נו וואלה הכל משהו מישהו כמה ככה אפילו פשוט בטח עכשיו היום מחר אתמול
    איזה זה? לפני אחרי עד בין מן את? הזה הזאת האלה ואני ואתה והוא והיא שאני שאתה שהוא שהיא וזה וגם ולא
    כן? ממני ממך ממנו ממנה מהם אליי אליך אליו אליה מזה בזה לזה כזה כזאת כאלה אותם אותן""".split()
)
EN_STOP = set(
    """the a an and or but if so to of in on at for with from by as is are was were be been am i you he she it we they
    me my your his her its our their this that these those there here what who whom how why when where which not no yes
    do does did done have has had will would can could should just also than then too very really im ive its dont
    thats what's lets let's ok okay yeah yep oh um uh gonna got get go going one all out up about into over more some""".split()
)
DEFAULT_CURSES = [
    # Hebrew
    "זין", "כוס", "בן זונה", "בני זונות", "חרא", "מניאק", "זונה", "שרמוטה", "מזדיין", "מזדיינת", "לעזאזל",
    "דפוק", "דפוקה", "מטומטם", "מטומטמת", "אידיוט", "אפס", "קקי", "נודניק", "זבל", "תחת", "לך תזדיין",
    # English
    "fuck", "fucking", "shit", "bitch", "asshole", "damn", "dick", "bastard", "crap",
]
MORNING = range(5, 9)
NIGHT = list(range(23, 24)) + list(range(0, 6))


def read_text(path):
    p = Path(path)
    if p.suffix.lower() == ".zip":
        with zipfile.ZipFile(p) as z:
            names = [n for n in z.namelist() if n.lower().endswith(".txt") and "__MACOSX" not in n]
            if not names:
                sys.exit("No .txt file inside the zip")
            names.sort(key=lambda n: -z.getinfo(n).file_size)
            raw = z.read(names[0])
    else:
        raw = p.read_bytes()
    for enc in ("utf-8-sig", "utf-16", "cp1255", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeError:
            continue
    return raw.decode("utf-8", "replace")


def split_entries(text):
    entries, cur = [], None
    for line in text.splitlines():
        m = LINE_RE.match(line)
        if m:
            cur = {"date": m.group(1), "time": m.group(2), "ampm": m.group(3), "rest": m.group(4)}
            entries.append(cur)
        elif cur is not None:
            cur["rest"] += "\n" + line
    return entries


def detect_order(entries, default):
    a_over = b_over = ymd = 0
    for e in entries[:5000]:
        parts = re.split(r"[./-]", e["date"])
        if len(parts[0]) == 4:
            ymd += 1
            continue
        a, b = int(parts[0]), int(parts[1])
        a_over += a > 12
        b_over += b > 12
    if ymd:
        return "ymd"
    if a_over and not b_over:
        return "dmy"
    if b_over and not a_over:
        return "mdy"
    return default


def to_datetime(e, order):
    parts = [int(x) for x in re.split(r"[./-]", e["date"])]
    if order == "ymd":
        y, mo, d = parts
    elif order == "mdy":
        mo, d, y = parts
    else:
        d, mo, y = parts
    if y < 100:
        y += 2000
    tp = [int(x) for x in re.split(r"[:.]", e["time"])]
    h, mi = tp[0], tp[1]
    s = tp[2] if len(tp) > 2 else 0
    if e["ampm"]:
        pm = e["ampm"].lower().startswith("p")
        h = h % 12 + (12 if pm else 0)
    return dt.datetime(y, mo, d, h, mi, s)


def clean_name(s):
    return re.sub("^[" + INVIS + r"~\s]+|[" + INVIS + r"\s]+$", "", s)


def media_kind(text):
    low = text.lower()
    if len(text) > 200 or not MEDIA_HINT.search(low):
        return None
    for kind, pat in MEDIA_KINDS:
        if re.search(pat, low):
            return kind
    return "media"


def build_messages(entries, order):
    msgs, system, group_name = [], Counter(), None
    for e in entries:
        try:
            ts = to_datetime(e, order)
        except (ValueError, IndexError):
            continue
        rest = e["rest"].lstrip(INVIS + " ")
        m = SENDER_RE.match(rest)
        if not m:
            if JOIN_RE.search(rest):
                system["joins"] += 1
            elif LEFT_RE.search(rest):
                system["leaves"] += 1
            g = re.search(r"(?:created group|יצר/ה את הקבוצה|יצר את הקבוצה|יצרה את הקבוצה)\s*[\"“”']?([^\"“”']+)", rest)
            if g and not group_name:
                group_name = g.group(1).strip()
            system["events"] += 1
            continue
        sender, text = clean_name(m.group(1)), m.group(2).strip(INVIS + " \n")
        if DELETED_RE.search(text):
            kind = "deleted"
        elif len(text) < 80 and CALL_RE.search(text):
            kind = "call"  # missed-call notice: counted as a call, not as a message
        else:
            mk = media_kind(text)
            kind = ("media:" + mk) if mk else "text"
        msgs.append({"ts": ts, "sender": sender, "text": text, "kind": kind})
    msgs.sort(key=lambda x: x["ts"])
    return msgs, system, group_name


# ----------------------------------------------------------------------------
# Stats
# ----------------------------------------------------------------------------
def tokenize(text):
    text = URL_RE.sub(" ", text)
    text = EMOJI_RE.sub(" ", text)
    out = []
    for w in re.findall(r"[\w'׳\"״-]+", text.lower()):
        w = w.strip("'\"׳״-_")
        if len(w) < 2 or w.isdigit() or w in HE_STOP or w in EN_STOP:
            continue
        if re.fullmatch(r"(ח+|ה+|a?h+a?h*|ל+ו+ל+)", w):
            continue
        out.append(w)
    return out


def compile_curses(words):
    alts = "|".join(re.escape(w) for w in sorted(set(words), key=len, reverse=True))
    return re.compile(r"(?<!\w)[והלמבכש]{0,2}(?:" + alts + r")(?!\w)", re.I)


def longest_streak(dates):
    best = cur = 0
    prev = None
    for d in sorted(dates):
        cur = cur + 1 if prev and (d - prev).days == 1 else 1
        best = max(best, cur)
        prev = d
    return best


def med(xs):
    return round(statistics.median(xs), 1) if xs else None


def analyze(msgs, system, args, group_name):
    curse_re = compile_curses(
        DEFAULT_CURSES + (Path(args.curses_file).read_text(encoding="utf-8").split() if args.curses_file else [])
    )
    gap = dt.timedelta(minutes=args.conv_gap)
    names = Counter(m["sender"] for m in msgs)
    keep = {n for n, c in names.items() if c >= args.min_messages}
    msgs = [m for m in msgs if m["sender"] in keep]
    if not msgs:
        sys.exit("No messages parsed - check the file format / --date-order")

    # anonymize
    rename = {}
    if args.anonymize:
        ranked = [n for n, _ in Counter(m["sender"] for m in msgs).most_common()]
        label = "חבר" if args.lang == "he" else "Member"
        rename = {n: f"{label} {i + 1}" for i, n in enumerate(ranked)}
        for m in msgs:
            m["sender"] = rename[m["sender"]]

    first_day, last_day = msgs[0]["ts"].date(), msgs[-1]["ts"].date()
    n_days = (last_day - first_day).days + 1
    all_days = [first_day + dt.timedelta(days=i) for i in range(n_days)]

    M = defaultdict(lambda: defaultdict(float))  # member -> metric
    mk = defaultdict(Counter)  # member -> media kinds
    m_days = defaultdict(set)
    m_hours = defaultdict(lambda: [0] * 24)
    m_words = defaultdict(Counter)
    m_df = defaultdict(Counter)
    m_emoji = defaultdict(Counter)
    m_delay = defaultdict(list)
    day_count = Counter()
    day_member = defaultdict(Counter)
    hour_count = [0] * 24
    wd_count = [0] * 7
    heat = [[0] * 24 for _ in range(7)]
    g_words, g_emoji = Counter(), Counter()
    pairs = Counter()
    media_total = Counter()
    minute_count = Counter()
    hour_bucket = Counter()
    link_domains = Counter()
    longest_msgs = []

    # conversation segmentation
    convs, cur = [], []
    prev = None
    for m in msgs:
        if prev and m["ts"] - prev["ts"] > gap:
            convs.append(cur)
            cur = []
        cur.append(m)
        prev = m
    convs.append(cur)

    for conv in convs:
        M[conv[0]["sender"]]["starters"] += 1
        M[conv[-1]["sender"]]["closers"] += 1
        pm = None
        for m in conv:
            if pm is not None:
                if m["sender"] != pm["sender"]:
                    pairs[(m["sender"], pm["sender"])] += 1
                    m_delay[m["sender"]].append((m["ts"] - pm["ts"]).total_seconds())
                else:
                    M[m["sender"]]["doubleTexts"] += 1
            pm = m

    for m in msgs:
        s, t, k, ts = m["sender"], m["text"], m["kind"], m["ts"]
        d, h = ts.date(), ts.hour
        wd = (ts.weekday() + 1) % 7  # Sunday = 0
        if k == "deleted":
            M[s]["deleted"] += 1
            continue
        if k == "call":
            M[s]["calls"] += 1
            continue
        M[s]["messages"] += 1
        m_days[s].add(d)
        day_count[d] += 1
        day_member[d][s] += 1
        hour_count[h] += 1
        wd_count[wd] += 1
        heat[wd][h] += 1
        m_hours[s][h] += 1
        minute_count[ts.replace(second=0)] += 1
        hour_bucket[ts.replace(minute=0, second=0)] += 1
        if h in MORNING:
            M[s]["morning"] += 1
        if h in NIGHT:
            M[s]["night"] += 1
        if k.startswith("media:"):
            kind = k.split(":", 1)[1]
            M[s]["media"] += 1
            mk[s][kind] += 1
            media_total[kind] += 1
            continue
        # text message
        M[s]["textMessages"] += 1
        if EDITED_RE.search(t):
            M[s]["edited"] += 1
            t = EDITED_RE.sub("", t)
        if POLL_RE.match(t):
            M[s]["polls"] += 1
        if LOCATION_RE.search(t):
            M[s]["locations"] += 1
        if CALL_RE.search(t):
            M[s]["calls"] += 1
        urls = URL_RE.findall(t)
        if urls:
            M[s]["links"] += len(urls)
            for u in urls:
                dom = re.sub(r"^https?://(www\.)?", "", u.lower()).split("/")[0]
                link_domains[dom] += 1
        words = tokenize(t)
        raw_words = len(t.split())
        M[s]["words"] += raw_words
        M[s]["chars"] += len(t)
        if raw_words > M[s]["longest"]:
            M[s]["longest"] = raw_words
        longest_msgs.append((raw_words, s, ts, t))
        M[s]["questions"] += "?" in t
        M[s]["exclaims"] += "!" in t
        letters = [c for c in t if c.isalpha() and c.lower() != c.upper()]
        if len(letters) >= 4 and all(c.isupper() for c in letters):
            M[s]["shouts"] += 1
        if LAUGH_RE.search(t):
            M[s]["laughs"] += 1
        c = len(curse_re.findall(t))
        M[s]["curses"] += c
        emos = EMOJI_RE.findall(t)
        M[s]["emojis"] += len(emos)
        for e in emos:
            m_emoji[s][e] += 1
            g_emoji[e] += 1
        for w in words:
            m_words[s][w] += 1
            g_words[w] += 1
        for w in set(words):  # document frequency: a single pasted essay cannot create a "signature word"
            m_df[s][w] += 1

    members = sorted(M.keys(), key=lambda x: -M[x]["messages"])
    total_msgs = int(sum(M[s]["messages"] for s in members))
    gword_total = sum(g_words.values()) or 1

    # signature words: how much more a member uses a word than the group does
    sig = {}
    for s in members:
        tot = sum(m_df[s].values()) or 1
        scored = []
        for w, c in m_df[s].items():
            if c < 3:
                continue
            share_m = c / tot
            share_g = sum(m_df[o][w] for o in members) / max(1, sum(sum(m_df[o].values()) for o in members))
            owners = sum(1 for o in members if m_df[o][w] > 0)
            if owners > max(3, len(members) // 2):
                continue
            scored.append((share_m / share_g * math.log(c + 1), w, c))
        scored.sort(reverse=True)
        sig[s] = [{"word": w, "count": c} for _, w, c in scored[:6]]

    member_rows = []
    for s in members:
        x = M[s]
        tm = x["textMessages"] or 1
        delays = m_delay[s]
        member_rows.append({
            "name": s,
            "messages": int(x["messages"]),
            "share": round(x["messages"] / total_msgs * 100, 1),
            "textMessages": int(x["textMessages"]),
            "media": int(x["media"]),
            "mediaKinds": dict(mk[s]),
            "words": int(x["words"]),
            "avgWords": round(x["words"] / tm, 1),
            "longest": int(x["longest"]),
            "chars": int(x["chars"]),
            "laughs": int(x["laughs"]),
            "questions": int(x["questions"]),
            "exclaims": int(x["exclaims"]),
            "shouts": int(x["shouts"]),
            "emojis": int(x["emojis"]),
            "curses": int(x["curses"]),
            "links": int(x["links"]),
            "deleted": int(x["deleted"]),
            "calls": int(x["calls"]),
            "edited": int(x["edited"]),
            "morning": int(x["morning"]),
            "night": int(x["night"]),
            "starters": int(x["starters"]),
            "closers": int(x["closers"]),
            "doubleTexts": int(x["doubleTexts"]),
            "activeDays": len(m_days[s]),
            "streak": longest_streak(m_days[s]),
            "perActiveDay": round(x["messages"] / max(1, len(m_days[s])), 1),
            "medianReplySec": med(delays),
            "replies": len(delays),
            "hours": m_hours[s],
            "topEmojis": [{"emoji": e, "count": c} for e, c in m_emoji[s].most_common(3)],
            "signatureWords": sig[s],
            "firstDate": min(m_days[s]).isoformat() if m_days[s] else None,
        })

    # awards (winner per category, only when someone actually has a value)
    def best(key, minimum=1, reverse=True, pool=None):
        rows = [r for r in (pool or member_rows) if r[key] is not None and r[key] >= minimum]
        if not rows:
            return None
        r = max(rows, key=lambda r: r[key]) if reverse else min(rows, key=lambda r: r[key])
        return {"key": key, "name": r["name"], "value": r[key]}

    # Exports made "without media" label nearly every item "<media not included>" with no type. Only a handful of
    # lines carry a type (video note, view-once voice...), so per-type numbers would be badly misleading.
    typed_media = sum(v for k, v in media_total.items() if k != "media")
    all_media = sum(media_total.values())
    media_known = all_media > 0 and typed_media / all_media >= 0.5
    big = [r for r in member_rows if r["textMessages"] >= 20]
    repliers = [r for r in member_rows if r["replies"] >= 10]
    awards = []
    for key, award, pool, rev in [
        ("messages", "chatter", None, True), ("media", "media", None, True), ("avgWords", "essay", big, True),
        ("laughs", "laughs", None, True), ("questions", "questions", None, True), ("night", "night", None, True),
        ("morning", "morning", None, True), ("starters", "starter", None, True), ("closers", "closer", None, True),
        ("curses", "curses", None, True), ("emojis", "emoji", None, True), ("activeDays", "loyal", None, True),
        ("longest", "longest", None, True), ("links", "links", None, True), ("doubleTexts", "double", None, True),
        ("exclaims", "exclaim", None, True), ("shouts", "shout", None, True), ("deleted", "deleter", None, True),
        ("streak", "streak", None, True), ("medianReplySec", "fast", repliers, False),
        ("medianReplySec", "slow", repliers, True), ("messages", "ghost", None, False),
    ]:
        a = best(key, minimum=0 if not rev else 1, reverse=rev, pool=pool)
        if a:
            a["award"] = award
            awards.append(a)
    for kind, award in [("sticker", "sticker"), ("audio", "voice"), ("image", "photo"), ("video", "video"), ("gif", "gifking")]:
        if not media_known:
            break
        rows = [(r["mediaKinds"].get(kind, 0), r["name"]) for r in member_rows]
        v, n = max(rows) if rows else (0, None)
        if v > 0:
            awards.append({"key": kind, "name": n, "value": v, "award": award})

    # time series
    days = [{"date": d.isoformat(), "messages": day_count.get(d, 0)} for d in all_days]
    hours = [{"hour": h, "messages": hour_count[h]} for h in range(24)]
    weekday = [{"day": i, "messages": wd_count[i]} for i in range(7)]

    # bar chart race (cumulative messages per member, downsampled to <=120 frames)
    top_names = members[:12]
    step = max(1, math.ceil(n_days / 120))
    frame_days = all_days[::step]
    if frame_days[-1] != all_days[-1]:
        frame_days.append(all_days[-1])
    run = Counter()
    cum_by_day = {}
    for d in all_days:
        run.update(day_member.get(d, {}))
        cum_by_day[d] = [run[n] for n in top_names]
    race = {"dates": [d.isoformat() for d in frame_days], "members": top_names,
            "cum": [cum_by_day[d] for d in frame_days]}

    # conversation stats
    conv_lens = [len(c) for c in convs]
    conv_durs = [(c[-1]["ts"] - c[0]["ts"]).total_seconds() / 60 for c in convs]
    li = max(range(len(convs)), key=lambda i: len(convs[i]))
    conversations = {
        "count": len(convs),
        "avgLength": round(sum(conv_lens) / len(convs), 1),
        "longest": {"messages": conv_lens[li], "minutes": round(conv_durs[li]),
                    "date": convs[li][0]["ts"].date().isoformat(),
                    "participants": len({m["sender"] for m in convs[li]})},
        "gapMinutes": args.conv_gap,
        "avgParticipants": round(sum(len({m["sender"] for m in c}) for c in convs) / len(convs), 1),
    }

    # silence / bursts / milestones
    gaps = [(msgs[i + 1]["ts"] - msgs[i]["ts"], msgs[i]["ts"], msgs[i + 1]["ts"]) for i in range(len(msgs) - 1)]
    # A stretch of months with no message at all is far more often a hole in the export than real silence,
    # so it is reported as missing data and kept out of "silence", averages and quiet-day counts.
    # (--keep-gaps counts it as real silence instead.)
    big_td = dt.timedelta(days=args.gap_days)
    data_gaps = [] if args.keep_gaps else [
        {"from": g[1].date().isoformat(), "to": g[2].date().isoformat(), "days": g[0].days}
        for g in gaps if g[0] >= big_td]
    for dg in data_gaps:
        for d in days:
            if dg["from"] < d["date"] < dg["to"]:
                d["gap"] = True
    gaps_real = [g for g in gaps if args.keep_gaps or g[0] < big_td] or gaps
    sil = max(gaps_real, key=lambda g: g[0]) if gaps_real else (dt.timedelta(0), msgs[0]["ts"], msgs[0]["ts"])
    effective_days = n_days - sum(1 for d in days if d.get("gap"))
    burst_min, burst_n = minute_count.most_common(1)[0]
    burst_hr, burst_hn = hour_bucket.most_common(1)[0]
    busiest = max(days, key=lambda d: d["messages"])
    quietest_active = min((d for d in days if d["messages"] > 0), key=lambda d: d["messages"])
    milestones = []
    counted = [m for m in msgs if m["kind"] != "deleted"]
    for n in (100, 500, 1000, 2500, 5000, 10000, 25000, 50000, 100000):
        if n <= len(counted):
            m = counted[n - 1]
            milestones.append({"n": n, "date": m["ts"].date().isoformat(), "name": m["sender"]})
    weeks = Counter()
    for d, c in day_count.items():
        weeks[d.isocalendar()[:2]] += c
    wk, wn = weeks.most_common(1)[0]
    facts = {
        "burstPerMinute": {"count": burst_n, "at": burst_min.strftime("%Y-%m-%d %H:%M")},
        "burstPerHour": {"count": burst_hn, "at": burst_hr.strftime("%Y-%m-%d %H:00")},
        "longestSilenceHours": round(sil[0].total_seconds() / 3600, 1),
        "silenceFrom": sil[1].strftime("%Y-%m-%d %H:%M"), "silenceTo": sil[2].strftime("%Y-%m-%d %H:%M"),
        "quietDays": sum(1 for d in days if d["messages"] == 0 and not d.get("gap")),
        "dataGaps": data_gaps,
        "busiestDay": busiest, "quietestActiveDay": quietest_active,
        "busiestWeek": {"messages": wn, "year": wk[0], "week": wk[1]},
        "groupStreak": longest_streak({d for d, c in day_count.items() if c}),
        "firstMessage": {"at": msgs[0]["ts"].strftime("%Y-%m-%d %H:%M"), "name": msgs[0]["sender"]},
        "lastMessage": {"at": msgs[-1]["ts"].strftime("%Y-%m-%d %H:%M"), "name": msgs[-1]["sender"]},
        "milestones": milestones,
        "totalChars": sum(r["chars"] for r in member_rows),
        "bookPages": round(sum(r["words"] for r in member_rows) / 300),
    }
    longest_msgs.sort(reverse=True)
    if longest_msgs:
        w, s, ts, _ = longest_msgs[0]
        facts["longestMessage"] = {"words": w, "name": s, "date": ts.date().isoformat()}

    totals = {
        "messages": total_msgs,
        "words": sum(r["words"] for r in member_rows),
        "media": sum(r["media"] for r in member_rows),
        "mediaKinds": dict(media_total),
        "mediaTypeKnown": media_known,
        "laughs": sum(r["laughs"] for r in member_rows),
        "questions": sum(r["questions"] for r in member_rows),
        "emojis": sum(r["emojis"] for r in member_rows),
        "curses": sum(r["curses"] for r in member_rows),
        "links": sum(r["links"] for r in member_rows),
        "deleted": sum(r["deleted"] for r in member_rows),
        "calls": sum(r["calls"] for r in member_rows),
        "members": len(member_rows),
        "days": n_days,
        "activeDays": sum(1 for d in days if d["messages"] > 0),
        "perDay": round(total_msgs / max(1, effective_days), 1),
        "effectiveDays": effective_days,
        "peakHour": max(hours, key=lambda h: h["messages"])["hour"],
        "peakWeekday": max(weekday, key=lambda d: d["messages"])["day"],
        "joins": system["joins"], "leaves": system["leaves"],
    }

    pairs_out = [{"replier": a, "to": b, "count": c} for (a, b), c in pairs.most_common(40)]
    # who-talks-to-whom symmetric strength
    sym = Counter()
    for (a, b), c in pairs.items():
        sym[tuple(sorted((a, b)))] += c
    best_pair = [{"a": a, "b": b, "count": c} for (a, b), c in sym.most_common(10)]

    lang = args.lang
    if not lang:
        he = sum(1 for m in msgs[:3000] for ch in m["text"] if "֐" <= ch <= "׿")
        en = sum(1 for m in msgs[:3000] for ch in m["text"] if ch.isascii() and ch.isalpha())
        lang = "he" if he > en * 0.3 else "en"

    out = {
        "meta": {
            "title": args.title or group_name or "Group", "lang": lang,
            "start": first_day.isoformat(), "end": last_day.isoformat(), "days": n_days,
            "generated": dt.date.today().isoformat(), "anonymized": bool(args.anonymize),
            "convGapMinutes": args.conv_gap, "dateOrder": args._order,
        },
        "totals": totals, "members": member_rows, "awards": awards,
        "days": days, "hours": hours, "weekday": weekday, "heatmap": heat,
        "pairs": pairs_out, "bestPairs": best_pair,
        "words": [{"word": w, "count": c} for w, c in g_words.most_common(40)],
        "emojis": [{"emoji": e, "count": c} for e, c in g_emoji.most_common(16)],
        "domains": [{"domain": d, "count": c} for d, c in link_domains.most_common(8)],
        "conversations": conversations, "facts": facts, "race": race,
    }
    if args.include_quotes and longest_msgs:
        out["highlights"] = [
            {"name": s, "date": ts.date().isoformat(), "words": w, "text": t[:320]}
            for w, s, ts, t in longest_msgs[:3]
        ]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("chat", nargs="+",
                    help="one or more exports of the SAME chat (.txt/.zip); overlapping messages are de-duplicated")
    ap.add_argument("-o", "--out", default="stats.json")
    ap.add_argument("--title")
    ap.add_argument("--lang", choices=["he", "en"])
    ap.add_argument("--date-order", choices=["dmy", "mdy"], default="dmy")
    ap.add_argument("--conv-gap", type=int, default=60, help="minutes of silence that end a conversation")
    ap.add_argument("--min-messages", type=int, default=1, help="drop members with fewer messages")
    ap.add_argument("--gap-days", type=int, default=120,
                    help="a stretch with no messages at all this long is treated as missing export data")
    ap.add_argument("--keep-gaps", action="store_true", help="count long stretches as real silence")
    ap.add_argument("--anonymize", action="store_true")
    ap.add_argument("--include-quotes", action="store_true", help="store the longest messages' text")
    ap.add_argument("--curses-file", help="extra words to count as curses, whitespace separated")
    args = ap.parse_args()

    msgs, system, group_name, seen, orders = [], Counter(), None, Counter(), []
    for path in args.chat:
        entries = split_entries(read_text(path))
        if not entries:
            sys.exit(f"No WhatsApp-style lines found in {path}. Is this a chat export (.txt/.zip)?")
        order = detect_order(entries, args.date_order)
        orders.append(order)
        fmsgs, fsys, gname = build_messages(entries, order)
        group_name = group_name or gname
        # merge: keep every message of the first file, then only the copies a later file has beyond what we already hold
        local = Counter()
        added = 0
        for m in fmsgs:
            k = (m["ts"], m["sender"], m["text"])
            local[k] += 1
            if local[k] > seen[k]:
                msgs.append(m)
                added += 1
        for k, v in local.items():
            seen[k] = max(seen[k], v)
        system.update(fsys)
        print(f"  {Path(path).name}: {len(fmsgs)} messages, {added} new")
    msgs.sort(key=lambda x: x["ts"])
    args._order = orders[0]
    if not group_name:
        fm = re.search(r"(?:WhatsApp Chat with|WhatsApp עם|צ'אט WhatsApp עם|צ׳אט WhatsApp עם)\s+(.+?)(?:\.txt|\.zip)?$",
                       Path(args.chat[0]).stem + Path(args.chat[0]).suffix)
        group_name = fm.group(1).strip() if fm else None
    stats = analyze(msgs, system, args, group_name)
    Path(args.out).write_text(json.dumps(stats, ensure_ascii=False, indent=1), encoding="utf-8")
    t = stats["totals"]
    f = stats["facts"]
    for dg in f["dataGaps"]:
        print(f"WARNING: no messages at all between {dg['from']} and {dg['to']} ({dg['days']} days). Treated as MISSING "
              "export data (excluded from silence/averages and marked on the charts). Confirm with the user; "
              "pass --keep-gaps if it is real silence.")
    if not f["dataGaps"] and f["longestSilenceHours"] > 24 * 30:
        print(f"WARNING: no messages for {f['longestSilenceHours'] / 24:.0f} days ({f['silenceFrom']} -> {f['silenceTo']}). "
              "Check the raw file and confirm with the user that this is real silence, not a gap in the export.")
    print(f"OK {args.out}: {t['messages']} messages, {t['members']} members, {t['days']} days "
          f"({stats['meta']['start']} -> {stats['meta']['end']}), date order {order}, lang {stats['meta']['lang']}")


if __name__ == "__main__":
    main()
