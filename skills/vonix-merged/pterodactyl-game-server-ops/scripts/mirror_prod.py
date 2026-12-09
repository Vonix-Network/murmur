#!/usr/bin/env python3
"""Mirror a Pterodactyl-managed server's files locally for parity testing.

Usage:
  PTERO_SID=a0b7f085 python3 mirror_prod.py /mods                /root/test-server/mods
  PTERO_SID=a0b7f085 python3 mirror_prod.py /config              /root/test-server/config
  PTERO_SID=a0b7f085 python3 mirror_prod.py /world/serverconfig  /root/test-server/world/serverconfig

Walks the remote directory recursively, requests a signed download URL for each
file, downloads to the local mirror. Skips files that already exist with the
correct size. Safe to re-run as a cheap rsync.

Environment:
  PTERODACTYL_PANEL_URL     panel base URL (e.g. https://panel.host.com)
  PTERODACTYL_CLIENT_API_KEY ptlc_... client API key
  PTERO_SID                 8-char server id (or pass --sid)
"""
import os, sys, json, urllib.parse, urllib.request, subprocess

PANEL = os.environ["PTERODACTYL_PANEL_URL"].rstrip("/")
KEY = os.environ["PTERODACTYL_CLIENT_API_KEY"]
SID = os.environ.get("PTERO_SID")
HDR = {
    "Authorization": f"Bearer {KEY}",
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0 (ptero-mirror)",
}


def get(path, params=""):
    url = f"{PANEL}/api/client/servers/{SID}{path}{params}"
    return urllib.request.urlopen(urllib.request.Request(url, headers=HDR), timeout=60).read()


def walk(remote, local):
    os.makedirs(local, exist_ok=True)
    data = json.loads(get("/files/list", "?directory=" + urllib.parse.quote(remote)))
    for it in data["data"]:
        a = it["attributes"]
        name = a["name"]
        rpath = remote.rstrip("/") + "/" + name
        lpath = os.path.join(local, name)
        if a.get("is_file"):
            if os.path.exists(lpath) and os.path.getsize(lpath) == a["size"]:
                continue
            try:
                resp = json.loads(get("/files/download", "?file=" + urllib.parse.quote(rpath)))
                url = resp["attributes"]["url"]
                subprocess.run(["curl", "-fsSL", "-o", lpath, url], check=True, timeout=180)
                print(f"  {rpath} -> {lpath}", file=sys.stderr)
            except Exception as e:
                print(f"  SKIP {rpath}: {e}", file=sys.stderr)
        else:
            walk(rpath, lpath)


def main():
    global SID
    args = list(sys.argv[1:])
    if "--sid" in args:
        i = args.index("--sid"); SID = args[i + 1]; del args[i:i + 2]
    if not SID:
        print("Set PTERO_SID or pass --sid <id>", file=sys.stderr); sys.exit(2)
    if len(args) != 2:
        print(__doc__); sys.exit(2)
    walk(args[0], args[1])
    print("DONE", file=sys.stderr)


if __name__ == "__main__":
    main()
