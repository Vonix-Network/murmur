#!/usr/bin/env python3
"""
vg_wave_status — small CLI subagents use to declare + track their task list
during multi-hour parallel builds. Reference implementation from the
VonixGuardian overnight session (2026-07-03).

Design:
  - One JSON file per wave at <STATUS_DIR>/<wave>.json
  - Immutable "plan": ordered list of tasks declared once at init
  - Mutable "current_task_id", "current_note", per-task status
  - "heartbeat_ts" refreshed on every state-modifying call
  - Atomic writes (tmpfile + rename) so a crash can't leave a torn file

CLI (see the parent skill's references/file-backed-wave-status-tracker.md):
  init <wave> --plan-json <path> --worktree <path> --branch <branch>
  start <wave> <task_id> [--note "..."]
  complete <wave> <task_id> [--note "..."]
  skip <wave> <task_id> --reason "..."
  note <wave> "<text>"
  heartbeat <wave>
  show <wave>
  resume-context <wave>    # prints "already done + next up" for re-dispatch
  list                      # all waves

CUSTOMIZE:
  - Change STATUS_DIR to a per-project path (default /root/vg-overnight/status).
  - No other changes needed for a different project.
"""
from __future__ import annotations
import argparse
import json
import sys
import time
from pathlib import Path

STATUS_DIR = Path("/root/vg-overnight/status")
STATUS_DIR.mkdir(parents=True, exist_ok=True)


def path_for(wave: str) -> Path:
    safe = wave.replace("/", "_").replace("..", "_")
    return STATUS_DIR / f"{safe}.json"


def load(wave: str) -> dict:
    p = path_for(wave)
    if not p.exists():
        sys.exit(f"no status file for wave '{wave}' — call `init` first")
    return json.loads(p.read_text())


def save(wave: str, state: dict) -> None:
    p = path_for(wave)
    state["heartbeat_ts"] = int(time.time())
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, indent=2))
    tmp.replace(p)


def cmd_init(args) -> None:
    plan_raw = json.loads(Path(args.plan_json).read_text())
    if not isinstance(plan_raw, list) or not all(
            isinstance(x, dict) and "id" in x and "title" in x for x in plan_raw):
        sys.exit("plan-json must be a list of {id, title} objects")
    now = int(time.time())
    state = {
        "wave": args.wave,
        "worktree": args.worktree,
        "branch": args.branch,
        "plan": [
            {"id": t["id"], "title": t["title"], "status": "pending", "note": ""}
            for t in plan_raw
        ],
        "current_task_id": None,
        "current_note": "",
        "started_ts": now,
        "heartbeat_ts": now,
        "history": [{"ts": now, "task_id": None, "event": "init"}],
    }
    save(args.wave, state)
    print(f"initialized wave '{args.wave}' with {len(plan_raw)} tasks")


def cmd_start(args) -> None:
    st = load(args.wave)
    task = next((t for t in st["plan"] if t["id"] == args.task_id), None)
    if task is None:
        sys.exit(f"no task '{args.task_id}' in plan")
    if task["status"] == "done":
        sys.exit(f"task '{args.task_id}' is already done — cannot start")
    # If a previous task was in_progress, revert it to pending (subagent moved on)
    for t in st["plan"]:
        if t["status"] == "in_progress" and t["id"] != args.task_id:
            t["status"] = "pending"
    task["status"] = "in_progress"
    if args.note:
        task["note"] = args.note
    st["current_task_id"] = args.task_id
    st["current_note"] = args.note or ""
    st["history"].append({
        "ts": int(time.time()), "task_id": args.task_id,
        "event": "start", "note": args.note or ""
    })
    save(args.wave, st)
    print(f"started {args.task_id}")


def cmd_complete(args) -> None:
    st = load(args.wave)
    task = next((t for t in st["plan"] if t["id"] == args.task_id), None)
    if task is None:
        sys.exit(f"no task '{args.task_id}' in plan")
    task["status"] = "done"
    if args.note:
        task["note"] = args.note
    if st["current_task_id"] == args.task_id:
        st["current_task_id"] = None
        st["current_note"] = ""
    st["history"].append({
        "ts": int(time.time()), "task_id": args.task_id,
        "event": "complete", "note": args.note or ""
    })
    save(args.wave, st)
    print(f"completed {args.task_id}")


