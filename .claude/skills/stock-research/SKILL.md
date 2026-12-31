---
name: stock-research
description: Use when the user asks to research, analyze or check a publicly traded company or stock (US, Tel Aviv, Hong Kong, China or other), wants due diligence, a fundamental analysis, a moat or valuation check, or bull and bear cases, or types /stock-research with a ticker. Hebrew triggers - מניה, מניות, תחקור מניה, ניתוח מניה, בדיקת נאותות, שווי חברה, דוחות כספיים של חברה, כדאי להשקיע ב.
---

# Stock research

Fundamental due diligence on one listed company, ending in a cited report. The method lives in `upstream/` and comes unchanged from a public repo. This file says how to run it here, and wins where the two differ. Paths are relative to this skill's folder.

## Pick the depth

| Depth | When | How |
|---|---|---|
| **Quick** (default) | The user gave a ticker and no depth | Work alone, one compact report covering all 7 phases |
| **Standard** | "מלא", "מעמיק", "full" | Work alone, phase by phase, one file per phase |
| **Agent team** | The user explicitly asks for agents or the 28-agent run | Up to 4 parallel agents per phase, as upstream describes |

Upstream always launches about 28 agents. That is expensive, so do it only when asked, and say what it involves first.

## Run it

1. **Set the frame.** Style (value, growth, turnaround, dividend), holding period, risk tolerance, focus. If the user did not say, use balanced, 1-2 years, equal weight, and state that in one line. Ask only if the company itself is ambiguous. Full question set: `upstream/stock-question-refiner/GUIDE.md`.
2. **Collect the numbers first** (see Data), then the narrative.
3. **Work the phases.** Read the matching section of `upstream/stock-research-executor/phases.md` (find it with `grep -n '^## Phase'`), not the whole file:
   business, industry, segments and profit drivers, financial quality, governance, bull and bear cases, valuation and moat.
4. **Cross-check**, always: operating cash flow against net income over 3-5 years, the company against 2-4 peers, and 3-5 concrete ways the thesis fails.
5. **Verify citations** by `upstream/citation-validator/GUIDE.md`. Open the source behind every number in the summary. Drop or mark what cannot be confirmed.
6. **Write the synthesis** and deliver.

For sources that contradict each other, use `upstream/synthesizer/GUIDE.md`. `upstream/got-controller/` is only for an agent-team run.

## Data

Never take a price, multiple or financial figure from memory. Give each one its date or period, currency and source.

- **Firecrawl, if connected:** load the `Firecrawl:markets-and-filings` skill. `sec-gov` covers US filings, `finance-yahoo-com` covers quotes and history. Calls cost credits, so fetch only what the report needs.
- **Otherwise:** WebSearch, then WebFetch on the company's investor-relations page or the filing itself.
- **Israeli companies:** filings are on MAYA (maya.tase.co.il), often in Hebrew. MAYA's bot protection refuses direct requests; do not work around it. Use the company's investor-relations page, or ask the user to download the PDF and attach it. Tel Aviv prices are quoted in agorot: 100 agorot = 1 shekel. Yahoo (symbol `TEVA.TA`, currency `ILA`) gives the price in agorot but `market_cap` in shekels. When `financial_currency` is USD, its `trailing_pe` and `forward_pe` divide shekels by dollars and are wrong: convert and compute them yourself, or use the US listing. Many also file 20-F or 10-K with the SEC.
- A blocked site is a gap to report, not a figure to estimate.

Upstream names some tools that may not exist here: `Task` is `Agent`, and `mcp__web_reader__webReader` is WebFetch or Firecrawl. Skip `mcp__4_5v_mcp__analyze_image`.

## Deliver

- Write in the user's language. The upstream text is English and Chinese; none of the Chinese goes into the report.
- Save to `RESEARCH/STOCK_<ticker>_<company>/`. Quick is one `report.md`; the other depths use the layout in `upstream/COMMAND.md`. Send the user the summary file. Commit only if asked.
- Open with: what the company does in one sentence, the assessment, the three strongest points for, the three strongest against, and what would change the view.
- Rate the fundamentals 🟢 strong / 🟡 mixed / 🔴 weak. Upstream labels these "Strong Buy / Hold / Avoid"; do not use those labels. No target price and no instruction to buy or sell.
- End with one line: this is general information, not investment advice.

## Update

Clone `https://github.com/liangdabiao/Claude-Code-Stock-Deep-Research-Agent`, then run `python3 scripts/sync.py <clone>`. It replaces `upstream/`; the source commit is in `upstream/COMMIT`.

The upstream README states the MIT License but the repo has no LICENSE file. It credits Ankit at MyBCAT.
