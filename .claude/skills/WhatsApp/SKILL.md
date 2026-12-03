---
name: WhatsApp
description: Turn a WhatsApp chat or group export (.txt or .zip, Hebrew or English) into a Wrapped-style dashboard with statistics, awards, a message race, heatmaps, per-member cards and fun facts. Use this whenever the user uploads or mentions a WhatsApp export, a chat file, a ".zip" or ".txt" that looks like a chat, or asks for group or chat stats, "סיכום", "סטטיסטיקות", "וואטסאפ", "wrapped", or a dashboard about a conversation, even if they do not say WhatsApp. When a chat file is attached, run the workflow straight away without asking questions first.
---

# WhatsApp Group Wrapped

Builds a single self-contained HTML dashboard from a WhatsApp chat export. The user's earlier requests shaped this skill: **many more statistics**, **a "wow" look**, and **text that is always readable** (no black-on-black). The bundled scripts do the heavy lifting so the result is consistent every time.

## Workflow

1. **Get the export.** Uploaded files usually sit in `/root/.claude/uploads/<session>/` (check `.saved-uploads.jsonl` for the real name). Run the workflow on the file straight away. Only ask when there is no file at all, and then tell the user how to export: WhatsApp → group or chat → Export chat → *Without media*. A `.txt` or the `.zip` both work. Several exports of the same chat can be given together and are merged. If there is no file, `scripts/make_sample_chat.py` makes a fake chat for a demo, and it must be labelled as fake.
2. **Analyze** (numbers only; message text is never stored):
   ```bash
   python scripts/analyze_chat.py chat.txt -o stats.json --title "Group name"
   # several exports of the SAME chat (other phone, older backup...) can be merged; duplicates are removed:
   python scripts/analyze_chat.py export1.zip export2.txt -o stats.json --title "Group name"
   ```
   Useful flags: `--lang he|en`, `--date-order dmy|mdy` (auto-detected; set it if dates look swapped), `--conv-gap 60` (minutes of silence that end a conversation), `--min-messages N` (drop lurkers/ex-members), `--anonymize` (Member 1, 2, ...), `--include-quotes` (stores the 3 longest messages - ask first, it is private text), `--curses-file words.txt`.
   Read the one-line summary it prints (messages, members, date range, date order). Sanity-check it with the user if the numbers look off.
3. **Build the page:**
   ```bash
   python scripts/build_dashboard.py stats.json -o wrapped.html            # standalone, open in any browser
   python scripts/build_dashboard.py stats.json -o wrapped_artifact.html --artifact   # fragment to publish with the Artifact tool
   python scripts/check_contrast.py        # must print ALL GOOD
   ```
4. **Look at it before publishing.** Render with Playwright (preinstalled in cloud sessions), scroll through so reveal animations fire, and screenshot dark + light + 400px mobile. Check: no console errors, no horizontal scroll, every label readable.
5. **Publish** with the Artifact tool: load the `artifact-design` skill first (the page is already themed; keep its `<title>` and tokens), publish `wrapped_artifact.html` (the `--artifact` build; the publisher adds its own skeleton) privately, give the user the link. The chat is private data, so do not share it widely and say it is private by default.

## What the dashboard contains

Hero with live sparks, 16 animated KPI cards, podium with confetti, ~25 auto-computed awards, animated bar-chart race (play button), text-vs-media bars, weekday columns, radial 24h clock, weekday x hour heatmap, daily timeline with 7-day average, calendar, reply network, best pairs, per-member cards (hour sparkline, signature words, emojis, reply speed), word cloud, emoji wall, media donut, conversation stats, ~15 facts (silence, bursts, milestones, streaks), sortable full table. See `references/stats-catalog.md` for every metric and how it is computed.

## Design rules (why the template looks the way it does)

- **Contrast is a hard requirement.** All colors are tokens in `:root` of `assets/dashboard.html`; text sits on solid surfaces, and text over a colored fill uses `--ink` (dark on bright accents in dark mode, white on deep accents in light mode). `check_contrast.py` verifies 88 pairs across both themes. After changing any color, rerun it. Never put a hard-coded color on text.
- Calendar cell text color is computed from the cell's actual blended background, because a gradient of intensities has no single safe text color.
- Chat names and words are untrusted: the template only uses `textContent`, never raw HTML.
- Respect `prefers-reduced-motion`; everything works at 400px and in RTL (Hebrew) or LTR (English) automatically from `meta.lang`.

## Extending

- New metric: compute it in `analyze_chat.py` (per-member row or `facts`), then show it in `assets/dashboard.html` (add to `KPI`, `awards` map `S.aw`, or `drawFacts`). Add strings for **both** `he` and `en` objects.
- New language: add another strings object next to `he`/`en` in the template.
- The curse list and stopword sets live at the top of `analyze_chat.py`.

## Troubleshooting

- "No messages parsed": the export format differs; check the first lines of the file and the `LINE_RE` regex. iOS (`[12/11/2026, 19:31:05] Name: text`) and Android (`12/11/2026, 19:31 - Name: text`), 24h and AM/PM are supported.
- **Long stretches with no message at all (default: 120+ days)** are treated as *missing export data*: the analyzer prints a WARNING, the dashboard shows a "missing data" notice and a shaded band on the timeline, and the stretch is excluded from "longest silence", messages/day and quiet-day counts. In the user's own exports three unrelated chats all lacked the same window (Apr 2024 - Nov 2025), which points at the export, not at real silence. Pass `--keep-gaps` to count it as real silence, `--gap-days N` to change the threshold, and always tell the user what was detected.
- **A huge "longest silence" (months or years)**: the analyzer prints a WARNING. Verify it against the raw file (no lines for those dates in any format) and ask the user whether they really did not talk then. Exports can miss periods (disappearing messages, restored backups, a changed number). Never present a gap like that as a fun fact without confirming.
- Swapped day/month: pass `--date-order mdy`.
- A member appears twice (phone number vs saved name): rename in the source file or merge by editing `stats.json`.
- **Exports are often incomplete.** The dashboard can only count what is in the file; it says so under the title. Tell the user plainly when density is low or a period is missing, and suggest exporting again from the phone that holds the full history (WhatsApp Web/Desktop and freshly restored phones only have what they synced) and merging all exports with the multi-file command above.
- **Media types**: an export made *without media* labels almost every item `<המדיה לא נכללה>` / `<Media omitted>` with no type. The analyzer sets `mediaTypeKnown=false` then, and the dashboard hides the per-type donut and per-type awards instead of showing the few lines that happen to carry a type (e.g. "video note"). Never present those as real photo/video counts.
- Media counts look low: exports made *without media* mark them as `<Media omitted>`; that is expected.
