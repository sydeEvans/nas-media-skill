---
name: nas-media-fetcher
description: >-
  Search a configured media catalog for Baidu Netdisk share links, inspect
  share contents via CLI (pan.py), transfer chosen files to Baidu Netdisk,
  download at VIP speed with BaiduPCS-Go, and organize them into a NAS media
  library. Use whenever the user asks to search, find, or download a movie, TV
  series, or variety show to their NAS.
---

# NAS Media Fetcher (Media Catalog → Baidu Netdisk CLI → NAS)

Use this skill to run an end-to-end media acquisition workflow:
1. Find fresh `pan.baidu.com` share links from the user's configured media catalog.
2. Inspect share contents via CLI (`pan.py`) and confirm exact files with the user.
3. Transfer only the chosen file(s)/folder to the user's Baidu Netdisk.
4. Download at VIP speed directly into the NAS media folder via `BaiduPCS-Go`.
5. Rename and organize files to match the NAS media scraper convention.

## Step 0: Load Local Configuration

**Always read `~/.config/nas-media-fetcher/config.env` first** (if it exists) before taking any action. Never print cookie contents.

Key settings (can also be overridden via environment variables):
- `MEDIA_CATALOG_URL`: The user's media catalog homepage (already logged in under the `default` browser profile).
- `MEDIA_CATALOG_SEARCH_URL`: Direct search URL template with `{query}` placeholder (e.g. `https://<host>/search?q={query}&type=5&mode=1`) that lands directly on netdisk share results.
- `BAIDU_COOKIE_FILE`: Path to Baidu Netdisk Cookie file (`BDUSS` + `STOKEN`). Default: `~/.config/nas-media-fetcher/baidu_cookie`.
- `BAIDU_SAVE_DIR`: Target directory in Baidu Netdisk. Default: `/media`.
- `NAS_MEDIA_DIR`: Local NAS media directory.
- `BAIDUPCS_BIN`: Path to `BaiduPCS-Go` (default: `BaiduPCS-Go` on `PATH` or `~/.local/bin/BaiduPCS-Go`).
- `BAIDUPCS_CONFIG_DIR`: Config dir for `BaiduPCS-Go` (default: `~/.config/nas-media-fetcher/pcs-config`).
- `NAS_DOCKER_UID_GID` (optional): UID:GID (e.g. `1000:1001`) when writing to `NAS_MEDIA_DIR` requires Docker owner mapping.

## Procedure

### 1. Search the Media Catalog for Baidu Netdisk Share Links
- **If the user already provided a `pan.baidu.com/s/...` link**, skip directly to Step 2.
- **Otherwise, go directly to the configured media catalog** — do **NOT** start by listing the user's own Baidu Netdisk (`pan.py ls /`) or searching public web engines (which mostly return expired share links).
- Open a temporary background browser tab (`open=false, profileId="default", reuseExistingTab=false`):
  - If `MEDIA_CATALOG_SEARCH_URL` is set, replace `{query}` with the URL-encoded title and open that URL directly.
  - Otherwise, open `MEDIA_CATALOG_URL`, search the title in the search box, and switch to the netdisk (`网盘`) tab.
- Extract candidate `pan.baidu.com/s/...` links (URL + `pwd` + title/description text) from the rendered page DOM (e.g. `document.querySelectorAll('a[href*="pan.baidu.com"]')`), preferring recent posts across distinct quality tiers (1080P, 4K HDR/WEB-DL, 4K UHD REMUX).
- **Immediately close the temporary browser tab** once the candidate links are extracted.
- If `MEDIA_CATALOG_URL` is not configured and no catalog tab is open, ask the user for their media catalog URL or a Baidu Netdisk share link.

### 2. Inspect Share Contents via CLI (Before Saving)
Run [pan.py](./scripts/pan.py) on the top 2–4 candidate shares to verify they are alive and list exact files (no browser needed):

```bash
python3 ./scripts/pan.py ls-share "<share_url>" "<pwd>" --depth 3
```

*(If `pwd` is already in `?pwd=xxxx`, you can omit the `<pwd>` argument.)*

Present a concise summary to the user:
- Quality tier / resolution / audio / subtitles
- Exact filenames, episode/season coverage (for TV series/variety shows), and file sizes
- Ask the user to confirm which file(s) or folder to transfer and download.

### 3. Transfer Confirmed Files to Baidu Netdisk
Once the user confirms, save only the selected `fs_id`(s) (or whole share) to `BAIDU_SAVE_DIR`:

```bash
python3 ./scripts/pan.py save-share "<share_url>" "${BAIDU_SAVE_DIR:-/media}" "<pwd>" --fs-ids "<fs_id_list>"
```

### 4. Download Directly to the NAS
Run [download-to-nas.sh](./scripts/download-to-nas.sh) with the transferred remote path (it automatically loads `~/.config/nas-media-fetcher/config.env`):

```bash
./scripts/download-to-nas.sh "/media/<transferred_file_or_dir>"
```

Wait for completion and report total time, size, and average speed.

### 5. Organize and Rename to Match Existing NAS Conventions
Inspect existing top-level folders in `NAS_MEDIA_DIR` and match its exact convention:
- **Movies**: `<Title> (<Year>)/<Title> (<Year>) - <Quality/Spec>.<ext>`
  - Example: `沙丘2 (2024)/沙丘2 (2024) - BD1080p.国英双语.中英硬字幕.mp4`
- **TV Series / Variety Shows**: `<Title> (<Year>)/Season 01/<Title> - S01E01.<ext>` (or match existing series folder layout).
- Replace obfuscated share names (e.g. `沙Q2`) with the canonical title so media scrapers (fnOS 飞牛影视 / Jellyfin / Emby / Plex) match automatically.

## Troubleshooting
- `errno=-21` on `ls-share`: Share link expired or deleted — skip and try the next candidate from Step 1.
- `errno=-9` on `ls-share`: Extraction code (`pwd`) missing or incorrect.
- `errno=-6` on `ls` / `save-share`: Baidu Cookie expired — ask the user for a fresh Cookie via a private secret prompt (never in plain chat).
