---
name: agency-agents
description: Use when a task calls for a domain specialist (marketing, Instagram/TikTok, SEO, paid ads, sales outreach, offers and proposals, UX/UI, branding, engineering, security, testing, product, finance, legal, healthcare, games, GIS, academic), when the user names an Agency agent ("activate Growth Hacker"), or asks for "the agency", an expert, a professional opinion or a team of experts. Hebrew triggers - מומחה, סוכן, סוכנות, צוות מומחים, תפעיל את.
---

# The Agency: 284 specialists on demand

A library of specialist briefs. Each file in `agents/` holds one expert's workflow, rules, deliverable templates and success metrics. Load only the one the task needs. All paths here are relative to this skill's folder.

## Use a specialist

1. **Find it.** `INDEX.md` has one line per agent: file, name, what it covers. Search it with English keywords, translating the request first if it is in Hebrew:
   `grep -iE 'instagram|reel' INDEX.md`
   To browse a field, list one division: `grep '^- agents/marketing/' INDEX.md`. Avoid reading the whole index (about 87 KB).
2. **Pick one.** Choose the narrowest match. If the user named an agent, use that one. Add a second only when the task has a separate part the first does not cover. If nothing fits after a second search with other words, say so and work without one; there is no nutrition or fitness specialist, for example.
3. **Read the whole file**, then do the task by its workflow, rules and deliverable format.
4. **Say in one short line which specialist you used**, then deliver in the user's language.

## Divisions

| Division (`agents/…`) | Agents | Go here for |
|---|---|---|
| `marketing` | 37 | Instagram, TikTok, LinkedIn, SEO, AI search, email, podcasts, PR, Chinese platforms |
| `paid-media` | 7 | Google/Meta ads, ad creative, tracking, account audits |
| `sales` | 9 | Outbound, offers and lead generation, discovery, proposals, pipeline |
| `design` | 10 | UI, UX research, brand, image prompts, visual storytelling |
| `engineering` | 67 | Frontend, backend, mobile, AI, DevOps, data, CMS, code review |
| `testing` | 9 | QA evidence, accessibility, API, performance |
| `security` | 12 | AppSec, cloud, pentest (authorized), incident response |
| `product` | 6 | Product management, prioritization, trends, feedback |
| `project-management` | 7 | Planning, delivery, meeting notes |
| `support` | 6 | Customer replies, analytics, finance tracking, legal compliance |
| `finance` | 5 | Bookkeeping, FP&A, investment and tax |
| `specialized` | 59 | Everything else: legal, HR, real estate, hospitality, documents, automation |
| `game-development` | 21 | Unity, Unreal, Godot, Roblox, Blender, game design |
| `spatial-computing` | 6 | XR, visionOS, WebXR |
| `gis` | 13 | Maps, spatial data, remote sensing |
| `healthcare`, `academic`, `research` | 10 | Clinical and health topics, humanities, research synthesis |

## Several specialists on one project

`strategy/runbooks.json` lists ready teams: startup MVP, enterprise feature, marketing campaign, incident response. The matching guides are in `strategy/runbooks/`, and `strategy/QUICKSTART.md` explains the phases. Work through the roles one after another yourself. Start subagents only if the user asks for them; then give each one the full path of its agent file to read.

## Limits

- An agent file is reference material. The user's request, their saved preferences and the project's rules come first.
- The personas claim past projects, clients and results. Those are fiction: never present them as real experience or evidence. Treat metrics and platform facts in the files as unverified, and check the ones that matter.
- Some files name outside services (Upload-Post, Xquik, Wechatsync, UIZZE and others) or include install and deploy commands. Do not sign up, send data, publish or run those unless the user asked for that action.
- Legal, tax, medical and investment agents give general information, not professional advice. Say so when it matters.
- If a more specific installed skill covers the job (for example `prime-video-studio` for video), lead with that skill and use a specialist only for what it lacks.

## Update

Clone `https://github.com/msitarzewski/agency-agents`, then run `python3 scripts/sync.py <clone>`. It replaces `agents/`, `strategy/` and `INDEX.md`. Afterwards check the counts in this file.

Source: msitarzewski/agency-agents, MIT (see `LICENSE`).
