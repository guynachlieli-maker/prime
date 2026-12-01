#!/usr/bin/env python3
"""Generate a synthetic Hebrew WhatsApp export (Android format) for testing the skill.

    python make_sample_chat.py sample_chat.txt [--ios]
"""
import random
import sys
import datetime as dt

random.seed(7)
ios = "--ios" in sys.argv
out = [a for a in sys.argv[1:] if not a.startswith("--")][0]

members = {"גיא": 5, "רועי": 4, "יהב": 3, "נועם": 2.5, "דני": 1.5, "איתי": 1}
phrases = [
    "מה קורה אחי", "יאללה מי בא הערב?", "חחחחח תשמע בחיים לא צחקתי ככה", "מישהו יודע מתי חוזרים?",
    "אין מצב", "וואלה אחלה", "מה השעה?", "שולח תמונה עוד רגע", "סבבה אני בדרך 😂", "מי לוקח את הציוד?",
    "הכובע הכחול נעלם מהחדר", "לילה טוב לכולם 🌙", "בוקר טוב צבא!", "https://example.com/news", "איזה חרא של מזג אוויר",
    "אתם רציניים?? 😂😂", "תכינו קפה", "זה הדבר הכי טוב שקראתי בחיים", "נתראה בסופ״ש 🔥", "ממש כבד היום",
]
media = ["<Media omitted>", "<מדיה הושמטה>", "‎sticker omitted", "‎image omitted", "‎audio omitted"]
start = dt.datetime(2026, 11, 4, 8, 0)
lines, t = [], start
weights = list(members.values())
names = list(members)
for day in range(25):
    d = start.date() + dt.timedelta(days=day)
    if day in (9, 10):
        continue
    for _ in range(random.randint(25, 70) * (2 if d.weekday() in (4, 5) else 1)):
        hour = random.choices(range(24), [1, 1, 0.3, 0.2, 0.2, 0.5, 1, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 6, 8, 9, 8, 6, 4, 2])[0]
        ts = dt.datetime(d.year, d.month, d.day, hour, random.randint(0, 59), random.randint(0, 59))
        who = random.choices(names, weights)[0]
        text = random.choice(media) if random.random() < 0.18 else random.choice(phrases)
        if random.random() < 0.02:
            text = "שורה ראשונה\nשורה שנייה של הודעה ארוכה " + "מילה " * 40
        lines.append((ts, who, text))
lines.sort()
with open(out, "w", encoding="utf-8") as f:
    f.write("‎12/11/2026, 08:00 - ההודעות והשיחות מוצפנות מקצה לקצה.\n" if not ios else "")
    f.write('04/11/2026, 07:59 - גיא יצר את הקבוצה "חדר אחושרמוטה"\n' if not ios else "")
    for ts, who, text in lines:
        if ios:
            f.write(f"[{ts:%d/%m/%Y}, {ts:%H:%M:%S}] {who}: {text}\n")
        else:
            f.write(f"{ts:%d/%m/%Y}, {ts:%H:%M} - {who}: {text}\n")
print(f"wrote {out}: {len(lines)} messages")
