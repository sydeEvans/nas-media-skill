#!/usr/bin/env python3
"""
Lightweight CLI for Baidu Netdisk:
  pan.py ls [remote_dir]
  pan.py ls-share <share_url> [pwd] [--depth 2]
  pan.py save-share <share_url> <target_dir> [pwd] [--fs-ids id1,id2]

Reads Cookie from $BAIDU_COOKIE_FILE (default: ~/.config/nas-media-fetcher/baidu_cookie,
fallback: ./.baidu_cookie). Never prints cookie values.
"""
import argparse
import json
import os
import re
import sys
import urllib.parse
import requests

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


ERRNO_HINTS = {
    -6: "Baidu Cookie expired or not logged in",
    -9: "Extraction code (pwd) missing or incorrect",
    -21: "Share link expired, deleted, or unavailable",
    12: "Batch transfer error (check target path or quota)",
}


def load_config_env() -> None:
    cfg = os.path.expanduser(
        os.environ.get("NAS_MEDIA_CONFIG_ENV", "~/.config/nas-media-fetcher/config.env")
    )
    if not os.path.isfile(cfg):
        return
    with open(cfg, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            if line.startswith("export "):
                line = line[len("export "):].strip()
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            v = os.path.expandvars(os.path.expanduser(v))
            if k and k not in os.environ:
                os.environ[k] = v


def resolve_cookie_file() -> str:
    load_config_env()
    env_path = os.environ.get("BAIDU_COOKIE_FILE")
    if env_path:
        return os.path.expanduser(env_path)
    candidates = [
        os.path.expanduser("~/.config/nas-media-fetcher/baidu_cookie"),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), ".baidu_cookie"),
        os.path.join(os.getcwd(), ".baidu_cookie"),
    ]
    for p in candidates:
        if os.path.isfile(p):
            return p
    raise FileNotFoundError(
        "Baidu cookie file not found. Set BAIDU_COOKIE_FILE or save cookie to ~/.config/nas-media-fetcher/baidu_cookie"
    )


def load_session() -> requests.Session:
    raw = open(resolve_cookie_file(), "r", encoding="utf-8").read().strip()
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "Referer": "https://pan.baidu.com/disk/main"})
    for item in raw.split(";"):
        if "=" in item:
            k, v = item.split("=", 1)
            k = k.strip()
            if k:
                s.cookies.set(k, v.strip(), domain=".baidu.com")
    return s


def fmt_size(n: float) -> str:
    for u in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.1f}{u}" if u != "B" else f"{int(n)}B"
        n /= 1024
    return f"{n:.1f}PB"


def parse_share_url(url: str, pwd: str | None) -> tuple[str, str]:
    parsed = urllib.parse.urlparse(url)
    qs = urllib.parse.parse_qs(parsed.query)
    if not pwd and "pwd" in qs:
        pwd = qs["pwd"][0]
    full_id = parsed.path.rstrip("/").split("/")[-1]
    if not full_id:
        raise ValueError(f"Cannot parse share surl from: {url}")
    surl = full_id[1:] if full_id.startswith("1") else full_id
    return surl, (pwd or "").strip()


def verify_and_meta(s: requests.Session, url: str, pwd: str | None) -> dict:
    surl, pwd = parse_share_url(url, pwd)
    share_page = f"https://pan.baidu.com/s/1{surl}"
    randsk = ""
    if pwd:
        r = s.post(
            "https://pan.baidu.com/share/verify",
            params={"surl": surl, "t": "1", "channel": "chunlei", "web": "1", "clienttype": "0"},
            data={"pwd": pwd, "vcode": "", "vcode_str": ""},
            headers={"Referer": share_page},
            timeout=15,
        )
        j = r.json()
        if j.get("errno") not in (0, None):
            raise RuntimeError(f"share/verify failed: errno={j.get('errno')} msg={j.get('err_msg')}")
        randsk = j.get("randsk") or ""
        if randsk:
            s.cookies.set("BDCLND", randsk, domain=".baidu.com")
            s.cookies.set("BDCLND", randsk, domain="pan.baidu.com")

    html = s.get(share_page, timeout=15).text
    m_locals = re.search(r"locals\.mset\((\{.*?\})\);", html, re.S)
    if not m_locals:
        shareid = re.search(r'"shareid"\s*:\s*(\d+)', html)
        uk = re.search(r'"share_uk"\s*:\s*"?(\d+)"?', html) or re.search(r'"uk"\s*:\s*"?(\d+)"?', html)
        bdstoken = re.search(r'"bdstoken"\s*:\s*"([^"]*)"', html)
        if not (shareid and uk):
            raise RuntimeError("Could not parse share metadata (link expired, invalid pwd, or captcha triggered)")
        return {
            "surl": surl,
            "shareid": int(shareid.group(1)),
            "uk": int(uk.group(1)),
            "bdstoken": bdstoken.group(1) if bdstoken else "",
            "randsk": randsk,
            "share_page": share_page,
        }
    info = json.loads(m_locals.group(1))
    return {
        "surl": surl,
        "shareid": int(info["shareid"]),
        "uk": int(info["share_uk"]),
        "bdstoken": info.get("bdstoken", ""),
        "randsk": randsk,
        "share_page": share_page,
    }


