#!/usr/bin/env python3
"""
Announced Pterodactyl maintenance restart with branded countdown tellraws.

Industry-grade pattern: single subprocess orchestrates the entire window
(announcements + final restart + post-boot verify), so:
  * one PID = one kill switch
  * one log = one source of truth
  * no cron-scheduler clock drift across the window
  * credentials loaded once into env, not 5+ times across cron sessions
  * announcement spacing is sleep-driven (monotonic), not wall-clock cron

Hermes launch rules:
  * Launch this script DIRECTLY. Do NOT wrap it in `exec > logfile`.
    Redirecting away stdout/stderr makes Hermes report
    "exited (exit code None)" while the countdown is still alive.
  * Keep stdout attached. This script heartbeats every --heartbeat-secs
    so the Hermes background pipe stays live across long waits.
  * Use --log for a durable tail-able artifact. Default:
    /tmp/<server-id>-announce-window.log
  * Use --status-file for a machine-readable liveness JSON. Default:
    /tmp/<server-id>-announce-window.status.json
  * IF Hermes later says the process exited with code None, check
    the PID + status file + log BEFORE reacting. A live PID means
    the window is still running. Do NOT relaunch.

Usage:
  ./announce_restart.py --server-id b2add802 --minutes 15 \\
                        [--reason "VG 1.0.3 deploy"] \\
                        [--marks 15,10,5,3,2,1,0]

Env required:
  PTERODACTYL_PANEL_URL        (e.g. https://panel.thegamehosting.com)
  PTERODACTYL_CLIENT_API_KEY   (Client API key — falls back to PTERODACTYL_API_KEY)

Background-launch pattern from a Hermes session:
  terminal(
    command='/root/.hermes/skills/devops/pterodactyl-game-server-ops/scripts/'
            'announce_restart.py --server-id <id> --minutes 15 --reason "<why>"',
    background=True,
    notify_on_complete=True,
  )
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request

UA = "vonix-announce-restart/1.1 (curl/8.5.0 compat)"

# Standard Vonix countdown schedule, in minutes-before-restart.
# 15-minute player-present default is 15/10/5/3/2/1 then T-0 restart.
SCHEDULE_30 = [30, 15, 5, 1, 0]
SCHEDULE_15 = [15, 10, 5, 3, 2, 1, 0]
SCHEDULE_10 = [10, 5, 1, 0]
SCHEDULE_5 = [5, 1, 0]
SCHEDULE_2 = [2, 1, 0]

_LOG_FH = None
_STATUS_PATH: str | None = None
_STATUS_EXTRA: dict = {}


def panel_url() -> str:
    u = os.environ.get("PTERODACTYL_PANEL_URL", "").rstrip("/")
    if not u:
        sys.exit("PTERODACTYL_PANEL_URL not set")
    return u


def api_key() -> str:
    k = (
        os.environ.get("PTERODACTYL_CLIENT_API_KEY")
        or os.environ.get("PTERODACTYL_API_KEY")
        or ""
    )
    if not k:
        sys.exit("PTERODACTYL_CLIENT_API_KEY not set")
    return k


def configure_outputs(log_path: str, status_path: str) -> None:
    global _LOG_FH, _STATUS_PATH
    parent = os.path.dirname(log_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    status_parent = os.path.dirname(status_path)
    if status_parent:
        os.makedirs(status_parent, exist_ok=True)
    _LOG_FH = open(log_path, "a", encoding="utf-8", buffering=1)
    _STATUS_PATH = status_path


def write_status(label: str, remaining_s: float | None = None, **extra) -> None:
    if not _STATUS_PATH:
        return
    payload = {
        "pid": os.getpid(),
        "alive": True,
        "label": label,
        "remaining_s": None if remaining_s is None else round(remaining_s, 1),
        "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        **_STATUS_EXTRA,
        **extra,
    }
    tmp = _STATUS_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, separators=(",", ":"))
        fh.write("\n")
    os.replace(tmp, _STATUS_PATH)


def log(msg: str) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    if _LOG_FH is not None:
        _LOG_FH.write(line + "\n")
        _LOG_FH.flush()


def request(method: str, path: str, body: dict | None = None) -> tuple[int, str]:
    url = f"{panel_url()}/api/client{path}"
    data = json.dumps(body).encode() if body is not None else None
    headers = {
        "Authorization": f"Bearer {api_key()}",
        "Accept": "application/json",
        "User-Agent": UA,
    }
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")
    except urllib.error.URLError as e:
        return -1, str(e)
    except (TimeoutError, OSError) as e:
        # Read-side timeouts (e.g. ssl.read) escape URLError. Caller MUST handle
        # `code <= 0` as a soft failure rather than crashing the countdown.
        return -1, f"socket-error: {e}"
    except Exception as e:  # pylint: disable=broad-except
        # Last-resort safety net: keep the announce loop alive on unexpected
        # transport errors. A single failed mark must not abort the whole
        # restart — the next mark will retry and `state()` polling falls back.
        return -1, f"unexpected-error: {type(e).__name__}: {e}"


def send_console(server_id: str, command: str) -> None:
    code, body = request(
        "POST", f"/servers/{server_id}/command", {"command": command}
    )
    log(f"console-send HTTP {code} :: {command[:60]}")
    if code not in (200, 204):
        log(f"  body: {body[:200]}")


def power(server_id: str, signal: str) -> None:
    code, body = request(
        "POST", f"/servers/{server_id}/power", {"signal": signal}
    )
    log(f"power-{signal} HTTP {code}")
    if code not in (200, 204):
        log(f"  body: {body[:200]}")


def state(server_id: str) -> str:
    code, body = request("GET", f"/servers/{server_id}/resources", None)
    if code != 200:
        return f"<HTTP {code}>"
    try:
        d = json.loads(body)
        return d["attributes"]["current_state"]
    except Exception:
        return "<parse-error>"


def tellraw(server_id: str, body_text: str, body_color: str = "yellow") -> None:
    """
    Branded Vonix announcement — aqua-bold [Hermes Agent] prefix, configurable body.
    """
    payload = json.dumps(
        {
            "text": "[Hermes Agent] ",
            "color": "aqua",
            "bold": True,
            "extra": [
                {"text": body_text, "color": body_color, "bold": False}
            ],
        },
        separators=(",", ":"),
    )
    send_console(server_id, f"tellraw @a {payload}")


def announcement_text(
    mins_remaining: int,
    reason: str | None,
    signal: str = "restart",
) -> tuple[str, str]:
    """Return (body_text, color). Color escalates as we approach T-0."""
    suffix = f" ({reason})" if reason else ""
    shutdown = signal == "stop"
    action = "shutdown" if shutdown else "restart"
    if mins_remaining >= 10:
        return f"Maintenance {action} in {mins_remaining} minutes.{suffix}", "yellow"
    if mins_remaining >= 5:
        return (
            f"Maintenance {action} in {mins_remaining} minutes — find a safe spot.{suffix}",
            "gold",
        )
    if mins_remaining >= 2:
        return (
            f"Maintenance {action} in {mins_remaining} minutes — stop critical work.{suffix}",
            "gold",
        )
    if mins_remaining == 1:
        verb = "Shutting down" if shutdown else "Restart"
        return f"{verb} in 1 MINUTE. Log out or land safely now.{suffix}", "red"
    return (
        f"{'Shutting down NOW. Server will stay offline for backup.' if shutdown else 'Restarting NOW.'}{suffix}",
        "red",
    )


def pick_schedule(minutes: int) -> list[int]:
    if minutes >= 30:
        return SCHEDULE_30
    if minutes >= 15:
        return SCHEDULE_15
    if minutes >= 10:
        return SCHEDULE_10
    if minutes >= 5:
        return SCHEDULE_5
    if minutes >= 2:
        return SCHEDULE_2
    return [1, 0] if minutes >= 1 else [0]


def sleep_until(deadline: float, label: str, heartbeat_secs: int) -> None:
    """Sleep in short chunks so Hermes keeps a live stdout pipe."""
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return
        chunk = min(float(heartbeat_secs), remaining)
        log(
            f"heartbeat alive pid={os.getpid()} "
            f"sleep {chunk:.1f}s remaining {remaining:.1f}s until {label}"
        )
        write_status(label, remaining_s=remaining, next_mark=label)
        time.sleep(chunk)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--server-id", required=True)
    ap.add_argument("--minutes", type=int, required=True,
                    help="Total window length from T-N to T-0.")
    ap.add_argument("--reason", default=None,
                    help="Optional short reason appended in parens.")
    ap.add_argument("--marks", default=None,
                    help="Optional comma-separated minutes remaining "
                         "(e.g. 15,10,5,3,2,1,0). Overrides --minutes schedule.")
    ap.add_argument("--signal", default="restart",
                    choices=["restart", "stop", "kill"],
                    help="Final power signal (default: restart).")
    ap.add_argument("--no-verify", action="store_true",
                    help="Skip post-restart state polling.")
    ap.add_argument("--stuck-stop-secs", type=int, default=120,
                    help="If --signal restart hangs in `stopping` for this many "
                         "seconds, force-kill and recover with start (default: 120).")
    ap.add_argument("--log", default=None,
                    help="Durable log path. Default: /tmp/<server-id>-announce-window.log")
    ap.add_argument("--status-file", default=None,
                    help="Liveness JSON path. Default: "
                         "/tmp/<server-id>-announce-window.status.json")
    ap.add_argument("--heartbeat-secs", type=int, default=15,
                    help="Stdout heartbeat interval during waits (default: 15).")
    args = ap.parse_args()

    sid = args.server_id
    mins = args.minutes
    if mins < 1:
        sys.exit("--minutes must be >= 1")
    if args.heartbeat_secs < 1:
        sys.exit("--heartbeat-secs must be >= 1")

    if args.marks:
        try:
            marks = [int(x.strip()) for x in args.marks.split(",") if x.strip() != ""]
        except ValueError:
            sys.exit("--marks must be comma-separated integers")
        if not marks:
            sys.exit("--marks must contain at least one mark")
        if marks != sorted(marks, reverse=True):
            sys.exit("--marks must be descending minutes remaining")
        if marks[-1] != 0:
            marks.append(0)
        mins = marks[0]
        args.minutes = mins
    else:
        marks = pick_schedule(mins)
        if marks[0] != mins:
            marks = [mins] + [m for m in marks if m < mins]

    log_path = args.log or f"/tmp/{sid}-announce-window.log"
    status_path = args.status_file or f"/tmp/{sid}-announce-window.status.json"
    configure_outputs(log_path, status_path)
    _STATUS_EXTRA.update({
        "server_id": sid,
        "window_m": mins,
        "signal": args.signal,
        "marks": marks,
        "log": log_path,
        "reason": args.reason,
    })

    log(f"=== announced-restart server={sid} window={mins}m signal={args.signal} reason={args.reason!r}")
    log(f"countdown marks (minutes remaining): {marks}")
    log(f"pid={os.getpid()} log={log_path} status={status_path}")
    log("hermes: keep this stdout pipe attached; do not exec-redirect this process")
    log(f"initial state: {state(sid)}")
    write_status("starting", remaining_s=mins * 60)

    start = time.monotonic()
    target = start + mins * 60  # absolute T-0 deadline (monotonic — sleep drift safe)

    for m in marks:
        deadline = target - m * 60
        delay = deadline - time.monotonic()
        if delay > 0:
            sleep_until(deadline, f"T-{m}", args.heartbeat_secs)
        body, color = announcement_text(m, args.reason, args.signal)
        log(f"T-{m}: tellraw -> {body!r}")
        write_status(f"T-{m}", remaining_s=max(0.0, m * 60.0), last_mark=m)
        tellraw(sid, body, color)

    if args.signal == "stop":
        log("flushing world before shutdown")
        write_status("save-all", remaining_s=0)
        send_console(sid, "save-all flush")
        time.sleep(5)

    log("dispatching power signal")
    write_status("power", remaining_s=0)
    power(sid, args.signal)

    if args.no_verify:
        log("verify skipped (--no-verify)")
        write_status("done", remaining_s=0, verify="skipped")
        return 0

    if args.signal == "stop":
        poll_secs = 300
        log(f"polling for offline for {poll_secs}s")
        deadline = time.monotonic() + poll_secs
        last = None
        while time.monotonic() < deadline:
            remaining = deadline - time.monotonic()
            s = state(sid)
            if s != last:
                log(f"state: {s}")
                last = s
            write_status("polling", remaining_s=remaining, current_state=s)
            if s == "offline":
                log("server reached offline state")
                write_status("done", remaining_s=0, current_state=s, result="offline")
                return 0
            time.sleep(5)
        log(f"final state after timeout: {last}")
        write_status("timeout", remaining_s=0, current_state=last, result="timeout")
        return 0

    # Poll up to 300s — large modpacks (32GB heap, Cobblemon-style world saves)
    # commonly need 60-90s to even enter "stopping" before they reach "offline".
    # For --signal kill (terminal — does NOT auto-start), once we observe "offline"
    # we dispatch a "start" so the server actually comes back up.
    # For --signal restart, if "stopping" persists past --stuck-stop-secs (default 120s),
    # the server is stuck mid-shutdown (verified pattern on Otherworld/BMC5/FTB Architects/
    # Linggango under heavy Forge modpacks). We escalate: kill -> wait for offline -> start.
    poll_secs = 300
    kill_started = False
    stuck_kill_dispatched = False
    log(f"polling state for {poll_secs}s")
    deadline = time.monotonic() + poll_secs
    stopping_since: float | None = None
    last = None
    while time.monotonic() < deadline:
        remaining = deadline - time.monotonic()
        s = state(sid)
        if s != last:
            log(f"state: {s}")
            last = s
            if s == "stopping":
                stopping_since = time.monotonic()
            else:
                stopping_since = None
        write_status("polling", remaining_s=remaining, current_state=s)
        if s == "running":
            log("server reached running state")
            write_status("done", remaining_s=0, current_state=s, result="running")
            return 0
        if s == "offline" and args.signal == "kill" and not kill_started:
            log("kill complete (offline) — dispatching start to bring server back")
            power(sid, "start")
            kill_started = True
        # Stuck-stop watchdog: restart that hangs in "stopping" needs SIGKILL.
        if (
            s == "stopping"
            and args.signal == "restart"
            and not stuck_kill_dispatched
            and stopping_since is not None
            and (time.monotonic() - stopping_since) >= args.stuck_stop_secs
        ):
            log(
                f"stuck in stopping for >= {args.stuck_stop_secs}s — dispatching kill"
            )
            power(sid, "kill")
            stuck_kill_dispatched = True
            # After kill, when state flips to "offline" we'll dispatch start
            # via the kill-recovery branch below.
        if s == "offline" and stuck_kill_dispatched and not kill_started:
            log("kill complete after stuck stop (offline) — dispatching start")
            power(sid, "start")
            kill_started = True
        time.sleep(5)
    log(f"final state after timeout: {last}")
    write_status("timeout", remaining_s=0, current_state=last, result="timeout")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    finally:
        if _LOG_FH is not None:
            _LOG_FH.close()
