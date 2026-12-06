#!/usr/bin/env bash
# Check whether nas-media-fetcher is initialized on this machine.
# Never prints cookie or secret contents. Exit 0 if ready, 1 if setup is needed.
set -uo pipefail

CONFIG_ENV="${NAS_MEDIA_CONFIG_ENV:-$HOME/.config/nas-media-fetcher/config.env}"
MISSING=0

ok()   { printf "[OK]      %s\n" "$1"; }
miss() { printf "[MISSING] %s\n" "$1"; MISSING=1; }

if [ -f "$CONFIG_ENV" ]; then
  ok "config.env ($CONFIG_ENV)"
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
else
  miss "config.env ($CONFIG_ENV)"
fi

if [ -n "${MEDIA_CATALOG_URL:-}" ] || [ -n "${MEDIA_CATALOG_SEARCH_URL:-}" ]; then
  ok "MEDIA_CATALOG_URL / MEDIA_CATALOG_SEARCH_URL configured"
else
  miss "MEDIA_CATALOG_URL (or MEDIA_CATALOG_SEARCH_URL) not set in config.env"
fi

if [ -n "${NAS_MEDIA_DIR:-}" ]; then
  if [ -w "$NAS_MEDIA_DIR" ]; then
    ok "NAS_MEDIA_DIR writable directly ($NAS_MEDIA_DIR)"
  elif [ -n "${NAS_DOCKER_UID_GID:-}" ] && command -v docker >/dev/null 2>&1; then
    ok "NAS_MEDIA_DIR via Docker UID:GID=$NAS_DOCKER_UID_GID ($NAS_MEDIA_DIR)"
  else
    miss "NAS_MEDIA_DIR not writable by current user ($NAS_MEDIA_DIR) and NAS_DOCKER_UID_GID/docker not configured"
  fi
else
  miss "NAS_MEDIA_DIR not set in config.env"
fi

if python3 -c "import requests" >/dev/null 2>&1; then
  ok "python3 requests module"
else
  miss "python3 requests module (install: python3 -m pip install requests)"
fi

COOKIE_FILE="${BAIDU_COOKIE_FILE:-$HOME/.config/nas-media-fetcher/baidu_cookie}"
if [ -s "$COOKIE_FILE" ]; then
  ok "Baidu cookie file ($COOKIE_FILE)"
else
  miss "Baidu cookie file ($COOKIE_FILE)"
fi

BAIDUPCS_BIN="${BAIDUPCS_BIN:-$(command -v BaiduPCS-Go || echo "$HOME/.local/bin/BaiduPCS-Go")}"
if [ -x "$BAIDUPCS_BIN" ]; then
  ok "BaiduPCS-Go binary ($BAIDUPCS_BIN)"
else
  miss "BaiduPCS-Go binary ($BAIDUPCS_BIN)"
fi

PCS_CFG_DIR="${BAIDUPCS_CONFIG_DIR:-$HOME/.config/nas-media-fetcher/pcs-config}"
if [ -s "$PCS_CFG_DIR/pcs_config.json" ]; then
  ok "BaiduPCS-Go config ($PCS_CFG_DIR/pcs_config.json)"
else
  miss "BaiduPCS-Go login config ($PCS_CFG_DIR/pcs_config.json)"
fi

exit "$MISSING"
