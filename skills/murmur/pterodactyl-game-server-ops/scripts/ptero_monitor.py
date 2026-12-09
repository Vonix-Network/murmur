#!/usr/bin/env python3
"""Pterodactyl Server Monitor — watches RAM headroom, triggers safe restart.

Modes:
  monitor                  daemon loop (used by systemd)
  restart <server_id>      run the full warn/save/kick/restart sequence now
  restart-empty <sid>      restart with no warnings (empty server)
  status [server_id]       show current memory/players for one or all watched servers

Config file: /etc/ptero-monitor/config.json
{
  "panel_url": "https://...",
  "client_api_key": "ptlc_...",
  "discord_webhook": "https://discord.com/api/webhooks/...",  # optional, for alerts
  "poll_interval_sec": 60,
  "ram_headroom_mb": 1024,
  "servers": [
    {"id": "a0b7f085", "name": "Isle of Berk"}
  ]
}

Logs to /var/log/ptero-monitor.log

Companion files in the same skill:
  templates/ptero-monitor-config.json    — config template
  templates/ptero-monitor.service        — systemd unit
"""
import os, sys, json, time, logging, urllib.parse, urllib.request, urllib.error, re
from logging.handlers import RotatingFileHandler
from pathlib import Path

CFG_PATH = "/etc/ptero-monitor/config.json"
LOG_PATH = "/var/log/ptero-monitor.log"
STATE_DIR = Path("/var/lib/ptero-monitor")

# --- logging ---
log = logging.getLogger("pmon")
log.setLevel(logging.INFO)
_fh = RotatingFileHandler(LOG_PATH, maxBytes=4_000_000, backupCount=5)
_fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
log.addHandler(_fh)
_sh = logging.StreamHandler()
_sh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
log.addHandler(_sh)


def load_config():
    if not os.path.exists(CFG_PATH):
        log.error("Missing config %s", CFG_PATH); sys.exit(2)
    return json.loads(open(CFG_PATH).read())


def api(cfg, method, path, body=None, params=""):
    url = f"{cfg['panel_url'].rstrip('/')}/api/client{path}{params}"
    headers = {
        "Authorization": f"Bearer {cfg['client_api_key']}",
        "Accept": "application/json",
        "User-Agent": "Mozilla/5.0 (ptero-monitor)",
    }
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode()
    req = urllib.request.Request(url, headers=headers, method=method, data=data)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace") if hasattr(e, "read") else str(e)
        log.warning("HTTP %s on %s: %s", e.code, path, body[:200])
        raise


def server_info(cfg, sid):
    return api(cfg, "GET", f"/servers/{sid}")


def server_stats(cfg, sid):
    return api(cfg, "GET", f"/servers/{sid}/resources")


def power(cfg, sid, action):
    log.info("[%s] POWER %s", sid, action)
    api(cfg, "POST", f"/servers/{sid}/power", body={"signal": action})


def send_cmd(cfg, sid, command):
    log.info("[%s] CMD %s", sid, command)
    api(cfg, "POST", f"/servers/{sid}/command", body={"command": command})


def tail_log(cfg, sid, lines=80):
    """Pull last N lines of /logs/latest.log. Uses /files/download (signed wings URL)
    because /files/contents rejects large logs with FileSizeTooLargeException (400)."""
    try:
        # Get signed wings URL
        resp = api(cfg, "GET", f"/servers/{sid}/files/download",
                   params="?file=" + urllib.parse.quote("/logs/latest.log"))
        url = resp.get("attributes", {}).get("url")
        if not url:
            return ""
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = r.read().decode("utf-8", errors="replace")
        return "\n".join(data.splitlines()[-lines:])
    except Exception as e:
        log.warning("tail_log failed: %s", e); return ""


