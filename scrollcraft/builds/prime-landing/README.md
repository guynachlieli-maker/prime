# PRIME landing page (scroll-craft build)

A Hebrew, RTL, scroll-driven landing page for PRIME. Grammar: split stage ("today" vs "the goal").
Every number on the page is computed in the browser by PRIME's own engine (`src/engine`), bundled into `prime-engine.js`.

- `BRIEF.md`: the brief, feeling curve, peak and the decisions behind them.
- `index.html`, `page.css`, `page.js`: the page. `scrollcraft.js/.css`: the scroll-craft engine (unchanged).
- `build.mjs` + `src/engine-entry.ts`: rebuild `prime-engine.js` after engine changes: `node scrollcraft/builds/prime-landing/build.mjs` from the repo root.
- Preview: `node .claude/skills/scroll-craft/scripts/serve.mjs --root scrollcraft/builds/prime-landing --port 4500`.
- The call to action opens the app at https://guynachlieli-maker.github.io/prime/.
