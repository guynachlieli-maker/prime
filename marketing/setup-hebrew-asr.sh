#!/usr/bin/env bash
# Hebrew speech-to-text for video work: faster-whisper with ivrit-ai's
# whisper-large-v3-turbo model (CTranslate2 build, about 1.6 GB).
# ffmpeg-skill picks the model up from FFMPEG_SKILL_ASR_MODEL in .claude/settings.json.
# Safe to run again: it only fetches what is missing. About 1-2 minutes on a fresh container.
set -euo pipefail

# PyAV 19 dropped the metadata_errors argument that faster-whisper 1.2 passes to av.open().
python3 -m pip install -q faster-whisper 'av<19'

# Plain HTTPS download: the Xet protocol uses a host the cloud network does not allow.
HF_HUB_DISABLE_XET=1 python3 -I -c "
from huggingface_hub import snapshot_download
print(snapshot_download('ivrit-ai/whisper-large-v3-turbo-ct2'))
"
