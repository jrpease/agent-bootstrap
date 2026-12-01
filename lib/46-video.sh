#!/usr/bin/env bash
# desc: Install the video-production toolchain (ffmpeg-full, Auto-Editor, parakeet-mlx, ffmpeg-normalize)
source "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/lib/common.sh"

log "Installing the video-production toolchain"

if ! have_cmd brew; then err "brew missing — run ./setup.sh deps first"; exit 1; fi
if ! have_cmd uv;   then err "uv missing — run ./setup.sh deps first"; exit 1; fi

# ffmpeg-full is keg-only: it never replaces the ffmpeg on PATH, which studio-gen keeps using.
for f in ffmpeg-full auto-editor; do
  if brew list --formula "$f" >/dev/null 2>&1; then skip "$f already installed"
  else brew install "$f" && ok "$f installed"; fi
done

# Installing auto-editor upgrades the plain ffmpeg and its shared libraries, which can
# leave an older ffmpeg-full unable to start (seen 2026-11-30: ggml moved under 8.1.2).
# Keep ffmpeg-full current so it links against the same libraries.
if [[ -n "$(brew outdated --formula ffmpeg-full 2>/dev/null)" ]]; then
  brew upgrade ffmpeg-full && ok "ffmpeg-full upgraded"
fi

# `uv tool install` takes one package per call.
for t in parakeet-mlx ffmpeg-normalize; do
  if have_cmd "$t"; then skip "$t already installed"
  else uv tool install "$t" && ok "$t installed"; fi
done

check="$DOTFILES/shared/skills/video-production/reference/check.sh"
if "$check"; then ok "video toolchain ready"
else warn "video toolchain incomplete — see the missing lines above"; fi
