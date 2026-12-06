---
name: nas-media-fetcher
description: >-
  Search, inspect, transfer, download, and organize movies or TV series from
  Baidu Netdisk directly into a NAS media library via CLI (pan.py + BaiduPCS-Go).
  Use when the user asks to find a movie/drama, inspect a Baidu Netdisk share,
  save it to their Baidu Netdisk, and download/organize it onto their NAS.
---

# NAS Media Fetcher (Baidu Netdisk CLI → NAS)

Use this skill to run an end-to-end, browser-minimal media acquisition workflow:
inspect Baidu Netdisk share links via CLI, confirm the exact files with the user,
transfer to the user's Baidu Netdisk, download at VIP speed with `BaiduPCS-Go`,
and organize files into a scraper-friendly NAS directory structure.

## Configuration

Read runtime settings from environment variables (never hardcode or print cookies):

- `BAIDU_COOKIE_FILE`: Path to file containing the user's Baidu Netdisk Cookie (`BDUSS` + `STOKEN`). Default: `~/.config/nas-media-fetcher/baidu_cookie` (fallback: `./.baidu_cookie`).
- `BAIDU_SAVE_DIR`: Target directory in Baidu Netdisk for transfers. Default: `/media`.
- `NAS_MEDIA_DIR`: Target local directory on the NAS (e.g. `/vol1/1000/影视/影视`).
- `BAIDUPCS_BIN`: Path to `BaiduPCS-Go` binary (default: `BaiduPCS-Go` on `PATH` or `~/.local/bin/BaiduPCS-Go`).
- `BAIDUPCS_CONFIG_DIR`: Config directory for `BaiduPCS-Go` (default: `~/.config/nas-media-fetcher/pcs-config`).
- `NAS_DOCKER_UID_GID` (optional): If the agent user lacks direct write permission to `NAS_MEDIA_DIR` but has Docker access, set e.g. `1000:1001` so [download-to-nas.sh](./scripts/download-to-nas.sh) writes with the NAS owner's UID/GID.

## Procedure

### 1. Locate Candidate Baidu Netdisk Share Links
- If the user already gave a `pan.baidu.com/s/...` link (with optional `pwd`), use it directly.
- Otherwise, if the user has a logged-in media catalog open in the browser, open a temporary background tab to search the requested title, extract candidate `pan.baidu.com` share URLs (preferring distinct quality tiers: 1080P, 4K HDR/WEB-DL, 4K UHD REMUX), and close the temporary tab immediately.

### 2. Inspect Share Contents via CLI (Before Saving)
Run [pan.py](./scripts/pan.py) to list files inside the top 2–3 candidate shares without opening a browser:

```bash
python3 ./scripts/pan.py ls-share "<share_url>" "<pwd>" --depth 3
```

Present a concise summary to the user showing:
- Quality tier / audio / subtitles
- Exact filenames, episode count (for TV series), and file sizes
- Ask the user to confirm which file(s) or folder to transfer and download.

### 3. Transfer Confirmed Files to Baidu Netdisk
Once confirmed, transfer only the selected `fs_id`(s) (or whole share) to `BAIDU_SAVE_DIR`:

```bash
python3 ./scripts/pan.py save-share "<share_url>" "${BAIDU_SAVE_DIR:-/media}" "<pwd>" --fs-ids "<fs_id_list>"
```

### 4. Download Directly to the NAS
Run [download-to-nas.sh](./scripts/download-to-nas.sh) with the transferred remote path:

```bash
./scripts/download-to-nas.sh "/media/<transferred_file_or_dir>"
```

Wait for the download to complete and report total time, size, and average speed.

### 5. Organize and Rename to Match Existing NAS Conventions
Before moving/renaming, inspect the existing top-level folders in `NAS_MEDIA_DIR` and match its exact convention:
- **Movies**: `<Title> (<Year>)/<Title> (<Year>) - <Quality/Spec>.<ext>`
  - Example: `沙丘2 (2024)/沙丘2 (2024) - BD1080p.国英双语.中英硬字幕.mp4`
- **TV Series**: `<Title> (<Year>)/Season 01/<Title> - S01E01.<ext>` (or preserve clean episode numbering matching existing series folders).
- Replace obfuscated share names (e.g. `沙Q2`) with the canonical title so media scrapers (fnOS 飞牛影视 / Jellyfin / Emby / Plex) match automatically.

## Validation Checklist
- Confirm `pan.py ls /` succeeds before attempting transfers (if `errno != 0`, the Cookie expired — ask the user for a fresh Cookie via a private secret prompt, never in plain chat).
- Confirm the final file exists at the standardized path in `NAS_MEDIA_DIR` with the expected file size.
