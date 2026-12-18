#!/usr/bin/env bash
# Remove background noise (hum, fan, street, room) from speech with DeepFilterNet,
# keeping the picture untouched. Works on a video or an audio file.
#
#   marketing/tools/clean_voice.sh talk.mp4                # -> talk.clean.mp4
#   marketing/tools/clean_voice.sh talk.mp4 out.mp4 24     # limit reduction to 24 dB
#
# The third argument caps how much noise is removed (dB, default 30). Full removal
# (100) can sound processed; 20-30 keeps a little room tone and sounds natural.
# The deep-filter binary comes from marketing/setup-video.sh.
set -euo pipefail
in="${1:?usage: clean_voice.sh <video-or-audio> [output] [atten-db]}"
out="${2:-${in%.*}.clean.${in##*.}}"
atten="${3:-30}"
bin="$HOME/.cache/prime-video/bin/deep-filter"
[ -x "$bin" ] || { echo "deep-filter missing: run marketing/setup-video.sh" >&2; exit 1; }

tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
ffmpeg -v error -y -i "$in" -vn -ac 1 -ar 48000 -c:a pcm_s16le "$tmp/voice.wav"
"$bin" --compensate-delay --atten-lim-db "$atten" -o "$tmp/out" "$tmp/voice.wav" >/dev/null 2>&1

case "${out##*.}" in wav|mp3|m4a|aac|flac|ogg) audio_only=1 ;; *) audio_only=0 ;; esac
if [ "$audio_only" = 0 ] && ffprobe -v error -select_streams v:0 -show_entries stream=codec_type -of csv=p=0 "$in" | grep -q video; then
  ffmpeg -v error -y -i "$in" -i "$tmp/out/voice.wav" -map 0:v -map 1:a -c:v copy \
    -c:a aac -b:a 192k -shortest -movflags +faststart "$out"
else
  ffmpeg -v error -y -i "$tmp/out/voice.wav" "$out"
fi
echo "clean voice -> $out"
