#!/usr/bin/env python3
"""
Wave watchdog — companion to templates/wave_status_tracker.py.

Runs every 15 min via cron during multi-hour parallel-subagent waves.
Reads /root/<project>/status/<wave>.json files written by the tracker,
detects crashes (stale heartbeat), and prints RESUME NEEDED lines so
the parent cron tick can re-dispatch with resume-context.

Key design: which waves are "active" (tracked) is READ FROM
/root/<project>/active-waves.json — the parent updates that file when
dispatching a new wave and when merging a completed one. The watchdog
never hardcodes wave labels; that lets the parent add/remove tracked
waves without editing this script.

Customize per project:
  - STATE_DIR, STATUS_DIR paths
  - BASE_COMMIT (or make it a config file read)
  - STALE_MIN threshold (20 is a good default for 30-min-plus subagent tasks)
  - Fleet-status shell command (project-specific)

Reference implementation from the VonixGuardian overnight session
(2026-07-03). See references/file-backed-wave-status-tracker.md for
the full pattern.
"""
from __future__ import annotations
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = "/root/DEV/VonixGuardian"                   # customize
STATE_DIR = Path("/root/vg-overnight")             # customize
STATUS_DIR = STATE_DIR / "status"
DONE_FLAG = STATE_DIR / "DONE"
BASE_COMMIT = "2557a2e"                            # customize per wave family
STALE_MIN = 20


def load_active_waves():
    """Read <STATE_DIR>/active-waves.json — list of {label, branch, worktree}.
    Empty list = nothing to watch (still emit DONE + fleet lines)."""
    p = STATE_DIR / "active-waves.json"
    if not p.exists():
        return []
    try:
        return json.loads(p.read_text())
    except Exception:
        return []


def sh(cmd, cwd=None, timeout=30):
    try:
        r = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True,
                           text=True, timeout=timeout)
        return r.stdout.strip(), r.returncode
    except Exception as e:
        return f"ERR: {e}", 1


def done_check():
    if DONE_FLAG.exists():
        print("✅ Overnight complete — DONE flag detected. Watchdog should be removed.")
        sys.exit(0)


def load_status(wave: str):
    p = STATUS_DIR / f"{wave}.json"
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text())
    except Exception:
        return None


def main():
    done_check()

    now_ts = int(time.time())
    now_iso = datetime.now(timezone.utc).strftime("%H:%M:%S UTC")

    print(f"# Wave watchdog — {now_iso}")
    print("")

    active_waves = load_active_waves()
    if not active_waves:
        print("## Wave subagents")
        print("(none in-flight — nothing to watch)")
    else:
        print("## Wave subagents in flight")

    crashed_waves = []
    for entry in active_waves:
        label = entry["label"]
        branch = entry["branch"]
        wt = entry["worktree"]
        status = load_status(label)
        commits_ahead, _ = sh(
            f"git -C {REPO} rev-list --count {BASE_COMMIT}..{branch} 2>/dev/null "
            f"|| echo 0", timeout=10)

        if status is None:
            head, _ = sh(f"git -C {wt} rev-parse --short HEAD", timeout=10)
            dirty, _ = sh(f"git -C {wt} status --short | wc -l", timeout=10)
            print(f"- **{label}** 🟡 no status yet — {commits_ahead} commit(s) "
                  f"ahead, dirty={dirty}, head=`{head}` "
                  f"(may not have called wave_status_tracker init)")
            continue

        plan = status.get("plan", [])
        done = [t for t in plan if t["status"] == "done"]
        inflight = [t for t in plan if t["status"] == "in_progress"]
        pending = [t for t in plan if t["status"] == "pending"]
        skipped = [t for t in plan if t["status"] == "skipped"]
        total = len(plan)

        hb_age = now_ts - int(status.get("heartbeat_ts", 0))
        cur = status.get("current_task_id") or "-"
        cur_title = ""
        if cur and cur != "-":
            match = next((t for t in plan if t["id"] == cur), None)
            cur_title = match["title"][:50] if match else ""

        if len(done) + len(skipped) == total:
            icon = "🟩 COMPLETE"
        elif hb_age > STALE_MIN * 60:
            icon = "🔴 CRASHED"
            crashed_waves.append(label)
        elif inflight:
            icon = "🟢 in-flight"
        else:
            icon = "🟡 idle"

        print(f"- **{label}** {icon} — {len(done)}/{total} tasks done, "
              f"heartbeat {hb_age}s ago, current={cur} ({cur_title}), "
              f"{commits_ahead} commit(s) ahead")
        if inflight:
            for t in inflight:
                note = f" — {t['note'][:60]}" if t.get("note") else ""
                print(f"    … in-flight: {t['id']} {t['title']}{note}")
        if icon.startswith("🔴"):
            print(f"    RESUME NEEDED: {label} (branch {branch}, worktree {wt})")

    print("")
    print("## Fleet (customize this section for your project)")
    # Example: replace with your project's fleet-status command.
    fleet_out, _ = sh("echo '(project-specific fleet check goes here)'", timeout=30)
    for line in fleet_out.splitlines()[:10]:
        print(f"    {line}")

    print("")
    if crashed_waves:
        print("## ⚠️ ACTION NEEDED")
        print(f"Crashed waves: {', '.join(crashed_waves)}")
        print("For each, run:")
        print(f"  <STATE_DIR>/wave_status_tracker.py resume-context <wave>")
        print("Then re-dispatch a subagent with the original prompt +")
        print("the resume-context output prepended.")
    else:
        print("## Status")
        print("All waves progressing or complete.")


if __name__ == "__main__":
    main()