def cmd_skip(args) -> None:
    st = load(args.wave)
    task = next((t for t in st["plan"] if t["id"] == args.task_id), None)
    if task is None:
        sys.exit(f"no task '{args.task_id}' in plan")
    task["status"] = "skipped"
    task["note"] = args.reason
    if st["current_task_id"] == args.task_id:
        st["current_task_id"] = None
        st["current_note"] = ""
    st["history"].append({
        "ts": int(time.time()), "task_id": args.task_id,
        "event": "skip", "note": args.reason
    })
    save(args.wave, st)
    print(f"skipped {args.task_id}")


def cmd_note(args) -> None:
    st = load(args.wave)
    st["current_note"] = args.text
    st["history"].append({
        "ts": int(time.time()),
        "task_id": st.get("current_task_id"),
        "event": "note", "note": args.text
    })
    save(args.wave, st)
    print("noted")


def cmd_heartbeat(args) -> None:
    st = load(args.wave)
    save(args.wave, st)
    print("beat")


def cmd_show(args) -> None:
    st = load(args.wave)
    print(json.dumps(st, indent=2))


def cmd_resume_context(args) -> None:
    """Compact block for re-dispatch prompt prepending."""
    st = load(args.wave)
    done = [t for t in st["plan"] if t["status"] == "done"]
    skipped = [t for t in st["plan"] if t["status"] == "skipped"]
    inflight = [t for t in st["plan"] if t["status"] == "in_progress"]
    pending = [t for t in st["plan"] if t["status"] == "pending"]
    print(f"WAVE {st['wave']} — resume context")
    print(f"worktree: {st['worktree']}")
    print(f"branch:   {st['branch']}")
    print("")
    if done:
        print(f"ALREADY COMPLETED ({len(done)}):")
        for t in done:
            print(f"  ✓ {t['id']}: {t['title']}"
                  + (f"    note: {t['note']}" if t.get("note") else ""))
    if skipped:
        print(f"SKIPPED ({len(skipped)}):")
        for t in skipped:
            print(f"  - {t['id']}: {t['title']}    reason: {t.get('note','')}")
    if inflight:
        print(f"WAS IN-FLIGHT ({len(inflight)}) — verify state before resuming:")
        for t in inflight:
            print(f"  … {t['id']}: {t['title']}"
                  + (f"    note: {t['note']}" if t.get("note") else ""))
    if pending:
        print(f"STILL TO DO ({len(pending)}):")
        for t in pending:
            print(f"  ○ {t['id']}: {t['title']}")
    print("")
    print(f"last heartbeat: {int(time.time()) - st['heartbeat_ts']}s ago")


def cmd_list(args) -> None:
    files = sorted(STATUS_DIR.glob("*.json"))
    if not files:
        print("(no waves initialized)")
        return
    for f in files:
        try:
            st = json.loads(f.read_text())
            done = sum(1 for t in st["plan"] if t["status"] == "done")
            total = len(st["plan"])
            age = int(time.time()) - st.get("heartbeat_ts", 0)
            cur = st.get("current_task_id") or "-"
            print(f"{st['wave']:20s}  {done:3d}/{total:3d} done  "
                  f"current={cur}  heartbeat_age={age}s")
        except Exception as e:
            print(f"{f.name}  [unreadable: {e}]")


def main() -> None:
    ap = argparse.ArgumentParser(description="Wave status tracker")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init"); p.add_argument("wave"); p.add_argument("--plan-json", required=True); p.add_argument("--worktree", required=True); p.add_argument("--branch", required=True); p.set_defaults(fn=cmd_init)
    p = sub.add_parser("start"); p.add_argument("wave"); p.add_argument("task_id"); p.add_argument("--note", default=""); p.set_defaults(fn=cmd_start)
    p = sub.add_parser("complete"); p.add_argument("wave"); p.add_argument("task_id"); p.add_argument("--note", default=""); p.set_defaults(fn=cmd_complete)
    p = sub.add_parser("skip"); p.add_argument("wave"); p.add_argument("task_id"); p.add_argument("--reason", required=True); p.set_defaults(fn=cmd_skip)
    p = sub.add_parser("note"); p.add_argument("wave"); p.add_argument("text"); p.set_defaults(fn=cmd_note)
    p = sub.add_parser("heartbeat"); p.add_argument("wave"); p.set_defaults(fn=cmd_heartbeat)
    p = sub.add_parser("show"); p.add_argument("wave"); p.set_defaults(fn=cmd_show)
    p = sub.add_parser("resume-context"); p.add_argument("wave"); p.set_defaults(fn=cmd_resume_context)
    p = sub.add_parser("list"); p.set_defaults(fn=cmd_list)

    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