def list_share_dir(s: requests.Session, meta: dict, dir_path: str | None = None) -> list[dict]:
    params = {
        "uk": meta["uk"],
        "shareid": meta["shareid"],
        "order": "name",
        "desc": "0",
        "page": "1",
        "num": "200",
        "clienttype": "0",
        "web": "1",
        "channel": "chunlei",
        "sekey": urllib.parse.unquote(meta.get("randsk", "")),
    }
    if dir_path:
        params["dir"] = dir_path
    else:
        params["root"] = "1"
    r = s.get(
        "https://pan.baidu.com/share/list",
        params=params,
        headers={"Referer": meta["share_page"]},
        timeout=15,
    )
    j = r.json()
    errno = j.get("errno")
    if errno != 0:
        hint = ERRNO_HINTS.get(errno, "unknown error")
        raise RuntimeError(f"share/list failed: errno={errno} ({hint})")
    return j.get("list", [])


def cmd_ls(args):
    s = load_session()
    r = s.get(
        "https://pan.baidu.com/api/list",
        params={"dir": args.path, "order": "name", "desc": "0", "num": "100", "web": "1"},
        timeout=15,
    )
    j = r.json()
    if j.get("errno") != 0:
        print(f"Error: errno={j.get('errno')}", file=sys.stderr)
        sys.exit(1)
    for item in j.get("list", []):
        kind = "DIR " if item.get("isdir") else "FILE"
        size = "-" if item.get("isdir") else fmt_size(int(item.get("size", 0)))
        print(f"{kind}  {size:>10s}  {item['path']}")


def cmd_ls_share(args):
    s = load_session()
    meta = verify_and_meta(s, args.url, args.pwd)

    def walk(dir_path: str | None, depth: int):
        items = list_share_dir(s, meta, dir_path)
        indent = "  " * depth
        for it in items:
            is_dir = bool(it.get("isdir"))
            name = it.get("server_filename", "")
            size = "-" if is_dir else fmt_size(int(it.get("size", 0)))
            fs_id = it.get("fs_id")
            tag = "[DIR]" if is_dir else f"[{size}]"
            print(f"{indent}{tag} {name}  (fs_id={fs_id})")
            if is_dir and depth + 1 < args.depth:
                walk(it["path"], depth + 1)

    walk(None, 0)


def cmd_save_share(args):
    s = load_session()
    meta = verify_and_meta(s, args.url, args.pwd)
    items = list_share_dir(s, meta, None)
    if args.fs_ids:
        fs_ids = [int(x) for x in args.fs_ids.split(",")]
    else:
        fs_ids = [int(it["fs_id"]) for it in items]

    s.post(
        "https://pan.baidu.com/api/create",
        params={"a": "commit", "bdstoken": meta["bdstoken"], "channel": "chunlei", "web": "1", "clienttype": "0"},
        data={"path": args.target, "isdir": "1", "block_list": "[]"},
        timeout=15,
    )

    r = s.post(
        "https://pan.baidu.com/share/transfer",
        params={
            "shareid": meta["shareid"],
            "from": meta["uk"],
            "ondup": "newcopy",
            "async": "1",
            "channel": "chunlei",
            "web": "1",
            "clienttype": "0",
            "bdstoken": meta["bdstoken"],
        },
        data={"fsidlist": json.dumps(fs_ids), "path": args.target},
        headers={"Referer": meta["share_page"]},
        timeout=20,
    )
    j = r.json()
    if j.get("errno") != 0:
        print(f"Transfer failed: {json.dumps(j, ensure_ascii=False)}", file=sys.stderr)
        sys.exit(1)
    saved = [x.get("to") for x in j.get("extra", {}).get("list", [])]
    print("Saved OK to:", args.target)
    for p in saved:
        print("  ->", p)


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)

    p_ls = sub.add_parser("ls")
    p_ls.add_argument("path", nargs="?", default="/")
    p_ls.set_defaults(func=cmd_ls)

    p_lss = sub.add_parser("ls-share")
    p_lss.add_argument("url")
    p_lss.add_argument("pwd", nargs="?", default=None)
    p_lss.add_argument("--depth", type=int, default=2)
    p_lss.set_defaults(func=cmd_ls_share)

    p_save = sub.add_parser("save-share")
    p_save.add_argument("url")
    p_save.add_argument("target")
    p_save.add_argument("pwd", nargs="?", default=None)
    p_save.add_argument("--fs-ids", default=None)
    p_save.set_defaults(func=cmd_save_share)

    args = p.parse_args()
    try:
        args.func(args)
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
