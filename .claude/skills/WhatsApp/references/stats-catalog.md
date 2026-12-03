# Stats catalog

Everything `analyze_chat.py` writes to `stats.json`.

**Totals** - messages (text+media, deleted excluded), words, media (by kind: image, sticker, audio, video, gif, document, contact), laughs (messages with חחח/haha/lol/😂), questions (contain `?`), emojis, swears, links, deleted, members, days, active days, per-day average, peak hour, peak weekday, joins/leaves.

**Per member** - messages, share %, text vs media, media kinds, words, avg words/message, longest message (words), characters, laughs, questions, exclamations, ALL-CAPS shouts, emojis, swears, links, deleted, edited, morning (5-9) and night (23-6) messages, conversations started and closed, back-to-back messages (double texts), active days, longest day-streak, messages per active day, median reply time (seconds), 24-hour activity histogram, top 3 emojis, 6 signature words (words the member uses far more than the group - lift x log count, min 3 uses), first active date.

**Awards** (winner only if the value is meaningful): chatter, media, essay (avg words, min 20 text msgs), laughs, questions, night, morning, starter, closer, curses, emoji, loyal, longest, links, double texter, exclaim, shouter, deleter, streak, fastest/slowest replier (min 10 replies), ghost, sticker/voice/photo/video/gif kings.

**Time** - messages per day (incl. quiet days), per hour, per weekday (Sunday=0), weekday x hour heatmap, bar-chart-race frames (cumulative per member, top 12, <=120 frames).

**Social** - reply pairs (replier -> to, within a conversation), best symmetric pairs, conversations (count, avg length, avg participants, longest). A conversation ends after `--conv-gap` minutes of silence.

**Facts** - most messages in one minute / hour, longest silence (hours + from/to), quiet days, busiest day/week, group streak, first/last message, milestones (message #100/500/1000/...), characters typed, book pages (words/300), longest message.

**Words/emojis** - top 40 words (Hebrew+English stopwords, laughter and numbers removed), top 16 emojis, top link domains.

Privacy: only aggregates are stored. `--include-quotes` is the only switch that stores message text.
