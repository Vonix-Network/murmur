#!/usr/bin/env python3
"""Multi-jar deploy to a Pterodactyl server's /mods directory.

Designed for the "swap in N new jars + delete M old jars + verify" pattern
that comes up every time a modpack ships an update with mixed version bumps
(e.g. Viscord 4.2.0 + VSU 1.2.0 + a new compat mod, while removing
VSU 1.0.1). Runs the mods.toml pre-flight check before any upload to catch
the wrong-MC-version footgun.

Usage:
  PTERODACTYL_PANEL_URL=... PTERODACTYL_CLIENT_API_KEY=*** \\
    python3 multi_jar_deploy.py <server_id> \\
      --mc 1.18.2 \\
      --upload /local/path/viscord-forge-4.2.0.jar \\
      --upload /local/path/vonix_server_utilities-forge-1.2.0.jar \\
      --upload /local/path/isleofberk-deadlockfix-1.0.0.jar \\
      --delete vonix_server_utilities-forge-1.0.1.jar \\
      [--remote-dir /mods] \\
      [--skip-preflight]   # only if you've already validated manually

Safe to run while the server is RUNNING — Forge only reads /mods at startup,
so file-system changes do not affect the live JVM. Pair with safe_restart.py
to flush the swap with a graceful player-warning countdown.

EXIT CODES:
  0 = all uploads + deletes succeeded and verification confirmed final state
  1 = pre-flight check failed (wrong MC version, malformed mods.toml, etc.)
  2 = upload or delete failed
  3 = verification failed (file missing after upload, old file still present)
"""
import argparse
import json
import mimetypes
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile


def api(panel, key, sid, method, path, body=None, params=""):
    url = f"{panel.rstrip('/')}/api/client/servers/{sid}{path}{params}"
    h = {
        "Authorization": f"Bearer {key}",
        "Accept": "application/json",
        "User-Agent": "Mozilla/5.0 (multi-jar-deploy)",
    }
    data = None
    if body is not None:
        h["Content-Type"] = "application/json"
        data = json.dumps(body).encode()
    req = urllib.request.Request(url, headers=h, method=method, data=data)
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read()
        return json.loads(raw) if raw else {}


def read_mods_toml(jar_path: str) -> str:
    """Return META-INF/mods.toml from a jar, or '' if absent."""
    try:
        with zipfile.ZipFile(jar_path) as z:
            for name in ("META-INF/mods.toml", "META-INF/neoforge.mods.toml"):
                if name in z.namelist():
                    return z.read(name).decode("utf-8", "replace")
    except (zipfile.BadZipFile, KeyError):
        pass
    return ""


def preflight(jar_path: str, mc_version: str) -> tuple[bool, str]:
    """Validate jar's mods.toml minecraft version range covers mc_version.

    Returns (ok, message). Skips check (returns ok) only if mods.toml is
    missing entirely — Fabric mods, library jars, and a handful of older Forge
    mods don't ship one. Logs a warning for those.
    """
    toml = read_mods_toml(jar_path)
    if not toml:
        return True, f"  WARN  no META-INF/mods.toml (library jar?) — skipping range check"
    # Extract minecraft versionRange. mods.toml uses the form:
    #   [[dependencies.<modid>]]
    #   modId="minecraft"
    #   versionRange="[1.18.2,1.19)"
    # Just look for any minecraft block and grab its versionRange.
    blocks = re.split(r"\[\[dependencies\.[^\]]+\]\]", toml)
    mc_range = None
    for blk in blocks:
        if 'modId="minecraft"' in blk.replace(" ", ""):
            m = re.search(r'versionRange\s*=\s*"([^"]+)"', blk)
            if m:
                mc_range = m.group(1)
                break
    if not mc_range:
        return True, f"  WARN  no minecraft dependency range in mods.toml — skipping check"
    # Parse "[low,high)" or "[low,)". Cheap check: split on comma, strip brackets.
    low_raw, _, high_raw = mc_range.strip("[]() ").partition(",")
    low = low_raw.strip() or "0"
    high = high_raw.strip()
    target = tuple(int(p) for p in mc_version.split(".") if p.isdigit())
    low_t = tuple(int(p) for p in low.split(".") if p.isdigit())
    if target < low_t:
        return False, f"  FAIL  minecraft={mc_range} excludes server MC {mc_version} (below low bound)"
    if high:
        high_t = tuple(int(p) for p in high.split(".") if p.isdigit())
        # versionRange uses ')' for exclusive upper bound in Forge convention.
        if mc_range.rstrip().endswith(")") and target >= high_t:
            return False, f"  FAIL  minecraft={mc_range} excludes server MC {mc_version} (>= exclusive upper)"
        if mc_range.rstrip().endswith("]") and target > high_t:
            return False, f"  FAIL  minecraft={mc_range} excludes server MC {mc_version} (> inclusive upper)"
    return True, f"  OK    minecraft={mc_range} covers {mc_version}"


