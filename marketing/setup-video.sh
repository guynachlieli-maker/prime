#!/usr/bin/env bash
# Set up the video tool chain for this repo. Safe to run again: it only fetches what is missing.
# About 2-3 minutes on a fresh cloud container, seconds after that.
#
#   1. Hebrew speech-to-text: faster-whisper + ivrit-ai Whisper (setup-hebrew-asr.sh)
#   2. Hebrew fonts: 70 font files from Google Fonts (SIL Open Font License), installed
#      for the user so ffmpeg/libass captions and Chrome (HyperFrames) find them by name
#   3. Face tracking: MediaPipe + its face detector model (tools/face_track.py)
#   4. Voice cleanup: DeepFilterNet's deep-filter binary (tools/clean_voice.sh)
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
cache="$HOME/.cache/prime-video"
mkdir -p "$cache/bin" "$cache/models"

echo "== Hebrew speech-to-text"
bash "$here/setup-hebrew-asr.sh"

echo "== Hebrew fonts"
if [ "$(uname)" = Darwin ]; then fontdir="$HOME/Library/Fonts/prime-hebrew"; else fontdir="$HOME/.local/share/fonts/prime-hebrew"; fi
mkdir -p "$fontdir"
# google/fonts pinned to one commit, so the files never change under us.
base="https://raw.githubusercontent.com/google/fonts/bf1e2201acda91e991bb51400eef56465b7f10e3"
fonts="$(cat <<'LIST'
ofl/alef/Alef-Bold.ttf
ofl/alef/Alef-Regular.ttf
ofl/amaticsc/AmaticSC-Bold.ttf
ofl/amaticsc/AmaticSC-Regular.ttf
ofl/assistant/Assistant[wght].ttf
ofl/bellefair/Bellefair-Regular.ttf
ofl/bonanova/BonaNova-Bold.ttf
ofl/bonanova/BonaNova-Italic.ttf
ofl/bonanova/BonaNova-Regular.ttf
ofl/davidlibre/DavidLibre-Bold.ttf
ofl/davidlibre/DavidLibre-Medium.ttf
ofl/davidlibre/DavidLibre-Regular.ttf
ofl/frankruhllibre/FrankRuhlLibre[wght].ttf
ofl/fredoka/Fredoka[wdth,wght].ttf
ofl/gveretlevin/GveretLevin-Regular.ttf
ofl/handjet/Handjet[ELGR,ELSH,wght].ttf
ofl/heebo/Heebo[wght].ttf
ofl/ibmplexsanshebrew/IBMPlexSansHebrew-Bold.ttf
ofl/ibmplexsanshebrew/IBMPlexSansHebrew-ExtraLight.ttf
ofl/ibmplexsanshebrew/IBMPlexSansHebrew-Light.ttf
ofl/ibmplexsanshebrew/IBMPlexSansHebrew-Medium.ttf
ofl/ibmplexsanshebrew/IBMPlexSansHebrew-Regular.ttf
ofl/ibmplexsanshebrew/IBMPlexSansHebrew-SemiBold.ttf
ofl/ibmplexsanshebrew/IBMPlexSansHebrew-Thin.ttf
ofl/karantina/Karantina-Bold.ttf
ofl/karantina/Karantina-Light.ttf
ofl/karantina/Karantina-Regular.ttf
ofl/miriamlibre/MiriamLibre[wght].ttf
ofl/notorashihebrew/NotoRashiHebrew[wght].ttf
ofl/notosanshebrew/NotoSansHebrew[wdth,wght].ttf
ofl/notoserifhebrew/NotoSerifHebrew[wdth,wght].ttf
ofl/playpensanshebrew/PlaypenSansHebrew[wght].ttf
ofl/secularone/SecularOne-Regular.ttf
ofl/solitreo/Solitreo-Regular.ttf
ofl/suezone/SuezOne-Regular.ttf
ofl/varelaround/VarelaRound-Regular.ttf
ofl/opensans/OpenSans-Italic[wdth,wght].ttf
ofl/opensans/OpenSans[wdth,wght].ttf
ofl/lunasima/Lunasima-Bold.ttf
ofl/lunasima/Lunasima-Regular.ttf
ofl/rubik/Rubik-Italic[wght].ttf
ofl/rubik/Rubik[wght].ttf
ofl/rubik80sfade/Rubik80sFade-Regular.ttf
ofl/rubikbeastly/RubikBeastly-Regular.ttf
ofl/rubikbrokenfax/RubikBrokenFax-Regular.ttf
ofl/rubikbubbles/RubikBubbles-Regular.ttf
ofl/rubikburned/RubikBurned-Regular.ttf
ofl/rubikdirt/RubikDirt-Regular.ttf
ofl/rubikdistressed/RubikDistressed-Regular.ttf
ofl/rubikdoodleshadow/RubikDoodleShadow-Regular.ttf
ofl/rubikdoodletriangles/RubikDoodleTriangles-Regular.ttf
ofl/rubikgemstones/RubikGemstones-Regular.ttf
ofl/rubikglitch/RubikGlitch-Regular.ttf
ofl/rubikglitchpop/RubikGlitchPop-Regular.ttf
ofl/rubikiso/RubikIso-Regular.ttf
ofl/rubiklines/RubikLines-Regular.ttf
ofl/rubikmaps/RubikMaps-Regular.ttf
ofl/rubikmarkerhatch/RubikMarkerHatch-Regular.ttf
ofl/rubikmaze/RubikMaze-Regular.ttf
ofl/rubikmicrobe/RubikMicrobe-Regular.ttf
ofl/rubikmonoone/RubikMonoOne-Regular.ttf
ofl/rubikmoonrocks/RubikMoonrocks-Regular.ttf
ofl/rubikone/RubikOne-Regular.ttf
ofl/rubikpixels/RubikPixels-Regular.ttf
ofl/rubikpuddles/RubikPuddles-Regular.ttf
ofl/rubikscribble/RubikScribble-Regular.ttf
ofl/rubikspraypaint/RubikSprayPaint-Regular.ttf
ofl/rubikstorm/RubikStorm-Regular.ttf
ofl/rubikvinyl/RubikVinyl-Regular.ttf
ofl/rubikwetpaint/RubikWetPaint-Regular.ttf
LIST
)"
missing=0
for f in $fonts; do
  name="$(basename "$f")"
  [ -s "$fontdir/$name" ] && continue
  missing=$((missing + 1))
  url="$base/$(printf '%s' "$f" | sed 's/\[/%5B/g; s/\]/%5D/g')"
  curl -fsSL --retry 3 -o "$fontdir/$name" "$url" &
  [ $((missing % 8)) -eq 0 ] && wait
