#!/usr/bin/env python3
"""
fleet_log_grep.py — cross-server log search across the whole Pterodactyl fleet.

Replaces the slow pattern of "N MCP read_file calls + me eyeballing each log
for the same regex" with a single parallel pass that pulls /logs/latest.log
(and any --also-log paths) from every server, runs a Python regex over the
content, and tabulates matches.

Why this exists:
  Hunting for "which server is throwing biolith errors?" or "who's at >50ms
  tick?" used to mean opening one log at a time. This tool does the whole
  fleet in ~5s, with --context, per-server caps, and an --invert mode for
  "who is NOT emitting <signature>" queries.

CLI:
  fleet log-grep '<regex>'
                 [--servers all|<panel-name>|<csv of short ids>]
                 [--filter <substr>]          server-name substring filter
                 [--log /logs/latest.log]     default
                 [--also-log /logs/debug.log] additional log paths (repeatable)
                 [--tail-bytes 524288]        keep only the last N bytes per log
                 [--context 2]                lines before+after each match
                 [--max-per-server 10]        cap matches reported per server
                 [--invert]                   list servers with ZERO matches
                 [--json]
                 [--max-workers 8]

Defensive: if a server's log can't be read, it shows up as one ERROR row,
the rest of the fleet still completes.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Any

# Allow being executed directly from the scripts/ dir.
sys.path.insert(0, __file__.rsplit("/", 1)[0])

from pterolib import (  # noqa: E402
    Server,
    all_vonix_servers,
    api_get_text,
    discover_panels,
    emit,
    parallel_map,
    print_table,
)


def select_servers(servers: list[Server], selector: str, name_filter: str | None) -> list[Server]:
    """Apply --servers and --filter to the full fleet list."""
    if selector and selector != "all":
        # Match by panel name OR comma-separated short IDs.
        tokens = {t.strip() for t in selector.split(",") if t.strip()}
        kept: list[Server] = []
        for s in servers:
            if s.panel.name in tokens or s.id in tokens:
                kept.append(s)
        servers = kept
    if name_filter:
        nf = name_filter.lower()
        servers = [s for s in servers if nf in s.name.lower()]
    return servers


def grep_one_server(
    server: Server,
    pattern: re.Pattern[str],
    log_paths: list[str],
    tail_bytes: int,
    context: int,
    max_per_server: int,
) -> dict[str, Any]:
    """Pull log(s) for one server, run regex, return result dict.

    Never raises — errors bubble up as result['error'].
    """
    pieces: list[str] = []
    errors: list[str] = []
    for path in log_paths:
        text, err = api_get_text(server.panel, server.id, path)
        if err:
            errors.append(f"{path}: {err}")
            continue
        if tail_bytes and len(text) > tail_bytes:
            text = text[-tail_bytes:]
        pieces.append(f"# ── {path} ──\n{text}")

    if not pieces:
        return {
            "panel": server.panel.name,
            "id": server.id,
            "name": server.name,
            "match_count": 0,
            "matches": [],
            "truncated": 0,
            "error": "; ".join(errors) or "cannot read log",
        }

    content = "\n".join(pieces)
    lines = content.splitlines()
    # Build a quick offset → line-index map so we can resolve match positions
    # to line numbers without scanning twice.
    line_starts: list[int] = []
    offset = 0
    for line in lines:
        line_starts.append(offset)
        offset += len(line) + 1  # +1 for the \n we stripped

    def offset_to_lineno(off: int) -> int:
        # bisect — line_starts is sorted ascending.
        lo, hi = 0, len(line_starts) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if line_starts[mid] <= off:
                lo = mid
            else:
                hi = mid - 1
        return lo

    matches_out: list[dict[str, Any]] = []
    total = 0
    seen_line_ranges: list[tuple[int, int]] = []

    for m in pattern.finditer(content):
        total += 1
        if len(matches_out) >= max_per_server:
            continue
        ln = offset_to_lineno(m.start())
        start = max(0, ln - context)
        end = min(len(lines), ln + context + 1)
        # Skip if this match's context window fully overlaps the previous one
        # (avoids printing the same block twice for two regex hits on the same line).
        if seen_line_ranges and seen_line_ranges[-1][0] == start and seen_line_ranges[-1][1] == end:
            # Same window — just bump the previous entry's hit count.
            matches_out[-1]["extra_hits_in_window"] = matches_out[-1].get("extra_hits_in_window", 0) + 1
            continue
        seen_line_ranges.append((start, end))
        matches_out.append({
            "lineno": ln + 1,
            "match": m.group(0),
            "line": lines[ln],
            "context": lines[start:end],
            "context_start_lineno": start + 1,
        })

    truncated = max(0, total - len(matches_out))
    return {
        "panel": server.panel.name,
        "id": server.id,
        "name": server.name,
        "match_count": total,
        "matches": matches_out,
        "truncated": truncated,
        "error": "; ".join(errors) if errors and not matches_out else None,
    }


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Cross-server log regex search across the Pterodactyl fleet.",
    )
    ap.add_argument("pattern", help="Python regex (re.MULTILINE applied).")
    ap.add_argument("--servers", default="all",
                    help="all (default) | <panel-name> | comma-list of short server ids")
    ap.add_argument("--filter", default=None,
                    help="Substring filter on server NAME (case-insensitive).")
    ap.add_argument("--log", default="/logs/latest.log",
                    help="Primary log path to pull (default /logs/latest.log).")
    ap.add_argument("--also-log", action="append", default=[],
                    help="Additional log paths to include. Repeatable.")
    ap.add_argument("--tail-bytes", type=int, default=524288,
                    help="Keep only the last N bytes of each log (default 512 KiB). "
                         "0 disables truncation.")
    ap.add_argument("--context", type=int, default=2,
                    help="Lines of context before+after each match (default 2).")
    ap.add_argument("--max-per-server", type=int, default=10,
                    help="Cap matches reported per server (default 10).")
    ap.add_argument("--invert", action="store_true",
                    help="Report servers with ZERO matches instead.")
    ap.add_argument("--json", action="store_true", help="JSON output.")
    ap.add_argument("--max-workers", type=int, default=8)
    args = ap.parse_args()

    try:
        pattern = re.compile(args.pattern, re.MULTILINE)
    except re.error as e:
        print(f"ERROR: bad regex: {e}", file=sys.stderr)
        return 2

    panels = discover_panels()
    if not panels:
        print("ERROR: no panel configured (need PTERODACTYL_PANEL_URL + "
              "PTERODACTYL_CLIENT_API_KEY at minimum)", file=sys.stderr)
        return 1

    servers = all_vonix_servers(panels)
    servers = select_servers(servers, args.servers, args.filter)
    if not servers:
        print("(no servers matched selection)", file=sys.stderr)
        return 1

    log_paths = [args.log] + list(args.also_log)

    def _worker(s: Server) -> dict[str, Any]:
        return grep_one_server(
            s, pattern, log_paths, args.tail_bytes, args.context, args.max_per_server,
        )

    results = parallel_map(_worker, servers, max_workers=args.max_workers)
    results.sort(key=lambda r: (r["panel"], r["name"]))

    # ── Summary aggregates ──
    total_matches = sum(r["match_count"] for r in results)
    servers_with = sum(1 for r in results if r["match_count"] > 0)
    errored = [r for r in results if r.get("error")]

    if args.json:
        emit({
            "pattern": args.pattern,
            "log_paths": log_paths,
            "context": args.context,
            "invert": args.invert,
            "total_matches": total_matches,
            "servers_with_matches": servers_with,
            "servers_searched": len(results),
            "results": results,
        }, as_json=True)
        return 0

    # ── Human output ──
    if args.invert:
        zero = [r for r in results if r["match_count"] == 0 and not r.get("error")]
        rows = [[r["panel"], r["id"], r["name"]] for r in zero]
        print(f"Servers with ZERO matches for /{args.pattern}/  ({len(zero)}/{len(results)}):")
        print_table(rows, ["Panel", "ID", "Server"])
        if errored:
            print()
            print("Errors:")
            for r in errored:
                print(f"  {r['panel']:<10} {r['id']} {r['name']}: {r['error']}")
        return 0

    rows: list[list[str]] = []
    for r in results:
        if r.get("error") and r["match_count"] == 0:
            rows.append([r["panel"], r["id"], r["name"], "ERR", r["error"][:100]])
            continue
        first = r["matches"][0]["line"] if r["matches"] else ""
        rows.append([
            r["panel"], r["id"], r["name"], str(r["match_count"]),
            (first[:100] + "…") if len(first) > 100 else first,
        ])
    print_table(rows, ["Panel", "ID", "Server", "Hits", "First match"])

    # ── Per-server detail blocks for servers with >0 hits ──
    detail_servers = [r for r in results if r["match_count"] > 0]
    for r in detail_servers:
        print()
        print(f"── {r['panel']}/{r['name']} ({r['id']}) — {r['match_count']} match(es) ──")
        for i, m in enumerate(r["matches"], 1):
            print(f"  [{i}] line {m['lineno']}:")
            for j, ln in enumerate(m["context"]):
                lineno = m["context_start_lineno"] + j
                marker = ">" if lineno == m["lineno"] else " "
                print(f"    {marker} {lineno:>6}: {ln}")
            if m.get("extra_hits_in_window"):
                print(f"      (+{m['extra_hits_in_window']} more hit(s) in this window)")
        if r["truncated"]:
            print(f"  … truncated, {r['truncated']} more match(es) not shown "
                  f"(--max-per-server={args.max_per_server})")

    # ── Footer ──
    print()
    print(f"Fleet total: {total_matches} match(es) across "
          f"{servers_with}/{len(results)} server(s) "
          f"(pattern=/{args.pattern}/, logs={','.join(log_paths)})")
    if errored:
        print(f"Read errors on {len(errored)} server(s):")
        for r in errored:
            print(f"  {r['panel']:<10} {r['id']} {r['name']}: {r['error']}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
