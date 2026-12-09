#!/usr/bin/env python3
"""
fleet_verify_boot.py — post-deploy boot confirmation across the Vonix fleet.

After a fleet deploy + restart, one call:

  fleet verify-boot --expect "VSU 1\\.6\\.0 \\(vonix_server_utilities\\)" \\
                    --reject ResolutionException

…confirms every server picked up the new mod with zero JPMS crashes. Replaces
having to dump 7× 200-500 KB latest.log files into the agent context window.

Per server:
  1. Pull /logs/latest.log (capped — Pterodactyl truncates at ~256 KB anyway,
     and we also tail-cap locally for safety).
  2. Optional: discard log lines whose `[DDMMMyyyy HH:MM:SS.fff]` prefix is
     older than now - --since-seconds. Lines lacking a timestamp are KEPT
     so multi-line stack traces still get matched.
  3. re.search(expect, content) → PASS-half.
  4. re.search(reject, content) for each --reject → any hit kills PASS.
  5. Report PASS/FAIL with the matched line snippet.

Exit non-zero if ANY server FAILed (so CI/scripts can gate on it).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from datetime import datetime, timezone
from typing import Iterable

# Make sibling pterolib.py importable regardless of cwd.
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pterolib import (  # noqa: E402
    Server,
    all_vonix_servers,
    api_get_text,
    discover_panels,
    emit,
    parallel_map,
    print_table,
)

DEFAULT_LOG = "/logs/latest.log"
DEFAULT_TAIL_BYTES = 512 * 1024     # 512 KB
MAX_TAIL_BYTES = 1024 * 1024        # hard cap 1 MB to avoid OOM in agent context
DEFAULT_TIMEOUT = 60

# Minecraft / Forge log line prefix: "[30Jun2026 14:23:45.678] [thread/LEVEL]..."
TS_RE = re.compile(r"^\[(\d{2})([A-Za-z]{3})(\d{4})\s+(\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,3}))?\]")
MONTHS = {m: i for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
     "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], start=1)}


def _parse_ts(line: str) -> float | None:
    """Return epoch seconds (assumed UTC) for an MC-style log line, or None."""
    m = TS_RE.match(line)
    if not m:
        return None
    d, mon, y, hh, mm, ss, ms = m.groups()
    mi = MONTHS.get(mon.title())
    if mi is None:
        return None
    try:
        dt = datetime(int(y), mi, int(d), int(hh), int(mm), int(ss),
                      int((ms or "0").ljust(3, "0")) * 1000, tzinfo=timezone.utc)
    except ValueError:
        return None
    return dt.timestamp()


def _apply_since(content: str, since_seconds: int) -> str:
    """Keep only lines newer than now-since_seconds (no-timestamp lines kept)."""
    cutoff = time.time() - since_seconds
    out: list[str] = []
    keep = True  # default for header / no-ts lines until we see a ts
    for line in content.splitlines(keepends=True):
        ts = _parse_ts(line)
        if ts is None:
            # multi-line continuation: inherit prior keep state
            if keep:
                out.append(line)
        else:
            keep = ts >= cutoff
            if keep:
                out.append(line)
    return "".join(out)


def _filter_servers(servers: list[Server], selector: str, name_filter: str | None) -> list[Server]:
    sel = (selector or "all").strip()
    if sel == "all":
        chosen = list(servers)
    elif "," in sel or len(sel) == 8:
        ids = {x.strip() for x in sel.split(",") if x.strip()}
        chosen = [s for s in servers if s.id in ids]
    else:
        # Treat as panel name
        chosen = [s for s in servers if s.panel.name == sel]
    if name_filter:
        nf = name_filter.lower()
        chosen = [s for s in chosen if nf in s.name.lower()]
    return chosen


def _snippet(content: str, match: re.Match) -> str:
    """Return the full line containing the regex match (trimmed)."""
    start = content.rfind("\n", 0, match.start()) + 1
    end = content.find("\n", match.end())
    if end < 0:
        end = len(content)
    return content[start:end].strip()


def _check_server(args_bundle: dict) -> dict:
    srv: Server = args_bundle["server"]
    expect_re: re.Pattern = args_bundle["expect_re"]
    reject_res: list[re.Pattern] = args_bundle["reject_res"]
    log_path: str = args_bundle["log_path"]
    tail_bytes: int = args_bundle["tail_bytes"]
    since_seconds: int | None = args_bundle["since_seconds"]
    timeout: int = args_bundle["timeout"]

    result: dict = {
        "panel": srv.panel.name,
        "sid": srv.id,
        "name": srv.name,
        "result": "FAIL",
        "matched_expect": "",
        "matched_rejects": [],
        "error": None,
    }

    text, err = api_get_text(srv.panel, srv.id, log_path, timeout=timeout)
    if err:
        result["error"] = f"cannot read log: {err}"
        return result

    if not text:
        result["error"] = "empty log"
        return result

    # Local tail cap (server already caps ~256 KB but be defensive)
    if len(text) > tail_bytes:
        text = text[-tail_bytes:]

    if since_seconds is not None:
        text = _apply_since(text, since_seconds)
        if not text.strip():
            result["error"] = f"no log lines in last {since_seconds}s"
            return result

    em = expect_re.search(text)
    if em:
        result["matched_expect"] = _snippet(text, em)

    for rr in reject_res:
        rm = rr.search(text)
        if rm:
            result["matched_rejects"].append({
                "pattern": rr.pattern,
                "line": _snippet(text, rm),
            })

    if em and not result["matched_rejects"]:
        result["result"] = "PASS"
    return result


def _truncate(s: str, n: int = 80) -> str:
    s = s.replace("\t", " ").replace("\n", " ")
    return s if len(s) <= n else s[: n - 1] + "…"


def main() -> int:
    p = argparse.ArgumentParser(
        description="Post-restart boot verification across the Vonix Pterodactyl fleet.")
    p.add_argument("--expect", required=True,
                   help="Regex that MUST appear in the log (PASS half).")
    p.add_argument("--reject", action="append", default=[],
                   help="Regex that must NOT appear. Repeatable (OR of patterns).")
    p.add_argument("--servers", default="all",
                   help="Selection: all | <panel-name> | comma-separated 8-char IDs.")
    p.add_argument("--filter", default=None,
                   help="Case-insensitive substring filter on server name.")
    p.add_argument("--log", default=DEFAULT_LOG,
                   help=f"Log file path on each server (default {DEFAULT_LOG}).")
    p.add_argument("--tail-bytes", type=int, default=DEFAULT_TAIL_BYTES,
                   help=f"Inspect only the last N bytes (default {DEFAULT_TAIL_BYTES}; "
                        f"capped at {MAX_TAIL_BYTES}).")
    p.add_argument("--since-seconds", type=int, default=None,
                   help="Only consider log lines whose timestamp is within the last N seconds.")
    p.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT,
                   help=f"HTTP timeout per server (default {DEFAULT_TIMEOUT}s).")
    p.add_argument("--max-workers", type=int, default=8,
                   help="Parallel HTTP workers (default 8).")
    p.add_argument("--json", action="store_true", help="Emit JSON instead of table.")
    args = p.parse_args()

    tail_bytes = max(1024, min(args.tail_bytes, MAX_TAIL_BYTES))

    try:
        expect_re = re.compile(args.expect)
    except re.error as e:
        print(f"ERROR: invalid --expect regex: {e}", file=sys.stderr)
        return 2
    reject_res: list[re.Pattern] = []
    for r in args.reject:
        try:
            reject_res.append(re.compile(r))
        except re.error as e:
            print(f"ERROR: invalid --reject regex {r!r}: {e}", file=sys.stderr)
            return 2

    panels = discover_panels()
    if not panels:
        print("ERROR: no panels configured", file=sys.stderr)
        return 1
    servers = all_vonix_servers(panels)
    chosen = _filter_servers(servers, args.servers, args.filter)
    if not chosen:
        print("ERROR: no servers matched selection", file=sys.stderr)
        return 1

    bundle_template = {
        "expect_re": expect_re,
        "reject_res": reject_res,
        "log_path": args.log,
        "tail_bytes": tail_bytes,
        "since_seconds": args.since_seconds,
        "timeout": args.timeout,
    }
    work = [{"server": s, **bundle_template} for s in chosen]

    results = parallel_map(_check_server, work, max_workers=args.max_workers)
    # Stable sort: panel, name
    results.sort(key=lambda r: (r["panel"], r["name"]))

    passes = sum(1 for r in results if r["result"] == "PASS")
    total = len(results)

    if args.json:
        out_obj = {
            "expect": args.expect,
            "reject": args.reject,
            "log": args.log,
            "tail_bytes": tail_bytes,
            "since_seconds": args.since_seconds,
            "summary": {"pass": passes, "total": total},
            "results": results,
        }
        emit(out_obj, as_json=True)
    else:
        headers = ["Panel", "SID", "Server", "Result", "Expect Match", "Reject Match"]
        rows: list[list[str]] = []
        for r in results:
            if r["error"] and not r["matched_expect"] and not r["matched_rejects"]:
                expect_col = ""
                reject_col = f"ERROR: {r['error']}"
            else:
                expect_col = _truncate(r["matched_expect"] or "NO MATCH")
                if r["matched_rejects"]:
                    reject_col = _truncate(
                        f"{r['matched_rejects'][0]['pattern']}: {r['matched_rejects'][0]['line']}")
                else:
                    reject_col = "clean"
            rows.append([
                r["panel"], r["sid"], _truncate(r["name"], 32),
                r["result"], expect_col, reject_col,
            ])
        print_table(rows, headers)
        print()
        print(f"{passes}/{total} PASS")
        if passes != total:
            print("FAILURES:")
            for r in results:
                if r["result"] != "PASS":
                    why = []
                    if r["error"]:
                        why.append(r["error"])
                    if not r["matched_expect"] and not r["error"]:
                        why.append("expect pattern not found")
                    for rej in r["matched_rejects"]:
                        why.append(f"rejected by /{rej['pattern']}/")
                    print(f"  [{r['panel']}] {r['sid']} {r['name']}: {'; '.join(why) or 'unknown'}")

    return 0 if passes == total else 3


if __name__ == "__main__":
    sys.exit(main())