done
wait
[ -s "$fontdir/OFL-heebo.txt" ] || curl -fsSL -o "$fontdir/OFL-heebo.txt" "$base/ofl/heebo/OFL.txt"
command -v fc-cache >/dev/null && fc-cache -f "$fontdir" >/dev/null
echo "fonts: $(ls "$fontdir" | grep -c '\.ttf$') files in $fontdir (fetched $missing)"

echo "== Face tracking (MediaPipe)"
if [ "$(uname)" = Linux ] && ! ldconfig -p 2>/dev/null | grep -q 'libEGL.so.1'; then
  # MediaPipe loads libEGL even on CPU.
  if [ "$(id -u)" = 0 ] && command -v apt-get >/dev/null; then
    apt-get install -y -q libegl1 libgles2 >/dev/null 2>&1 || { apt-get update -q >/dev/null 2>&1 && apt-get install -y -q libegl1 libgles2 >/dev/null; }
  else
    echo "warning: libEGL.so.1 is missing; install libegl1 for face tracking" >&2
  fi
fi
python3 -c "import mediapipe" 2>/dev/null || python3 -m pip install -q mediapipe
m="$cache/models/blaze_face_short_range.tflite"
[ -s "$m" ] || curl -fsSL -o "$m" "https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/latest/blaze_face_short_range.tflite"
echo "mediapipe $(python3 -c 'import mediapipe; print(mediapipe.__version__)')"

echo "== Voice cleanup (DeepFilterNet)"
df="$cache/bin/deep-filter"
if [ ! -x "$df" ]; then
  case "$(uname -s)-$(uname -m)" in
    Linux-x86_64) asset=x86_64-unknown-linux-musl ;;
    Linux-aarch64) asset=aarch64-unknown-linux-gnu ;;
    Darwin-arm64) asset=aarch64-apple-darwin ;;
    Darwin-x86_64) asset=x86_64-apple-darwin ;;
    *) asset="" ;;
  esac
  if [ -n "$asset" ] && curl -fsSL -o "$df" "https://github.com/Rikorose/DeepFilterNet/releases/download/v0.5.6/deep-filter-0.5.6-$asset"; then
    chmod +x "$df"
  else
    rm -f "$df"; echo "warning: no deep-filter build for this machine; voice cleanup is off" >&2
  fi
fi
[ -x "$df" ] && "$df" --version

echo "== done"
