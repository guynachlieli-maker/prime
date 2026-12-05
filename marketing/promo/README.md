# PRIME promo video (Hebrew, 9:16, ~51 s)

Everything here is reproducible; no stock footage or licensed music.

1. `node marketing/capture.cjs <work>/screens` captures the app screens (dark theme, 3x) from `vite preview` on :4173.
2. `script.json` holds the narration (10 lines): `text` is shown in the captions, `say` is what the narrator reads (brand name in Latin letters, vowel marks only where a word was misread). `tts.py <work>` voices it with Microsoft's neural voice he-IL-AvriNeural (needs network access to speech.platform.bing.com) and records word timings.
3. `layout.py <work>` trims each line, deepens the voice slightly (pitch 0.95, warmth EQ, compression), places the lines on the timeline and writes `timeline.json` + `voice.wav`.
4. `comp.html` is the motion design: a deterministic `render(t)` (3D phones, kinetic type, transitions, particles, grain, word-synced captions). `render.cjs <work> 30` renders every frame with Playwright.
5. `score.py <work>` synthesizes the original score and sound design (`music.wav`, `sfx.wav`).
6. `mix.py <work>` mixes voice, ducked music (11 dB under speech) and SFX (highpassed at 200 Hz, peaks 23 dB under speech) to -14 LUFS / -1 dBTP with a two-pass linear loudnorm, then measures the result and fails if it is off.
   `make-video.sh <work> draft` renders the busiest 15 s at 540x960 with sound (`draft.mp4`): approve the look there, keep fix rounds at draft size, and run `make-video.sh <work>` for the full render only at the end.
   `qa.py <work>` (run by the full build) writes `qa/moments.jpg` (a frame at every caption change and scene start), `qa/strip-*.jpg` (a frame every 0.1 s around every scene change) and `qa/report.json` (black frames, freezes, loudness). Look at the sheets.
   Captions stay in the Instagram safe zone (x 140-940, above y 1570) and are at most 18 characters.

Voice licensing note: the free Edge read-aloud endpoint is meant for personal use. For paid ads, re-voice the same script with Azure Speech (same voice, commercial licence) or a human narrator; the timeline adapts automatically.

7. `asr.py <work>` transcribes every narration line with Whisper and prints it next to the script, so pronunciation is checked automatically; `cand.py` tries spelling variants for a problem word.
