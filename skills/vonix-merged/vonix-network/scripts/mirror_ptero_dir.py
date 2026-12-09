#!/usr/bin/env python3
"""Mirror a Pterodactyl server directory tree to a local path.

Usage:
    PTERO_SID=<server-id> python3 mirror_ptero_dir.py <remote-dir> <local-dir>

Reads PTERODACTYL_PANEL_URL + PTERODACTYL_CLIENT_API_KEY from env.
Uses the panel's signed-download endpoint — works through Cloudflare
because requests originate from the Hermes host, not a browser.

Recursive: descends into subdirectories. Skips files that already exist
locally at the same size (idempotent re-runs).

Typical Minecraft boot-test mirror sequence:

    SID=a0b7f085 python3 mirror_ptero_dir.py /mods             /root/test-berk/mods
    SID=a0b7f085 python3 mirror_ptero_dir.py /config           /root/test-berk/config
    SID=a0b7f085 python3 mirror_ptero_dir.py /defaultconfigs   /root/test-berk/defaultconfigs
    SID=a0b7f085 python3 mirror_ptero_dir.py /world/serverconfig /root/test-berk/world/serverconfig

Per-world configs (asynclocator-server.toml etc.) live under /world/serverconfig
on Forge, NOT /config — easy to miss on first pass.
"""
import os, sys, json, urllib.parse, urllib.request, subprocess

PANEL = os.environ["PTERODACTYL_PANEL_URL"].rstrip("/")
KEY = os.environ["PTERODACTYL_CLIENT_API_KEY"]
SID = os.environ.get("PTERO_SID")
if not SID:
    print("PTERO_SID env var required (Pterodactyl server short identifier).", file=sys.stderr)
    sys.exit(2)

HDR = {
    "Authorization": f"Bearer {KEY}",
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0 (Hermes mirror)",
}


def get(path, params=""):
    url = f"{PANEL}/api/client/servers/{SID}{path}{params}"
    return urllib.request.urlopen(
        urllib.request.Request(url, headers=HDR), timeout=60
    ).read()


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
                continue  # idempotent skip
            try:
                resp = json.loads(get("/files/download", "?file=" + urllib.parse.quote(rpath)))
                url = resp["attributes"]["url"]
                subprocess.run(
                    ["curl", "-fsSL", "-o", lpath, url], check=True, timeout=120
                )
                print(f"  {rpath}", file=sys.stderr)
            except Exception as e:
                print(f"  SKIP {rpath}: {e}", file=sys.stderr)
        else:
            walk(rpath, lpath)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    walk(sys.argv[1], sys.argv[2])
    print("DONE", file=sys.stderr)
