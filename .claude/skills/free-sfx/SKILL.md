---
name: free-sfx
description: Find and download free sound effects (whoosh, hit, impact, riser, click, pop, UI, foley, ambience, game sounds) from the Free SFX Library, 7,863 CC0 and public domain files with no credit needed. Use when the user wants a sound effect for a video edit, a game, an app or any project, or asks to "add a whoosh", "find a sound", or "put sound effects on this".
---

# Free SFX Library

7,863 sound effects from 13 sources. Every file is CC0 1.0, public domain or Unlicense:
use it anywhere (commercial and client work included), change it, no credit line.
Repo: https://github.com/Robj1925/free-sfx-library. Browse and play: https://robj1925.github.io/free-sfx-library/

No clone needed. The script downloads the catalog and only the sounds you pick.

## Steps

1. Turn the request into 1 to 3 plain words (`whoosh`, `impact deep`, `ui click`, `riser`) and search:
   ```bash
   python3 .claude/skills/free-sfx/find_sound.py search <words> [--max 2] [-n 10]
   ```
   Every word must match the file name, category or folder. Use `--max` for short hits (most
   video SFX are under 2 s). If there are no matches, try a synonym (swoosh -> whoosh, boom -> impact).
2. Pick the best 1 to 3 results from the names and durations, then download them into the project:
   ```bash
   python3 .claude/skills/free-sfx/find_sound.py get 1 3 --out ./sfx
   ```
3. If the user is editing a video, place the sound where it was asked (for example with ffmpeg
   `adelay` + `amix`, or in their editor's timeline), a few frames before the cut so it lands on it.
4. Tell the user the file names you used. Credit is optional; LICENSE-NOTES.md in the repo lists the authors.

To see what exists: `find_sound.py categories [word]`.

## Good starting words

| Need | Search |
|---|---|
| Transition, fast cut | `whoosh --max 1.5`, `swish` |
| Text or logo landing | `impact --max 2`, `hit` |
| Build up before a reveal | `riser` |
| UI, buttons, popups | `click`, `pop`, `ui` |
| Money, rewards | `coin`, `cash` |
| Room or scene bed | `ambience`, `wind`, `city` |
