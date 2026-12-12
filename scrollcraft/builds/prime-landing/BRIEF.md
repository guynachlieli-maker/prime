# BRIEF: PRIME landing page

**Self-authored under explicit creative delegation.** Guy's words (12.12.2026): "דף נחיתה ל-PRIME, תחליט אתה". Everything below the subject line is an authored decision, not a quotation. Evidence comes from the repo (HANDOFF.md, `src/engine`, `public/*.json`); assumptions are marked.

## Subject (Step 1)

1. **What is this, and who is it for?** PRIME is a Hebrew, RTL, installable web app that builds one plan for nutrition and training from a person's own numbers: calorie and macro targets with the reason and source behind each number, a menu from the Ministry of Health national nutrition database, a training plan, and a body forecast week by week. For Hebrew speakers in Israel who train or want to start, and who are tired of guessing. (Evidence: HANDOFF.md updates 1-8.)
2. **What must the visitor believe by the end?** "The way from where I am today to my goal can be calculated, and PRIME calculates it from my numbers, at a safe pace."
3. **What does the visitor do next?** Open the app and build a plan. One label everywhere: **לבנות את התכנית שלי**. Destination: the live app, `https://guynachlieli-maker.github.io/prime/`.
4. **What exists?** No photography, no footage, no logo file beyond the app's gold "P" mark. Brand tokens from `src/styles.css`: off-black `#0b0a08`, gold `#d8b45e`, ivory `#f7f3ea`; faces Frank Ruhl Libre (display) and Heebo (text). The product's own visual idiom: a 2D SVG body "hologram" (`src/ui/HoloFigure.tsx`) driven by the real body-shape and forecast code.
5. **Art direction.** Not one of the photographic worlds. PRIME's own illustrated idiom (the hologram body on a projector floor) is the brand's genuine visual identity, which is the case worlds.md allows. No generated imagery: kie.ai is not reachable from this environment, and the brand needs none.

## The eight topics (authored)

1. **Vibe:** precise, calm, warm, honest, no hype. References: a tailor's measuring chart; the instrument panel of a night flight; the Hebrew typography of a well-set prayer book (Frank Ruhl).
2. **Journey, in order:** first both bodies, today and the goal, side by side with a line between them. Then the questions everyone guesses at, answered with numbers and their reasons. Then what the answers are built on (the national food database, the exercise library). A quiet breath about safe pace. Then time itself: the weeks pass under your hand and the goal body is built week by week from the forecast. Last: today steps aside and only the goal and one action remain.
3. **Energy curve:** calm open, a brisk middle (questions and answers), heavy and slow on the facts, near-silent before the peak, the peak slow and long, a quiet decisive close.
4. **Feeling stage by stage, and the one moment:** see the feeling curve below. The moment: *"I scrolled and the weeks went by, and the body on the left changed week by week from real numbers, until the line moved over and today was gone."*
5. **The thing no other site does:** the page runs the product's real calculation engine in the browser. Change the starting numbers and the whole page recalculates for you, nothing sent anywhere.
6. **Distance from premium-minimal:** premium-minimal is the brand's own (black and gold, already in the app), so it is chosen, not defaulted. Leaning editorial in type: Frank Ruhl at display scale, tabular numerals, measured columns.
7. **One world or scenes:** neither a flight nor cuts: one held split, two sides in tension for the whole page, resolved by scroll. Grammar: **split stage**.
8. **Assets:** none supplied. Everything is real markup plus the product's own SVG body code. Zero generation spend.

## Grammar and why the other seven lost

**Split stage.** PRIME's core idea is literally a comparison: today next to the forecast (the app's body-journey screen). The divider is the chrome.

- Filmic one-shot: a carried feeling, but PRIME's argument is a comparison, and filmic hides the very line the argument is about.
- Chaptered editorial: good for the evidence, wrong for the emotional core (time passing), and it bans the scrub-like continuity the peak needs.
- Live surface: tempting (the engine is real), but its bans on any marketing claim fight a consumer launch page, and the app itself is one click away.
- Continuous world: there is no geography. A body is not a place to fly through.
- Typographic poster: PRIME's asset is not a sentence, it is a computation.
- Gallery / catalog: the visitor's question is "will it work for me", not "what are the options".
- Rhythmic cutlist: the opposite of the calm, measured voice of a health product with safety rails.

## Journey (beats)

```
1  Recognition   today and the goal, two bodies, one line between them
2  Clarity       the questions everyone guesses at, answered with a number and its reason
3  Substance     what those numbers stand on: national food data, exercises, programs
4  Restraint     a safe pace, and nothing faster
5  Time          the weeks pass under the hand; the goal body is built from the forecast
6  Commitment    today steps aside; one action
```

## Feeling curve (written before the score)

```
1  Recognition  the visitor's own "today" sitting next to a goal, calm, nothing pushy: two figures, one line
2  Relief       guesses on one side ("כמה לאכול?") meet exact numbers with a reason on the other, wiped in one by one
3  Trust        real counts land (4,509 foods, 67,624 barcodes, 876 exercises), set like a ledger, heavy and still
4  Calm         almost nothing on screen: one line about pace, the two figures breathing. Authored silence
5  Awe          scroll becomes time: a week counter runs, the goal body changes shape week by week, the line starts to travel   ← PEAK
6  Resolve      the line reaches the edge, today is gone, the goal holds full width with one action under it
```

No two adjacent feelings repeat.

## The peak

> "I scrolled and the weeks went by, and the body on the left changed week by week from real numbers, until the line moved over and today was gone."

Lives in act 5 (the week dial). It gets the largest scroll span on the page (~35% of the pinned travel), the silence of act 4 in front of it, and the only continuously morphing element on the page.

## Tell-someone sentence

**It's the site where you scroll through the weeks and watch your goal body get built from your own numbers, right next to today's.**

## Signature move

**The week dial on the divider, running the real engine.** The divider between the two sides is a calendar: during the peak it counts weeks, and each week's figure, weight, body-fat and range on the goal side is computed by PRIME's own `simulateJourney` + `bodyShape` code in the page. "המספרים שלי" on the divider opens five fields; the whole page (answers in act 2, the journey in act 5, the close) recalculates on the visitor's own numbers, locally. Nothing is sent.

## Authored silence

Act 4 (pace) is deliberately near-empty: two figures, one sentence. This is intended, not dead scroll.

## Honesty rules for this build

- Only real numbers: 4,509 foods (`public/moh-foods.json`), 67,624 barcodes from 9 chains (`public/il-barcodes.json`), 876 exercises (`public/exercises.json`), 8 programs (`src/data/programs.ts`). No users, ratings, testimonials or prices.
- The default profile is labelled on the page as an example.
- The body figure exaggerates change for visibility, exactly as the app does, and says so. The numbers are the forecast, unexaggerated.
- The medical disclaimer stays on the page.
