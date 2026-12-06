---
name: nas-media-fetcher
description: >-
  Search a configured media catalog for Baidu Netdisk share links, inspect
  share contents via CLI (pan.py), transfer chosen files to Baidu Netdisk,
  download at VIP speed with BaiduPCS-Go, and organize them into a NAS media
  library. Includes guided first-time initialization. Use whenever the user asks
  to search, find, download, or set up NAS media fetching.
---

# NAS Media Fetcher (Media Catalog → Baidu Netdisk CLI → NAS)

Use this skill to run an end-to-end media acquisition workflow:
0. Check local initialization (`check-env.sh`); if anything is missing, guide the user through first-time setup.
1. Find fresh `pan.baidu.com` share links from the user's configured media catalog.
2. Inspect share contents via CLI (`pan.py`) and confirm exact files with the user.
3. Transfer only the chosen file(s)/folder to the user's Baidu Netdisk.
4. Download at VIP speed directly into the NAS media folder via `BaiduPCS-Go`.
5. Rename and organize files to match the NAS media scraper convention.

## Step 0: Check Initialization & Load Local Configuration

Before taking any action, run:

```bash
./scripts/check-env.sh
```

- **If it exits `0`** (all items `[OK]`): read `~/.config/nas-media-fetcher/config.env` to get `MEDIA_CATALOG_SEARCH_URL` / `MEDIA_CATALOG_URL` and proceed directly to **Step 1**.
- **If it exits non-zero** (any item `[MISSING]`): run **Guided First-Time Setup** below before proceeding, then resume the user's original request.

### Guided First-Time Setup (Only When Uninitialized)

Walk the user through only the missing items:

1. **Install CLI dependencies** (if missing):
   - Python `requests`: `python3 -m pip install --user requests` (or venv if system pip is externally managed).
   - `BaiduPCS-Go` (v4.0+ from `qjfoidnh/BaiduPCS-Go` GitHub releases): download matching OS/arch binary to `~/.local/bin/BaiduPCS-Go` and `chmod +x`.
2. **Collect local paths & catalog URL** (ask the user in one concise message):
   - **Media Catalog URL** (`MEDIA_CATALOG_URL`, and optional direct netdisk search URL template `MEDIA_CATALOG_SEARCH_URL` with `{query}`, e.g. `https://<host>/search?q={query}&type=5&mode=1`). Remind them to sign in to the site once in their default browser profile if login is required.
   - **NAS Media Directory** (`NAS_MEDIA_DIR`, e.g. `/vol1/1000/影视/影视`).
   - **Baidu Netdisk Save Directory** (`BAIDU_SAVE_DIR`, default `/media`).
3. **Detect NAS write permission**:
   - Check if the current user can write to `NAS_MEDIA_DIR`.
   - If not writable directly and Docker is available, inspect owner `uid:gid` (e.g. `stat -c '%u:%g' "$NAS_MEDIA_DIR"`) and set `NAS_DOCKER_UID_GID="<uid>:<gid>"` so `download-to-nas.sh` writes with the NAS owner's permissions.
4. **Write `~/.config/nas-media-fetcher/config.env`** (`chmod 600`) with the confirmed settings.
5. **Configure Baidu Netdisk Cookie & `BaiduPCS-Go` login** (if `baidu_cookie` or `pcs_config.json` is missing):
   - **Never ask the user to paste cookies in plain chat** and never print cookie contents.
   - If a private secret prompt tool (such as `request_secret` with `delivery: "file"`) is available, request the Baidu Netdisk Cookie (`BDUSS=...; STOKEN=...`) through it and copy it into `~/.config/nas-media-fetcher/baidu_cookie` (`chmod 600`). Otherwise, instruct the user to save it directly to `~/.config/nas-media-fetcher/baidu_cookie` (`chmod 600`).
   - Log in `BaiduPCS-Go`:
     ```bash
     mkdir -p ~/.config/nas-media-fetcher/pcs-config
     BAIDUPCS_GO_CONFIG_DIR="$HOME/.config/nas-media-fetcher/pcs-config" \
       "$HOME/.local/bin/BaiduPCS-Go" login -cookies="$(cat ~/.config/nas-media-fetcher/baidu_cookie)"
     ```
   - If using `NAS_DOCKER_UID_GID`, ensure `~/.config/nas-media-fetcher/pcs-config` is writable by that UID (`chmod -R a+rwX` on `pcs-config` or match ownership).
6. **Verify setup**:
   - Run `python3 ./scripts/pan.py ls /` and `./scripts/check-env.sh` to confirm all checks pass, then continue directly to **Step 1**.

## Procedure

### 1. Search the Media Catalog for Baidu Netdisk Share Links
- **If the user already provided a `pan.baidu.com/s/...` link**, skip directly to Step 2.
- **Otherwise, go directly to the configured media catalog** — do **NOT** start by listing the user's own Baidu Netdisk (`pan.py ls /`) or searching public web engines (which mostly return expired share links).
- Open a temporary background browser tab (`open=false, profileId="default", reuseExistingTab=false`):
  - If `MEDIA_CATALOG_SEARCH_URL` is set, replace `{query}` with the URL-encoded title and open that URL directly.
  - Otherwise, open `MEDIA_CATALOG_URL`, search the title in the search box, and switch to the netdisk (`网盘`) tab.
- Extract candidate `pan.baidu.com/s/...` links (URL + `pwd` + title/description text) from the rendered page DOM (e.g. `document.querySelectorAll('a[href*="pan.baidu.com"]')`), preferring recent posts across distinct quality tiers (1080P, 4K HDR/WEB-DL, 4K UHD REMUX).
- **Immediately close the temporary browser tab** once the candidate links are extracted.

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
- `errno=-6` on `ls` / `save-share`: Baidu Cookie expired — re-run Step 5 of Guided First-Time Setup to refresh `~/.config/nas-media-fetcher/baidu_cookie`.
