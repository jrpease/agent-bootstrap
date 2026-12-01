#!/usr/bin/env bash
# Is the video-production toolchain ready? One `ok` or `missing` line per item, each
# missing line with its fix. Exit 1 if anything is missing; on success the resolved
# ffmpeg path is the last line. Not `set -e`: every item is reported, not just the first.
# FFMPEG=<path> overrides the ffmpeg-full lookup (a test hook; ffprobe is taken from
# the same directory).
set -uo pipefail

missing=0
ok()   { echo "ok      $*"; }
miss() { echo "missing $1 — $2"; missing=1; }

# 1. Homebrew, which is where ffmpeg-full comes from.
have_brew=0
if command -v brew >/dev/null 2>&1; then ok brew; have_brew=1
else miss brew "install Homebrew: https://brew.sh"; fi

# 2. ffmpeg-full (keg-only, so never the ffmpeg on PATH).
ffmpeg="${FFMPEG:-}"
if [[ -z "$ffmpeg" && $have_brew == 1 ]]; then
  prefix="$(brew --prefix ffmpeg-full 2>/dev/null || true)"
  [[ -n "$prefix" ]] && ffmpeg="$prefix/bin/ffmpeg"
fi
# The version comes through a pipe: a binary that crashes on start (a shared library moved
# under it in a brew upgrade) then reads as empty, without bash reporting the crash.
ver=""
[[ -n "$ffmpeg" && -x "$ffmpeg" ]] && ver="$("$ffmpeg" -hide_banner -version 2>/dev/null | head -1 | awk '{print $3}')"
if [[ -n "$ffmpeg" && -x "$ffmpeg" && -z "$ver" ]]; then
  miss ffmpeg-full "$ffmpeg won't run — brew upgrade ffmpeg-full (or brew reinstall ffmpeg-full)"
  ffmpeg=""
elif [[ -n "$ffmpeg" && -x "$ffmpeg" ]]; then
  ok "ffmpeg $ver"
  ffprobe="$(dirname "$ffmpeg")/ffprobe"
  if [[ -x "$ffprobe" ]]; then ok ffprobe; else miss ffprobe "brew install ffmpeg-full"; fi
else
  miss ffmpeg-full "brew install ffmpeg-full"
  ffmpeg=""
fi

# 3. The filters this skill needs, matched by exact name (a substring would let
#    `bass` or `highpass` pass for `ass`).
filters=vidstabdetect\ vidstabtransform\ ass\ subtitles\ drawtext\ afftdn\ loudnorm
if [[ -n "$ffmpeg" ]]; then
  have="$("$ffmpeg" -hide_banner -filters 2>/dev/null | awk '{print $2}')"
  for f in $filters; do
    if grep -qx "$f" <<<"$have"; then ok "filter $f"; else miss "filter $f" "use ffmpeg-full: brew install ffmpeg-full"; fi
  done
else
  for f in $filters; do miss "filter $f" "needs ffmpeg-full first"; done
fi

# 4. The tools on PATH.
for t in auto-editor parakeet-mlx ffmpeg-normalize uv studio-gen; do
  if command -v "$t" >/dev/null 2>&1; then
    v="$("$t" --version 2>/dev/null | head -1 || true)"
    v="${v#"$t "}"   # some tools repeat their own name
    ok "$t${v:+ $v}"
  else
    case "$t" in
      studio-gen) miss "$t" "./setup.sh studio-gen" ;;
      uv)         miss "$t" "./setup.sh deps" ;;
      *)          miss "$t" "./setup.sh video" ;;
    esac
  fi
done

(( missing )) && exit 1
echo "ffmpeg: $ffmpeg"
