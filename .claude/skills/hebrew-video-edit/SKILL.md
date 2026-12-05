---
name: hebrew-video-edit
description: Edit Hebrew short-form video (reels, promos, talking head) with code - silence/stutter cuts, Hebrew captions, 9:16 reframe, loudness, re-recorded lines, word-synced effects, b-roll - with draft renders and frame-based QA. Use for any request to cut, caption, mix, add effects to, or render a video.
---

# Hebrew video editing (distilled from eilon.co/claude-video-editing-guide, Dec 2026)

You do not watch video. Every decision is made from a word-timed transcript, every check from frames and measurements.

## Always
1. **Ask first, then show a table, then wait.** Before touching media: which file, what must stay (deliberate pauses, repeats), brand colour/font. Then show the plan as a table (time, words, action, reason). Do not cut, render or spend money before approval.
2. **Transcribe once, word-timed, Hebrew.** whisper large-v3 (`--language he`) or ivrit-ai whisper. Never re-transcribe a cut file to get timings (whisper invents words at joins: "על פיות" for "אלפיות"); compute new times from the original transcript minus what was removed, and save them as JSON beside the video.
3. **Fix timings by loudness.** After silence whisper starts a word 0.1-0.3 s early (up to 0.73 s on the first word). Snap word starts to where the level rises; put every cut point in a dip of the level, rounded to a whole frame.
4. **Draft before full.** Render 15 s of the busiest part at 540x960, 30 fps, with sound. Approve the look on it; every round of fixes stays at draft size; one frame = a snapshot, not a render. Full resolution only at the end.
5. **Check frames, not hopes.** After each render pull a frame at every text entry, effect and cut, plus a strip every 0.1 s around each transition. Look for clipped or wrong-direction text, things over the face, holes and edges in layers, a frame with no caption at a switch. When you report a fix, attach the frame.
6. **Independent critic (when the user allows subagents).** A separate agent that built nothing gets the brief and frames (not your explanations), scores each scene /100 (instruction met on its words, finish, motion, Hebrew text, style, physical logic) with numeric fixes. Iterate to 90+; if still 20+ short after two rounds, stop and bring the gap to the user.

## Cutting (silences, stutters, retakes)
- Delete silences, "אה/אמ", stuck words, sentences said twice (keep the last complete take), sentences abandoned midway. Keep natural self-corrections and deliberate repeats.
- whisper usually drops fillers: also look for gaps in the transcript where there is voice but no word.
- Measure silences from the audio: `silencedetect=n=-35dB:d=0.15`.
- At each join leave 0.1 s of silence total (half each side), ~0.05 s at start/end; ~30 ms fade per join; cut in one ffmpeg pass (trim/atrim per segment, then concat).
- Afterwards no silence > 0.2 s. Suggest a ~12 % zoom at joins where the image jumps.

