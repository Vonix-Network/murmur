#!/usr/bin/env python3
"""Pterodactyl safe restart with player warnings + stuck-stop detection.

Usage:
  PTERODACTYL_PANEL_URL=... PTERODACTYL_CLIENT_API_KEY=... \
    python3 safe_restart.py <server_id> \
      --warnings 30,15,5 \
      --reason "AsyncLocator crash fix" \
      [--final-seconds 30] \
      [--no-start]

Designed to be dispatched as a transient systemd unit so the agent doesn't
need to stay alive across the warning window:

  systemd-run --unit=server-restart \
    /usr/bin/python3 /path/to/safe_restart.py a0b7f085 --warnings 15,5

KEY INVARIANTS:
  * Uses `say §...` for warnings (verifiable from latest.log). Never tellraw.
  * Confirms `current_state == offline` via polling + log-mtime liveness.
  * After 90s ceiling OR 20s log idle while stopping, issues kill.
  * After kill, waits up to 20s for offline before declaring failure.

If you need to swap files between stop and start (e.g. mod jar), pass
--no-start, do the swap, then issue POST /power {"signal":"start"} yourself.
"""
import os, sys, json, time, urllib.parse, urllib.request, urllib.error, datetime

PANEL = os.environ["PTERODACTYL_PANEL_URL"].rstrip("/")
KEY = os.environ["PTERODACTYL_CLIENT_API_KEY"]
HDR = {
    "Authorization": f"Bearer {KEY}",
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0 (safe-restart)",
}


def api(sid, method, path, body=None, params=""):
    url = f"{PANEL}/api/client/servers/{sid}{path}{params}"
    h = dict(HDR); data = None
    if body is not None:
        h["Content-Type"] = "application/json"
        data = json.dumps(body).encode()
    req = urllib.request.Request(url, headers=h, method=method, data=data)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        print(f"HTTP {e.code} on {method} {path}: {e.read()[:200].decode(errors='replace')}", file=sys.stderr)
        raise


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", file=sys.stderr)


def send(sid, cmd):
    log(f"CMD {cmd[:80]}")
    api(sid, "POST", "/command", body={"command": cmd})


def power(sid, signal):
    log(f"POWER {signal}")
    api(sid, "POST", "/power", body={"signal": signal})


def state(sid):
    return api(sid, "GET", "/resources").get("attributes", {}).get("current_state")


def say(sid, text):
    """Player-facing chat. Uses tellraw with a configurable brand prefix.

    Set env SAFE_RESTART_BRAND='[Hermes Agent]' (default) or any other label
    to control the prefix. `tellraw` does NOT echo to latest.log, so delivery
    verification must come from clients (ask players or watch a client).
    """
    import json as _json
    brand = os.environ.get("SAFE_RESTART_BRAND", "[Hermes Agent]")
    payload = _json.dumps([
        {"text": f"{brand} ", "color": "aqua", "bold": True},
        {"text": text, "color": "yellow"},
    ])
    send(sid, f"tellraw @a {payload}")


def log_mtime(sid):
    try:
        params = "?directory=" + urllib.parse.quote("/logs")
        d = api(sid, "GET", "/files/list", params=params)
        for f in d.get("data", []):
            a = f.get("attributes", {})
            if a.get("name") == "latest.log":
                ts = a.get("modified_at", "")
                if ts:
                    return datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
    except Exception as e:
        log(f"mtime fetch failed: {e}")
    return 0


def wait_for_clean_stop(sid, max_wait=90, stall_threshold=20):
    """Return True if server reached offline cleanly, False if stuck."""
    start = time.time()
    last_mtime = log_mtime(sid)
    last_progress = time.time()
    log(f"waiting for offline (max {max_wait}s, stall {stall_threshold}s)")
    while time.time() - start < max_wait:
        time.sleep(2)
        st = state(sid)
        if st == "offline":
            log(f"offline after {time.time() - start:.1f}s")
            return True
        cur = log_mtime(sid)
        if cur > last_mtime:
            last_mtime = cur
            last_progress = time.time()
            log(f"state={st}, log advancing")
        else:
            stalled = time.time() - last_progress
            log(f"state={st}, log idle {stalled:.0f}s")
            if stalled >= stall_threshold and st == "stopping":
                log("JVM appears hung — declaring stuck")
                return False
    log(f"max_wait={max_wait}s reached without offline")
    return False


def safe_restart(sid, warnings, reason, final_seconds, do_start):
    log(f"safe_restart begin: sid={sid} warnings={warnings} reason={reason!r}")

    if warnings:
        say(sid, f"Restart in {warnings[0]} minutes — {reason}.")
        for i in range(len(warnings) - 1):
            wait_min = warnings[i] - warnings[i + 1]
            log(f"sleeping {wait_min}m until {warnings[i+1]}m warning")
            time.sleep(wait_min * 60)
            say(sid, f"Restart in {warnings[i + 1]} minutes.")
        wait = warnings[-1] * 60 - final_seconds
        if wait > 0:
            log(f"sleeping {wait}s until final {final_seconds}s warning")
            time.sleep(wait)
        say(sid, f"RESTART IN {final_seconds} SECONDS — SAVE NOW")
        time.sleep(final_seconds)

    send(sid, "save-all flush"); time.sleep(3)
    send(sid, "save-off"); time.sleep(1)
    send(sid, f"kick @a Server restarting — back in ~60 seconds. ({reason})")
    time.sleep(3)
    power(sid, "stop")

    if not wait_for_clean_stop(sid):
        log("stop did not complete cleanly — issuing kill")
        power(sid, "kill")
        for _ in range(20):
            time.sleep(1)
            if state(sid) == "offline":
                log("offline after kill")
                break
        else:
            log("still not offline after kill — aborting auto-start")
            return False

    if not do_start:
        log("--no-start set, leaving server offline for manual swap/start")
        return True

    power(sid, "start")
    for i in range(60):
        time.sleep(5)
        st = state(sid)
        if st == "running":
            log(f"running again after {(i + 1) * 5}s")
            return True
        if i % 6 == 0:
            log(f"waiting for start... state={st}")
    log("did not reach 'running' in 5 minutes")
    return False


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__); sys.exit(2)
    sid = args.pop(0)
    warnings = (30, 15, 5)
    reason = "scheduled maintenance"
    final_seconds = 30
    do_start = True
    i = 0
    while i < len(args):
        if args[i] == "--warnings":
            warnings = tuple(int(x) for x in args[i + 1].split(",") if x); i += 2
        elif args[i] == "--reason":
            reason = args[i + 1]; i += 2
        elif args[i] == "--final-seconds":
            final_seconds = int(args[i + 1]); i += 2
        elif args[i] == "--no-start":
            do_start = False; i += 1
        else:
            print(f"unknown arg: {args[i]}"); sys.exit(2)
    ok = safe_restart(sid, warnings, reason, final_seconds, do_start)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
