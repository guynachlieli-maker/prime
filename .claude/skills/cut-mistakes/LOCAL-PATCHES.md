# Local changes (short-form-edit, cut-silences, cut-mistakes)

From github.com/nateherkai/herk-edit-kit (MIT), adapted for Hebrew and this repo:

- Transcription: `marketing/tools/transcribe_words.py` (local ivrit-ai Whisper)
  replaces the kit's ElevenLabs transcriber; same `{ words: [{text,start,end}] }` shape.
- `cut-mistakes/scripts/find-cut-candidates.mjs`: Unicode letters (the original kept
  only a-z, so Hebrew words vanished), Hebrew stop words and fillers, and a sentence
  end starts a new segment from 1.5 s (was 7.5 s) so quick retakes in reels are found.
- `cut-silences.mjs`, `apply-cuts.mjs`: use `-filter_complex_script` on FFmpeg 6
  (`-/filter_complex` needs FFmpeg 7+).
- `build-edl-review.mjs` moved into `cut-mistakes/scripts/`; the kit's docs that
  short-form-edit reads are in `short-form-edit/references/kit/`.
