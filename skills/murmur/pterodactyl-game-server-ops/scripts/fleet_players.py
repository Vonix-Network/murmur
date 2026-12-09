#!/usr/bin/env python3
"""Read-only player roster across every Vonix Pterodactyl panel.

Sends `list` and parses the reply from logs/latest.log. No MCP effector needed.

  python3 fleet_players.py --env ~/.hermes/profiles/oro/.env
  python3 fleet_players.py --env ~/.hermes/profiles/oro/.env --include-cobblemon

Only `list` is sent. Cobblemon Journeys (fd02e4d8) is skipped unless
--include-cobblemon, and the skip must be repeated in the human answer.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

UA = "vonix-fleet-players/1.0"
GUARDED = "fd02e4d8"
ANSI = re.compile(r"\x1b\[[0-9;]*m")
LONG = re.compile(r"There are (\d+) of a max of (\d+) players online:?[ ]*(.*)")
SHORT = re.compile(r"Players Online:\s*(\d+)/(\d+)")
CLOCK = (
    re.compile(r"^\[(\d{2}):(\d{2}):(\d{2})"),
    re.compile(r"^\[\d{1,2}[A-Za-z]{3}\d{4} (\d{2}):(\d{2}):(\d{2})"),
)
PANELS = (
    ("TGH", "PTERODACTYL_PANEL_URL", "PTERODACTYL_CLIENT_API_KEY"),
    ("KIN", "PTERODACTYL_KINETIC_PANEL_URL", "PTERODACTYL_KINETIC_CLIENT_API_KEY"),
)


def resolve_env(explicit):
    # Parse the file, never `source` it: a profile .env can hold bare or
    # spaced values that bash would try to execute.
    if explicit:
        return os.path.expanduser(explicit)
    prof = os.environ.get("HERMES_PROFILE")
    if prof:
        return os.path.expanduser("~/.hermes/profiles/%s/.env" % prof)
    return os.path.expanduser("~/.hermes/.env")


def load_env(path):
    vals = {}
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            vals[key.strip()] = val.strip().strip("'\"")
    return vals


def panels(env):
    out = []
    for label, url_key, key_key in PANELS:
        base = (env.get(url_key) or os.environ.get(url_key) or "").rstrip("/")
        key = env.get(key_key) or os.environ.get(key_key) or ""
        if base and key:
            out.append((label, base, key))
    return out


def call(base, key, path, method="GET", body=None, timeout=45):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + "/api/client" + path, data=data, method=method)
    req.add_header("Authorization", "Bearer " + key)
    req.add_header("Accept", "application/json")
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", UA)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            return resp.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            return exc.code, json.loads(raw or b"{}")
        except Exception:
            return exc.code, {"raw": raw.decode("utf-8", "replace")[:300]}
    except Exception as exc:
        return 0, {"raw": "%s: %s" % (type(exc).__name__, exc)}


def servers(base, key):
    status, data = call(base, key, "?per_page=100")
    if status != 200:
        raise RuntimeError("server list HTTP %s" % status)
    rows = data.get("data") or []
    pager = ((data.get("meta") or {}).get("pagination") or {})
    if (pager.get("total_pages") or 1) > 1:
        print("WARN: %s paginated (%s pages), only page 1 read"
              % (base, pager.get("total_pages")), file=sys.stderr)
    return rows


def log_tail(base, key, sid, nbytes=400000):
    # Signed URL for latest.log, then a suffix Range read. A Range failure on a
    # large log (IncompleteRead) falls back to a full GET and the last nbytes.
    path = "/servers/%s/files/download?%s" % (
        sid, urllib.parse.urlencode({"file": "/logs/latest.log"}))
    status, data = call(base, key, path)
    url = ((data.get("attributes") or {}).get("url") or "")
    if not url:
        return "", "no signed url (HTTP %s)" % status
    req = urllib.request.Request(url)
    req.add_header("Range", "bytes=-%d" % nbytes)
    req.add_header("User-Agent", UA)
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            return resp.read().decode("utf-8", "replace"), ""
    except Exception as exc:
        first = type(exc).__name__
    try:
        with urllib.request.urlopen(url, timeout=120) as resp:
            blob = resp.read().decode("utf-8", "replace")
        return blob[-nbytes:], "range failed (%s), used full GET" % first
    except Exception as exc:
        return "", "download failed: %s" % type(exc).__name__


def parse_players(text):
    count = mx = None
    names = []
    raw = ""
    for line in text.splitlines():
        line = ANSI.sub("", line).strip()
        m = LONG.search(line)
        if m:
            count, mx = int(m.group(1)), int(m.group(2))
            names = [n.strip() for n in m.group(3).split(",") if n.strip()]
            raw = line
            continue
        m = SHORT.search(line)
        if m:
            count, mx = int(m.group(1)), int(m.group(2))
            names = []
            raw = line
    return count, mx, names, raw


def log_clock(raw):
    for pat in CLOCK:
        m = pat.match(raw)
        if m:
            return ":".join(m.groups())
    return ""


def probe(label, base, key, wait, include_guarded):
    out = []
    try:
        rows = servers(base, key)
    except Exception as exc:
        return [{"panel": label, "error": str(exc)[:200]}]
    for row in rows:
        attrs = row.get("attributes") or {}
        sid = attrs.get("identifier") or ""
        rec = {"panel": label, "sid": sid, "name": attrs.get("name")}
        status, res = call(base, key, "/servers/%s/resources" % sid)
        rattr = res.get("attributes") or {}
        state = rattr.get("current_state")
        rec["suspended"] = rattr.get("is_suspended")
        note = ""
        if status == 409:
            err = (res.get("errors") or [{}])[0]
            detail = err.get("detail") or ""
            state = "suspended" if "suspend" in detail.lower() else "conflict"
            note = detail[:200]
        elif status >= 400 or not state:
            state = "unverified"
            note = "resources HTTP %s" % status
        rec["state"] = state
        if state != "running":
            rec["note"] = (note + " " + "skipped (state=%s)" % state).strip()
            out.append(rec)
            continue
        if sid == GUARDED and not include_guarded:
            rec["note"] = "skipped (Cobblemon guard, no console command sent)"
            out.append(rec)
            continue
        cstatus, _ = call(base, key, "/servers/%s/command" % sid, "POST", {"command": "list"})
        if cstatus not in (200, 204):
            note = ("command HTTP %s; " % cstatus) + note
        time.sleep(wait)
        text, lerr = log_tail(base, key, sid)
        count, mx, names, raw = parse_players(text)
        rec["online"] = count
        rec["max"] = mx
        rec["players"] = names
        rec["log_clock"] = log_clock(raw)
        rec["raw"] = raw[:200]
        bits = [b for b in (note, lerr) if b]
        if count is None:
            bits.append("no list echo in latest.log - try websocket console frames")
        if bits:
            rec["note"] = "; ".join(bits)
        out.append(rec)
    return out


def main():
    ap = argparse.ArgumentParser(description="read-only Pterodactyl player roster")
    ap.add_argument("--env", help="path to a profile .env (parsed, not sourced)")
    ap.add_argument("--wait", type=float, default=2.5,
                    help="seconds between `list` and the log read (default 2.5)")
    ap.add_argument("--include-cobblemon", action="store_true",
                    help="override the fd02e4d8 skip (owner-authorized only)")
    ap.add_argument("--json", action="store_true", help="output is always JSON")
    args = ap.parse_args()
    path = resolve_env(args.env)
    if not os.path.exists(path):
        print("ERROR: no env file at %s" % path, file=sys.stderr)
        return 2
    env = load_env(path)
    found = panels(env)
    if not found:
        print("ERROR: no panel URL/key pair in %s" % path, file=sys.stderr)
        return 2
    out = []
    for label, base, key in found:
        out.extend(probe(label, base, key, args.wait, args.include_cobblemon))
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