def parse_player_count(cfg, sid):
    """Send `list` and parse 'Players Online: N/MAX' from log tail."""
    try:
        send_cmd(cfg, sid, "list")
    except Exception as e:
        log.warning("list cmd failed: %s", e); return None
    time.sleep(2)
    txt = tail_log(cfg, sid, lines=15)
    m = re.search(r"Players Online:\s*(\d+)/(\d+)", txt)
    if m: return int(m.group(1))
    m = re.search(r"There are (\d+) of a max of \d+ players online", txt)
    if m: return int(m.group(1))
    return None


def discord_alert(cfg, title, msg, color=0xE74C3C):
    hook = cfg.get("discord_webhook")
    if not hook: return
    body = json.dumps({
        "embeds": [{"title": title, "description": msg[:3800], "color": color,
                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}]
    }).encode()
    try:
        req = urllib.request.Request(hook, data=body, method="POST",
                                     headers={"Content-Type": "application/json",
                                              "User-Agent": "ptero-monitor"})
        urllib.request.urlopen(req, timeout=10).read()
    except Exception as e:
        log.warning("discord alert failed: %s", e)


# --- restart sequence ---

def _tellraw(cfg, sid, text, color="gold", bold=True):
    # NOTE: tellraw does NOT echo to latest.log — can't be verified.
    # We use `say` everywhere we need verification (warnings, etc.). This is kept
    # only for cosmetic confirmations where verification doesn't matter.
    payload = json.dumps({"text": text, "color": color, "bold": bold})
    send_cmd(cfg, sid, f"tellraw @a {payload}")


def _say(cfg, sid, formatted_text):
    """Send a `say` — logs as `[Server] ...`, grep-verifiable. Use §-formatting codes."""
    send_cmd(cfg, sid, f"say {formatted_text}")


def _log_mtime(cfg, sid):
    """Get mtime epoch of /logs/latest.log via files/list. Returns 0 on failure."""
    try:
        params = "?directory=" + urllib.parse.quote("/logs")
        data = api(cfg, "GET", f"/servers/{sid}/files/list", params=params)
        for f in data.get("data", []):
            a = f.get("attributes", {})
            if a.get("name") == "latest.log":
                import datetime
                ts = a.get("modified_at", "")
                if ts:
                    return datetime.datetime.fromisoformat(ts.replace("Z","+00:00")).timestamp()
    except Exception as e:
        log.warning("log mtime fetch failed: %s", e)
    return 0


def _wait_for_clean_stop(cfg, sid, max_wait=90, stall_threshold=20):
    """Wait for server to reach 'offline'. Returns True on clean stop, False if stuck.

    Polls state every 2s. If state stays in 'stopping' AND the log mtime hasn't
    advanced for `stall_threshold` seconds, declares it stuck (JVM hung, not
    just slow-saving). Hard ceiling at `max_wait` seconds.
    """
    start = time.time()
    last_log_mtime = _log_mtime(cfg, sid)
    last_progress = time.time()
    log.info("[%s] waiting for offline (max %ds, stall threshold %ds)", sid, max_wait, stall_threshold)
    while time.time() - start < max_wait:
        time.sleep(2)
        st = server_stats(cfg, sid).get("attributes", {}).get("current_state")
        if st == "offline":
            log.info("[%s] reached offline after %.1fs", sid, time.time() - start)
            return True
        cur_mtime = _log_mtime(cfg, sid)
        if cur_mtime > last_log_mtime:
            last_log_mtime = cur_mtime
            last_progress = time.time()
            log.info("[%s] state=%s, log still writing (mtime advanced)", sid, st)
        else:
            stalled_for = time.time() - last_progress
            log.info("[%s] state=%s, log idle %.0fs", sid, st, stalled_for)
            if stalled_for >= stall_threshold and st == "stopping":
                log.warning("[%s] log idle %.0fs while stopping — JVM appears hung", sid, stalled_for)
                return False
    log.warning("[%s] hit max_wait=%ds without reaching offline", sid, max_wait)
    return False


