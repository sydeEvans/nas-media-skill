# nas-media-fetcher

An Agent Skill (compatible with Antigravity / Claude Code / Codex) for searching a media catalog for Baidu Netdisk share links, inspecting share contents via CLI, transferring chosen files, downloading at VIP speed, and organizing them into a home NAS media library (e.g. fnOS / Jellyfin / Emby / Plex).

## Workflow

0. **Guided First-Time Setup** — Runs `scripts/check-env.sh` automatically; if dependencies, `config.env`, or Baidu Netdisk credentials are missing, the agent guides you step-by-step through initialization.
1. **Search Media Catalog** — Open the configured media catalog (`MEDIA_CATALOG_SEARCH_URL` / `MEDIA_CATALOG_URL`) in a temporary background tab to grab fresh `pan.baidu.com` share links, then close the tab immediately.
2. **Inspect Share Contents via CLI** — Recursively list files, folders, episode counts, and sizes using `scripts/pan.py ls-share` (no browser required).
3. **Confirm with User** — Present clean quality tiers & file sizes before saving anything.
4. **Transfer to Baidu Netdisk** — Save only the chosen `fs_id`(s) or folder to your configured Baidu Netdisk directory via `scripts/pan.py save-share`.
5. **High-Speed VIP Download & Organize** — Download directly to your NAS media directory via `BaiduPCS-Go` (`scripts/download-to-nas.sh`) and rename/organize into standard `Title (Year)/Title (Year) - Spec.ext` folders for automatic media scraping.

## Manual Quick Setup (Optional)

You can let the agent guide you automatically on first use, or set it up manually:

1. Install dependencies:
   ```bash
   python3 -m pip install requests
   # Install qjfoidnh/BaiduPCS-Go (v4.0+) into ~/.local/bin/BaiduPCS-Go
   ```
2. Save your Baidu Netdisk Cookie (containing `BDUSS=` and `STOKEN=`) to `~/.config/nas-media-fetcher/baidu_cookie` (`chmod 600`), and log in `BaiduPCS-Go`:
   ```bash
   BAIDUPCS_GO_CONFIG_DIR=~/.config/nas-media-fetcher/pcs-config \
     BaiduPCS-Go login -cookies="$(cat ~/.config/nas-media-fetcher/baidu_cookie)"
   ```
3. Copy [`config.env.example`](./config.env.example) to `~/.config/nas-media-fetcher/config.env` and fill in your `MEDIA_CATALOG_URL`, `MEDIA_CATALOG_SEARCH_URL`, `NAS_MEDIA_DIR`, and optional `NAS_DOCKER_UID_GID`.
4. Verify everything is ready:
   ```bash
   ./skills/nas-media-fetcher/scripts/check-env.sh
   ```

## Installing as an Agent Skill

Copy `skills/nas-media-fetcher` into your workspace `.agents/skills/` or global `~/.gemini/config/skills/` directory.