## Hebrew captions
- Every spoken word, as spoken, with punctuation. Product names in English (iPhone), loanwords in Hebrew (פרומפט). Exact numbers as digits, "אלף" in words ("200 אלף"). No hyphen between two words. Never split words that belong together ("כבל רשת").
- Read every caption as a full sentence and fix sound-alike letters: א/ע, כ/ח, ט/ת, ק/כ, ב/ו, ס/ז, ס/ש, split/merged words, acronyms without gershayim (קמ"ש). Mark words you are unsure of so the user checks them by ear (2 of 9 errors are only catchable by ear).
- Pill style: 1-4 words (mostly 3), max 18 characters, 0.3-1.2 s, closes on punctuation in words 2-4, swaps in one frame with no gap or overlap; 1-4 accent words in the whole video.
- Kinetic style: 1-3 words per group, spring entry (blur→sharp, slight overshoot), strong word weight 900, at most 8 accent words, last word of a group stays >= 0.3 s.
- **Instagram safe zone (1080x1920): text only between x 140 and 940, not above y 250 or below y 1570.**
- HTML pitfalls: never `dir="rtl"` on `<html>` (black render) - set it on the text element; each word its own `<span dir="rtl">` (punctuation lands on the wrong side otherwise); spacing with flex `gap`; load the font with Hebrew text: `document.fonts.load('800 100px Rubik', 'אבג')`; never let a blur go negative.
- Deliver with and without captions, same length, original audio.

## Sound
- Target -14 LUFS integrated, true peak <= -1 dBTP. Always two-pass loudnorm, second pass `linear=true` with the measured values; check it says `linear`. If it says `dynamic`, limit peaks first (`alimiter` at 192 kHz, `level=false` - the default raises everything to 0 dBFS) and repeat. Resample back to 48 kHz.
- SFX: `highpass=f=200` (air, ticks, taps - not thuds), each peak 23-33 dB under the speech median (400 ms windows).
- Music 9-13 dB under speech, ducking 2-4 dB more while speaking (`sidechaincompress` keyed by the voice).
- "A bit quieter/louder" = about 3 dB, measured in short windows against the previous version.
- Replacing one wrong sentence: cut inside the silences around it, trim the new take to 50 ms before / 60 ms after, match noise floor (`afftdn=nr=6` or add room tone), EQ ~80 % of the spectral difference against *that sentence* (100 Hz-10 kHz, max ±6 dB), match level to active speech of the previous 10 s, 40 ms fades, shift everything after by the length difference. Cover the mouth with b-roll if lips are visible.

## Picture
- 16:9 → 9:16: MediaPipe FaceDetector (`mediapipe==0.10.35` in a venv, Tasks API, `blaze_face_short_range.tflite`), highest-score face (hands get detected as faces), fill misses from the nearest frame, ~8 % dead zone, critically damped spring, eyes in the upper third, full-height crop, jump on hard cuts (scene > 0.3). Work from 4K if there is one.
- Punch zoom: at most one word per sentence, 10-15 %, spring ease `p => (1-(1+7*p)*Math.exp(-7*p)) / (1-8*Math.exp(-7))`, centred on the face, resets at the next cut. Long sentence: slow push 2-4 % only. Don't zoom on Screen Studio recordings (already zoomed). Needs ≥15 % more source resolution than output.
- Brand colour push: LUT in the UV hue angle, skin (±12° of measured skin hue, plus a MediaPipe selfie_multiclass skin mask) gets ¼ of the saturation boost capped at 1.2x; near-grey pixels untouched; luma untouched. Show one frame at three strengths with numbers first.
- Effects (3D logos on hands, text behind the body, layer explode, orbiting cards): HyperFrames or Remotion + three.js, every frame a pure function of time (no timers, no runtime randomness), each effect a scene with a time window that hides everything it added when it ends. `npx hyperframes remove-background` is slow (~4 min per 6 s) - cut the segment first. Video textures in three.js need `needsUpdate = true` each frame and `SRGBColorSpace`.
- Transparent overlays: render MOV ProRes 4444, verify `pix_fmt` starts with `yuva` AND composite over solid green to prove it; also ship an MP4 on the brand colour. Panels 85-90 % opaque, no gradient-filled text (renders transparent).

## B-roll
- Never more than 3 s of talking to camera without b-roll (a zoom is not b-roll). Each clip shows exactly what that sentence says; if nothing fits, write "חסר" rather than a near-match. No clip twice. Enter between sentence start and the key word, never > 1.5 s before it.
- AI clips with the user's face (fal.ai / Higgsfield): show model, price and prompts before generating; one generation at a time; `generate_audio: false`; "smiling warmly", never "laughing"; end prompts with "Handheld iPhone footage, realistic, natural light, no cinematic grading. No subtitles. No text. No music."; check 6 frames for face drift and cut before it.
- Screen recordings: OCR every second, regex emails/phones/user strings (also reversed phone numbers in RTL lines), one `delogo` chain with `enable` windows, re-scan the output; Mac Vision OCR does not read Hebrew.

## Facts on screen
A number, part, view count or claim appears only if it is real and checked. Brand logos keep their real colours.

## In this repo
`marketing/promo` is the PRIME promo pipeline: `make-video.sh <work> draft` → approve → `make-video.sh <work>`; `mix.py` does the loudness rules above, `qa.py` the frame/sound checks, captions in `comp.html` respect the safe zone.
