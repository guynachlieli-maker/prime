---
name: prime-video-studio
description: "GATEWAY: load FIRST for any video job in this repo: an Instagram reel, a promo or ad, editing raw footage, a motion graphic, captions, a Hebrew video. Runs the one-command setup, holds the house quality bar (no generic videos), routes each part of the job to the right installed skill or tool, and lists the Hebrew fonts, sound effects and local tools available. Read before hyperframes, motionmaxxing, short-form-edit or ffmpeg-skill."
---

# Prime video studio

The goal is work that looks directed, not generated: one clear idea per video, a
world built for it, timing that feels designed, sound on every cut. The installed
skills supply the craft; this file says which to use and what standard to hold.

## 1. Set up (first video task of each session)

```bash
bash marketing/setup-video.sh   # ~10 s when cached, 2-3 min on a fresh container
```

It installs Hebrew speech-to-text (ivrit-ai Whisper), 52 Hebrew font families,
MediaPipe face tracking and DeepFilterNet voice cleanup. Everything is local and free.

## 2. Before building anything

1. Ask what the input is and what it is for; propose the idea and a beat plan
   (time, words, action, reason) and wait for approval before cutting, rendering
   or anything paid.
2. Find the idea only this brand or story could own (`motionmaxxing` step 1-3),
   then storyboard. Generic = the same film could be made about any app.
3. Draft 15 s at 540x960 first; check stills/contact sheets (frames are all you
   can see), then build the rest.
4. Review each scene as a stranger would: score it out of 100 and keep fixing
   until every scene passes 90. Use motionmaxxing's `look.py` / `lint.mjs` gates
   and `hyperframes check`.

## 3. Route the work

| Job | Use |
|---|---|
| Raw talking-head footage to a reel | `short-form-edit` (master), which runs `cut-silences` then `cut-mistakes` |
| Hebrew transcript with word timings | `python3 marketing/tools/transcribe_words.py <video>` (verbatim: keeps retakes for cut-mistakes) |
| Promo, ad, launch film, motion graphic from scratch | `motionmaxxing` (direction + seek-safe runtime), or `hyperframes` |
| Any HyperFrames composition | `motion-doctrine` first, then `cut-the-curve` (seams), `seam-craft` (master timeline) |
| Taste: how it should move, what to animate, pacing | `motion-art-direction`, `animation-principles` |
| Captions | `hyperframes` captions + `captions-overlay`; quick burned-in SRT: `ffmpeg-skill` |
| Match a reference reel's look | `reverse-any-video`, `style-sampling` |
| Ready-made blocks and components | `hyperframes-registry` |
| Sound effects (CC0, commercial use OK) | `free-sfx` |
| Music, voice-over, background removal, colour grades and looks | `media-use` |
| Cut, join, loudness, export, probe, any FFmpeg job | `ffmpeg-skill` |
| 16:9 footage to 9:16 following the face; face position for text and punch-ins | `python3 marketing/tools/face_track.py <video> [--reframe out.mp4]` |
| Noisy voice (fan, street, hum) | `bash marketing/tools/clean_voice.sh <video> [out] [dB, default 30]` |

## 4. Hebrew type

Fonts are installed by family name: use them in CSS (`font-family: "Secular One"`)
and in ffmpeg/libass captions with no @font-face. Look at
`references/hebrew-fonts.png` (every family set in Hebrew) before choosing. At
most two families per video.

- Hooks, captions, UI: Heebo 800-900, Rubik 700-900, Assistant 800, Noto Sans Hebrew, IBM Plex Sans Hebrew
- Display punch: Secular One, Suez One, Karantina (tall condensed), Rubik Mono One
- Premium or editorial: Frank Ruhl Libre, David Libre, Bona Nova, Bellefair, Noto Serif Hebrew
- Friendly, rounded: Varela Round, Fredoka, Lunasima
- Handwritten, personal: Gveret Levin, Amatic SC, Playpen Sans Hebrew; Solitreo (decorative script)
- Texture effects, one word at a time and never body text: Rubik Glitch, Wet Paint,
  Spray Paint, Dirt, Burned, Bubbles, Moonrocks, Vinyl, Marker Hatch, Scribble,
  Doodle Shadow, Iso, Puddles, Beastly, Pixels, 80s Fade, Storm, Handjet (pixel)

Never put `dir="rtl"` on the `<html>` tag; set direction on the text elements.

## 5. House standards

Style:
- Hook in the first 3 seconds that makes someone need the ending.
- Fast, sharp cuts: remove dead air, stutters and fillers ("אה", "אמ"), but leave
  room for the story to land.
- Designed text-only cards for context and punchlines; photos burst in one after
  another, collage-style, never as a slideshow; video carries the story.
- A clear before/after arc without writing "before/after". Story order, not
  shooting order.
- Young, polished, motion graphics and sound effects throughout.
- No more than 3 s of talking head without a visual; B-roll must match the sentence.

Spec:
- 1080x1920, H.264 yuv420p, 30 fps.
- Instagram safe zone x 140-940, y 250-1570.
- Captions: 1-4 words, at most 18 characters; accent colour used sparingly.
  Check sound-alike Hebrew letters.
- Cuts: keep the last complete take, about 0.1 s of silence per join, 30 ms fades.
  Transcribe once; never re-transcribe a cut file.
- Loudness: -14 LUFS, true peak -1 (two-pass loudnorm). Sound effects highpassed
  at 200 Hz and 23-33 dB under speech; music 9-13 dB under speech and ducked.

## 6. Limits to say out loud

- No GPU here: no AI upscaling, frame interpolation or local video generation.
  Generated clips need a paid service; show the price and ask first.
- Voice-over: motionmaxxing's voice and music need an ElevenLabs key (none is set).
  Hebrew TTS that works here: edge-tts `he-IL-AvriNeural` / `he-IL-HilaNeural`
  through the proxy (see `marketing/promo/tts_one.py`).
- No free music library is installed: ask for the track, or use `media-use`.
- Claude judges by stills and contact sheets, not by watching playback: always
  render stills at the seams and the hero moment.
