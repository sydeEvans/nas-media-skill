#!/usr/bin/env bash
# Download a file or directory from Baidu Netdisk directly into NAS_MEDIA_DIR.
# Usage: NAS_MEDIA_DIR=/path/to/media ./download-to-nas.sh "/media/Movie"
set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Usage: $0 <baidu_remote_path>" >&2
  exit 1
fi

REMOTE_PATH="$1"
NAS_MEDIA_DIR="${NAS_MEDIA_DIR:?Set NAS_MEDIA_DIR to your local NAS media folder}"
BAIDUPCS_BIN="${BAIDUPCS_BIN:-$(command -v BaiduPCS-Go || echo "$HOME/.local/bin/BaiduPCS-Go")}"
BAIDUPCS_CONFIG_DIR="${BAIDUPCS_CONFIG_DIR:-$HOME/.config/nas-media-fetcher/pcs-config}"
PARALLEL="${BAIDUPCS_PARALLEL:-8}"

if [ -n "${NAS_DOCKER_UID_GID:-}" ]; then
  DOCKER_IMAGE="${NAS_DOCKER_IMAGE:-node:22-bookworm-slim}"
  exec docker run --rm \
    --network host \
    -u "$NAS_DOCKER_UID_GID" \
    -e BAIDUPCS_GO_CONFIG_DIR=/pcs-config \
    -v "$BAIDUPCS_BIN:/usr/local/bin/BaiduPCS-Go:ro" \
    -v "$BAIDUPCS_CONFIG_DIR:/pcs-config" \
    -v "$NAS_MEDIA_DIR:/downloads" \
    "$DOCKER_IMAGE" \
    BaiduPCS-Go d "$REMOTE_PATH" --saveto /downloads -p "$PARALLEL" --retry 5
else
  BAIDUPCS_GO_CONFIG_DIR="$BAIDUPCS_CONFIG_DIR" \
    exec "$BAIDUPCS_BIN" d "$REMOTE_PATH" --saveto "$NAS_MEDIA_DIR" -p "$PARALLEL" --retry 5
fi
