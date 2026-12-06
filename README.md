# nas-media-fetcher

An Agent Skill (compatible with Antigravity / Claude Code / Codex) for searching, inspecting, transferring, downloading, and organizing movies & TV series from Baidu Netdisk directly into a home NAS media library (e.g. fnOS / Jellyfin / Emby / Plex).

## Workflow

1. **Find share link** — From a user-provided Baidu Netdisk share URL or the user's open media catalog tab.
2. **Inspect share contents via CLI** — Recursively list files, folders, episode counts, and sizes using `scripts/pan.py ls-share` (no browser required).
3. **Confirm with user** — Present clean quality tiers & file sizes before saving anything.
4. **Transfer to Baidu Netdisk** — Save only the chosen `fs_id`(s) or folder to your configured Baidu Netdisk directory via `scripts/pan.py save-share`.
5. **High-speed VIP download & organize** — Download directly to your NAS media directory via `BaiduPCS-Go` (`scripts/download-to-nas.sh`) and rename/organize into standard `Title (Year)/Title (Year) - Spec.ext` folders for automatic media scraping.

## Quick Setup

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
3. Configure environment variables (or `.env`):
   ```bash
   export NAS_MEDIA_DIR="/path/to/your/nas/movies"
   export BAIDU_SAVE_DIR="/media"
   ```

## Installing as an Agent Skill

Copy `skills/nas-media-fetcher` into your workspace `.agents/skills/` or global `~/.gemini/config/skills/` directory.