def safe_restart(cfg, sid, reason="scheduled maintenance",
                 warnings=(30, 15, 5), final_seconds=30,
                 kick_msg="Server restarting — back in ~60 seconds."):
    """Full safe restart with warnings, save, kick, stop, stuck-detect, start.

    warnings: tuple of minutes (descending). Pass () to skip warnings.
    """
    log.info("[%s] safe_restart begin: %s", sid, reason)
    discord_alert(cfg, "🔄 Restart sequence starting",
                  f"Server `{sid}` — {reason}\nWarnings: {warnings}", color=0xF1C40F)

    sched = list(warnings)
    if sched:
        _say(cfg, sid, f"§6[Server] §eRestart in {sched[0]} minutes — {reason}.")
        for i in range(len(sched) - 1):
            sleep_min = sched[i] - sched[i + 1]
            log.info("[%s] sleeping %dm until next warning (%dm)", sid, sleep_min, sched[i + 1])
            time.sleep(sleep_min * 60)
            _say(cfg, sid, f"§6[Server] §eRestart in {sched[i + 1]} minutes.")
        last = sched[-1]
        wait = last * 60 - final_seconds
        if wait > 0:
            log.info("[%s] sleeping %ds until final %ds warning", sid, wait, final_seconds)
            time.sleep(wait)
        _say(cfg, sid, f"§c[Server] §lRESTART IN {final_seconds} SECONDS — SAVE NOW")
        time.sleep(final_seconds)

    log.info("[%s] save-all + save-off + kick", sid)
    send_cmd(cfg, sid, "save-all flush")
    time.sleep(3)
    send_cmd(cfg, sid, "save-off")
    time.sleep(1)
    send_cmd(cfg, sid, f"kick @a {kick_msg}")
    time.sleep(2)

    log.info("[%s] sending stop", sid)
    power(cfg, sid, "stop")
    if not _wait_for_clean_stop(cfg, sid):
        log.warning("[%s] stop did not complete cleanly — issuing kill", sid)
        discord_alert(cfg, "⚠ Server stuck stopping",
                      f"Server `{sid}` did not stop cleanly. Sending KILL.",
                      color=0xE67E22)
        power(cfg, sid, "kill")
        for _ in range(20):
            time.sleep(1)
            st = server_stats(cfg, sid).get("attributes", {}).get("current_state")
            if st == "offline":
                break
        else:
            log.error("[%s] still not offline after kill — aborting auto-start", sid)
            discord_alert(cfg, "❌ Restart FAILED",
                          f"Server `{sid}` still not offline after kill. Manual intervention required.",
                          color=0xE74C3C)
            return False
        log.info("[%s] offline after kill", sid)

    log.info("[%s] starting", sid)
    power(cfg, sid, "start")

    for i in range(60):
        time.sleep(5)
        st = server_stats(cfg, sid).get("attributes", {}).get("current_state")
        if st == "running":
            log.info("[%s] running again after %ds", sid, (i + 1) * 5)
            discord_alert(cfg, "✅ Server back online",
                          f"Server `{sid}` is `running` again.",
                          color=0x2ECC71)
            return True
        if i % 6 == 0:
            log.info("[%s] waiting for start... state=%s", sid, st)
    log.error("[%s] did not reach 'running' in 5 minutes", sid)
    discord_alert(cfg, "⚠ Server slow to start",
                  f"Server `{sid}` not running after 5 minutes. Last state: `{st}`.",
                  color=0xE67E22)
    return False


# --- monitor loop ---

