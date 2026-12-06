#!/usr/bin/env bash
# Download a file or directory from Baidu Netdisk directly into NAS_MEDIA_DIR.
# Automatically loads ~/.config/nas-media-fetcher/config.env if present.
# Usage: ./download-to-nas.sh "/media/Movie"
set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Usage: $0 <baidu_remote_path>" >&2
  exit 1
fi

CONFIG_ENV="${NAS_MEDIA_CONFIG_ENV:-$HOME/.config/nas-media-fetcher/config.env}"
if [ -f "$CONFIG_ENV" ]; then
  while IFS='=' read -r key val; do
    [[ -z "$key" || "$key" =~ ^[[:space:]]*# ]] && continue
    key="${key#export }"
    key="$(printf '%s' "$key" | xargs)"
    val="$(printf '%s' "$val" | sed -E 's/^[[:space:]]+//; s/[[:space:]]+$//; s/^"(.*)"$/\1/; s/^'\''(.*)'\''$/\1/')"
    val="${val/#\~/$HOME}"
    val="${val//\$HOME/$HOME}"
    if [ -z "${!key+x}" ]; then
      export "$key=$val"
    fi
  done < "$CONFIG_ENV"
fi

REMOTE_PATH="$1"
NAS_MEDIA_DIR="${NAS_MEDIA_DIR:?Set NAS_MEDIA_DIR in environment or $CONFIG_ENV}"
BAIDUPCS_BIN="${BAIDUPCS_BIN:-$(command -v BaiduPCS-Go || echo "$HOME/.local/bin/BaiduPCS-Go")}"
BAIDUPCS_CONFIG_DIR="${BAIDUPCS_CONFIG_DIR:-$HOME/.config/nas-media-fetcher/pcs-config}"
PARALLEL="${BAIDUPCS_PARALLEL:-8}"

BAIDUPCS_BIN_REAL="$(readlink -f "$BAIDUPCS_BIN")"
BAIDUPCS_CONFIG_REAL="$(readlink -f "$BAIDUPCS_CONFIG_DIR")"

if [ -n "${NAS_DOCKER_UID_GID:-}" ]; then
  DOCKER_IMAGE="${NAS_DOCKER_IMAGE:-node:22-bookworm-slim}"
  exec docker run --rm \
    --network host \
    -u "$NAS_DOCKER_UID_GID" \
    -e BAIDUPCS_GO_CONFIG_DIR=/pcs-config \
    -v "$BAIDUPCS_BIN_REAL:/usr/local/bin/BaiduPCS-Go:ro" \
    -v "$BAIDUPCS_CONFIG_REAL:/pcs-config" \
    -v "$NAS_MEDIA_DIR:/downloads" \
    "$DOCKER_IMAGE" \
    BaiduPCS-Go d "$REMOTE_PATH" --saveto /downloads -p "$PARALLEL" --retry 5
else
  BAIDUPCS_GO_CONFIG_DIR="$BAIDUPCS_CONFIG_REAL" \
    exec "$BAIDUPCS_BIN_REAL" d "$REMOTE_PATH" --saveto "$NAS_MEDIA_DIR" -p "$PARALLEL" --retry 5
fi
