#!/usr/bin/env python3
"""
fleet_broadcast.py — send ONE console command across the entire Vonix fleet
in a single tool call.

Replaces N MCP `send_console_command` calls for fleet-wide patterns:
  fleet broadcast 'say Restart in 5 minutes'
  fleet broadcast 'list'
  fleet broadcast 'whitelist add Steve'

The command string is sent VERBATIM to each server's Pterodactyl `/command`
endpoint. No escaping, no auto-prefix, no tellraw wrapping. If the operator
wants a branded tellraw, they pass the full tellraw command. That separation
keeps this script reusable for `say`, `list`, `whitelist add`, `op`, etc.

Selection:
  --servers all|<panel>|<csv-of-sids>    default: all
  --filter <substr>                       substring of server name (case-insensitive)
  --mc <ver>                              only servers whose /mods listing contains
                                          a jar that looks like the given MC version
                                          (e.g. forge-1.20.1- / -mc1.20.1- / neoforge-1.20.1-)

Behaviour:
  --require-running   (default ON)   skip non-running servers, report 'skipped'
  --no-require-running               try anyway — Pterodactyl will likely 502
  --dry-run                          print planned sends, send nothing
  --json                             machine-readable output

Exit codes:
  0  every non-skipped server returned ok
  1  any non-skipped server failed, or no panels configured
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Iterable

import pterolib as P


# ─── selection ───────────────────────────────────────────────────────────────

def select_servers(panels: list[P.Panel], spec: str,
                   name_filter: str | None) -> list[P.Server]:
    """Resolve --servers + --filter into a concrete server list."""
    spec = (spec or "all").strip()

    # Panel name match → restrict to that panel only.
    panel_by_name = {p.name: p for p in panels}
    if spec in panel_by_name:
        servers = P.list_servers(panel_by_name[spec])
    elif spec == "all":
        servers = P.all_vonix_servers(panels)
    else:
        # CSV of short server IDs
        wanted = {x.strip() for x in spec.split(",") if x.strip()}
        servers = [s for s in P.all_vonix_servers(panels) if s.id in wanted]

    if name_filter:
        nf = name_filter.lower()
        servers = [s for s in servers if nf in s.name.lower()]

    return servers


# ─── per-server probes ───────────────────────────────────────────────────────

def is_running(srv: P.Server) -> bool:
    j = P.api_get(srv.panel, f"servers/{srv.id}/resources")
    if "_error" in j:
        return False
    return ((j.get("attributes") or {}).get("current_state") or "") == "running"


def _mc_version_pattern(ver: str) -> re.Pattern:
    # Escape dots, match common jar shapes: forge-1.20.1-, neoforge-1.20.1-,
    # fabric-1.20.1, -mc1.20.1-, +1.20.1, 1.20.1.jar etc.
    v = re.escape(ver)
    return re.compile(
        rf"(?:(?:forge|neoforge|fabric|quilt)[-_]?{v}"
        rf"|mc{v}"
        rf"|[-+_]{v}(?:[-+_.]|\.jar$)"
        rf"|^{v}[-+_.]"
        rf"|\+{v})",
        re.IGNORECASE,
    )


def server_matches_mc(srv: P.Server, ver: str) -> bool:
    """True if server name or any installed jar suggests the given MC version."""
    pat = _mc_version_pattern(ver)
    if pat.search(srv.name):
        return True
    j = P.api_get(srv.panel, f"servers/{srv.id}/files/list",
                  params={"directory": "/mods"})
    if "_error" in j:
        return False
    for f in j.get("data", []) or []:
        a = f.get("attributes", {})
        if a.get("is_file") and a.get("name", "").endswith(".jar"):
            if pat.search(a["name"]):
                return True
    return False


# ─── worker ──────────────────────────────────────────────────────────────────

def broadcast_one(srv: P.Server, command: str, *, require_running: bool,
                  mc_filter: str | None, dry_run: bool) -> dict:
    row = {
        "panel": srv.panel.name,
        "id": srv.id,
        "name": srv.name,
        "ok": False,
        "skipped": False,
        "message": "",
    }
    if require_running and not is_running(srv):
        row["skipped"] = True
        row["message"] = "not running"
        return row
    if mc_filter and not server_matches_mc(srv, mc_filter):
        row["skipped"] = True
        row["message"] = f"no mc {mc_filter} match"
        return row
    if dry_run:
        row["ok"] = True
        row["message"] = f"DRY-RUN would send: {command!r}"
        return row
    ok, msg = P.send_console(srv.panel, srv.id, command)
    row["ok"] = ok
    row["message"] = msg
    return row


# ─── main ────────────────────────────────────────────────────────────────────

def main() -> int:
    ap = argparse.ArgumentParser(
        description="Send one console command across the Vonix fleet.")
    ap.add_argument("command", help="Console command to send VERBATIM "
                                    "(e.g. 'say hi', 'list', 'whitelist add Steve').")
    ap.add_argument("--servers", default="all",
                    help="all | <panel-name> | comma-separated short server IDs")
    ap.add_argument("--filter", default=None,
                    help="Case-insensitive substring filter on server NAME.")
    ap.add_argument("--mc", default=None,
                    help="Only servers whose name or jars suggest this MC version "
                         "(e.g. 1.20.1).")
    rg = ap.add_mutually_exclusive_group()
    rg.add_argument("--require-running", dest="require_running",
                    action="store_true", default=True,
                    help="(default) Skip servers that aren't currently running.")
    rg.add_argument("--no-require-running", dest="require_running",
                    action="store_false",
                    help="Try sending even to non-running servers.")
    ap.add_argument("--dry-run", action="store_true",
                    help="Print what would be sent; send nothing.")
    ap.add_argument("--json", action="store_true",
                    help="Emit JSON instead of the human table.")
    ap.add_argument("--max-workers", type=int, default=8,
                    help="Parallel HTTP workers (default 8).")
    args = ap.parse_args()

    panels = P.discover_panels()
    if not panels:
        print("ERROR: no Pterodactyl panels discovered (check ~/.hermes/config.yaml "
              "and env vars).", file=sys.stderr)
        return 1

    servers = select_servers(panels, args.servers, args.filter)
    if not servers:
        msg = "no servers matched selection"
        if args.json:
            print(json.dumps({"command": args.command, "results": [], "error": msg}))
        else:
            print(msg)
        return 1

    def _work(s: P.Server) -> dict:
        return broadcast_one(
            s, args.command,
            require_running=args.require_running,
            mc_filter=args.mc,
            dry_run=args.dry_run,
        )

    results = P.parallel_map(_work, servers, max_workers=args.max_workers)
    results.sort(key=lambda r: (r["panel"], r["name"]))

    total = len(results)
    skipped = sum(1 for r in results if r["skipped"])
    okc = sum(1 for r in results if r["ok"] and not r["skipped"])
    failed = sum(1 for r in results if not r["ok"] and not r["skipped"])

    if args.json:
        print(json.dumps({
            "command": args.command,
            "dry_run": args.dry_run,
            "totals": {"total": total, "ok": okc, "failed": failed, "skipped": skipped},
            "results": results,
        }, indent=2))
    else:
        rows = [
            [r["panel"], r["id"], r["name"],
             "SKIP" if r["skipped"] else ("ok" if r["ok"] else "FAIL"),
             r["message"]]
            for r in results
        ]
        P.print_table(rows, ["Panel", "ID", "Server", "Status", "Message"])
        print()
        print(f"command: {args.command!r}"
              + ("   [DRY-RUN]" if args.dry_run else ""))
        print(f"{okc}/{total} ok, {skipped} skipped, {failed} failed")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