def upload(panel, key, sid, local_path: str, remote_dir: str) -> None:
    """Upload one jar via signed wings URL (multipart POST)."""
    name = os.path.basename(local_path)
    signed = api(panel, key, sid, "GET", "/files/upload")["attributes"]["url"]
    boundary = uuid.uuid4().hex
    with open(local_path, "rb") as f:
        body_bytes = f.read()
    ctype = mimetypes.guess_type(name)[0] or "application/java-archive"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="files"; filename="{name}"\r\n'
        f"Content-Type: {ctype}\r\n\r\n"
    ).encode() + body_bytes + f"\r\n--{boundary}--\r\n".encode()
    url = signed + ("&" if "?" in signed else "?") + "directory=" + urllib.parse.quote(remote_dir)
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "User-Agent": "Mozilla/5.0 (multi-jar-deploy)",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
    )
    with urllib.request.urlopen(req, timeout=300) as r:
        print(f"  uploaded {name} ({len(body_bytes):,} bytes) -> HTTP {r.status}")


def verify(panel, key, sid, remote_dir: str, expect_present: list[str], expect_absent: list[str]) -> bool:
    """Re-list remote dir; confirm expected presence/absence."""
    d = api(panel, key, sid, "GET", "/files/list", params="?directory=" + urllib.parse.quote(remote_dir))
    names = {f["attributes"]["name"]: f["attributes"]["size"] for f in d["data"]}
    ok = True
    for target in expect_present:
        sz = names.get(target)
        print(f"  {'OK  ' if sz else 'MISS'} {target}: {sz}")
        if not sz:
            ok = False
    for target in expect_absent:
        present = target in names
        print(f"  {'OK  ' if not present else 'BAD '} (absent) {target}")
        if present:
            ok = False
    return ok


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("server_id")
    ap.add_argument("--mc", required=True, help="Server MC version, e.g. 1.18.2")
    ap.add_argument("--upload", action="append", default=[], metavar="LOCAL_PATH",
                    help="Local jar to upload (repeatable)")
    ap.add_argument("--delete", action="append", default=[], metavar="REMOTE_NAME",
                    help="Remote jar filename to delete after uploads (repeatable)")
    ap.add_argument("--remote-dir", default="/mods")
    ap.add_argument("--skip-preflight", action="store_true",
                    help="Skip mods.toml MC version range check (NOT RECOMMENDED)")
    args = ap.parse_args()

    panel = os.environ["PTERODACTYL_PANEL_URL"]
    key = os.environ["PTERODACTYL_CLIENT_API_KEY"]
    sid = args.server_id

    if not args.upload and not args.delete:
        print("Nothing to do — pass at least one --upload or --delete.", file=sys.stderr)
        return 2

    if args.upload and not args.skip_preflight:
        print(f"=== PRE-FLIGHT (mods.toml minecraft range vs server MC {args.mc}) ===")
        any_fail = False
        for j in args.upload:
            ok, msg = preflight(j, args.mc)
            print(f"  {os.path.basename(j)}")
            print(msg)
            if not ok:
                any_fail = True
        if any_fail:
            print("ABORTING: at least one jar's mods.toml excludes the server MC version.", file=sys.stderr)
            print("Re-build for the correct MC, or pass --skip-preflight if you know better.", file=sys.stderr)
            return 1

    if args.upload:
        print("=== UPLOAD ===")
        for j in args.upload:
            try:
                upload(panel, key, sid, j, args.remote_dir)
            except urllib.error.HTTPError as e:
                print(f"UPLOAD FAILED {j}: HTTP {e.code} {e.read()[:300]}", file=sys.stderr)
                return 2

    if args.delete:
        print("=== DELETE OLD ===")
        try:
            api(panel, key, sid, "POST", "/files/delete",
                body={"root": args.remote_dir, "files": list(args.delete)})
            for f in args.delete:
                print(f"  deleted {f}")
        except urllib.error.HTTPError as e:
            print(f"DELETE FAILED: HTTP {e.code} {e.read()[:300]}", file=sys.stderr)
            return 2

    print(f"=== VERIFY {args.remote_dir} ===")
    expect_present = [os.path.basename(p) for p in args.upload]
    expect_absent = list(args.delete)
    if not verify(panel, key, sid, args.remote_dir, expect_present, expect_absent):
        print("VERIFICATION FAILED.", file=sys.stderr)
        return 3

    print("OK — deploy + verify complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