def monitor_loop(cfg):
    interval = cfg.get("poll_interval_sec", 60)
    headroom_bytes = cfg.get("ram_headroom_mb", 1024) * 1024 * 1024
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    log.info("monitor starting (interval=%ds, headroom=%dMB, servers=%d)",
             interval, cfg["ram_headroom_mb"], len(cfg["servers"]))

    while True:
        for s in cfg["servers"]:
            sid, name = s["id"], s.get("name", s["id"])
            try:
                info = server_info(cfg, sid).get("attributes", {})
                limit_mb = info.get("limits", {}).get("memory") or 0
                limit_bytes = limit_mb * 1024 * 1024
                stats = server_stats(cfg, sid).get("attributes", {})
                state = stats.get("current_state")
                used = stats.get("resources", {}).get("memory_bytes", 0)
                if state != "running" or limit_bytes == 0:
                    log.info("[%s/%s] state=%s used=%dMB limit=%dMB (skip)",
                             sid, name, state, used // 1048576, limit_mb)
                    continue

                free_bytes = limit_bytes - used
                free_mb = free_bytes // 1048576
                log.info("[%s/%s] mem=%dMB/%dMB free=%dMB",
                         sid, name, used // 1048576, limit_mb, free_mb)

                cd_file = STATE_DIR / f"cooldown-{sid}"
                if cd_file.exists() and (time.time() - cd_file.stat().st_mtime) < 1800:
                    continue

                if free_bytes < headroom_bytes:
                    players = parse_player_count(cfg, sid)
                    log.warning("[%s/%s] RAM low: free=%dMB < %dMB headroom; players=%s",
                                sid, name, free_mb, cfg["ram_headroom_mb"], players)
                    discord_alert(cfg, "⚠ RAM low — triggering restart",
                                  f"Server `{name}` (`{sid}`)\nUsed: {used // 1048576} MB / {limit_mb} MB\n"
                                  f"Free: {free_mb} MB < {cfg['ram_headroom_mb']} MB headroom\n"
                                  f"Players online: {players}",
                                  color=0xE67E22)
                    cd_file.touch()
                    if players and players > 0:
                        safe_restart(cfg, sid, reason="memory low — restarting to keep server stable")
                    else:
                        safe_restart(cfg, sid, reason="memory low (no players)", warnings=(),
                                     kick_msg="Server restarting.")
            except Exception as e:
                log.exception("[%s] monitor cycle error: %s", sid, e)
        time.sleep(interval)


# --- cli ---

def cmd_status(cfg, sid_arg=None):
    targets = [s for s in cfg["servers"] if not sid_arg or s["id"] == sid_arg]
    for s in targets:
        info = server_info(cfg, s["id"]).get("attributes", {})
        stats = server_stats(cfg, s["id"]).get("attributes", {})
        limit_mb = info.get("limits", {}).get("memory") or 0
        used = stats.get("resources", {}).get("memory_bytes", 0) // 1048576
        state = stats.get("current_state")
        players = parse_player_count(cfg, s["id"]) if state == "running" else None
        print(f"{s['id']} {s.get('name','')}  state={state}  mem={used}/{limit_mb} MB  players={players}")


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    cfg = load_config()
    cmd = sys.argv[1]
    if cmd == "monitor":
        monitor_loop(cfg)
    elif cmd == "restart":
        sid = sys.argv[2]
        warnings = (30, 15, 5)
        reason = "scheduled maintenance"
        i = 3
        while i < len(sys.argv):
            if sys.argv[i] == "--warnings":
                warnings = tuple(int(x) for x in sys.argv[i + 1].split(",") if x)
                i += 2
            elif sys.argv[i] == "--reason":
                reason = sys.argv[i + 1]; i += 2
            else:
                i += 1
        ok = safe_restart(cfg, sid, reason=reason, warnings=warnings)
        sys.exit(0 if ok else 1)
    elif cmd == "restart-empty":
        sid = sys.argv[2]
        ok = safe_restart(cfg, sid, reason="quick restart", warnings=(),
                          kick_msg="Server restarting.")
        sys.exit(0 if ok else 1)
    elif cmd == "status":
        cmd_status(cfg, sys.argv[2] if len(sys.argv) > 2 else None)
    else:
        print("Unknown:", cmd); sys.exit(2)


if __name__ == "__main__":
    main()
