#!/usr/bin/env python3
"""
fleet_deploy.py — one-shot fleet mod-jar deploy across every Vonix Pterodactyl
server, with auto loader/MC detection per-server, optional announced restart,
and post-upload verification.

This is the script that turns a multi-hour, ~35-MCP-call deploy chore
("ship VSU 1.6.0 across the whole fleet, announce 15-min restart, verify")
into a single command:

    fleet deploy --mod vsu --version 1.6.0 --dir /path/to/jars

Per server it:
  1. Lists /mods and infers the server's MOD LOADER (forge / neoforge / fabric)
     and MINECRAFT VERSION from the existing jar filenames — no out-of-band
     config needed.
  2. Picks the correct jar variant out of --dir based on those hints
     (e.g. vonix_server_utilities-neoforge-mc1.21.1-1.6.0.jar
      vs   vonix_server_utilities-forge-mc1.20.1-1.6.0.jar).
  3. If --restart=announced, fork announce_restart.py as a fire-and-forget
     subprocess so the player countdown runs IN PARALLEL with the file ops.
     Files land while players are being warned; the announce script's own
     power-restart at T-0 picks them up.
  4. Uploads the new jar.
  5. Deletes superseded jars (default rule covers
     `vonix_server_utilities-(forge|neoforge|fabric)-(mcX.Y.Z-)?VER.jar` plus
     the classic real-world artefacts `.jar.bak` and `(1).jar`).
  6. Re-lists /mods and verifies new jar present + old jars gone.

Safety rails:
  * --dry-run prints the full per-server plan and exits 0 without touching
    anything or starting any subprocess. This is the EXPECTED first invocation
    before a real fleet push.
  * Never deletes the NEW jar.
  * Caps concurrent per-panel work at 8 by default (configurable via
    --max-workers). Pterodactyl signed-URL endpoints rate-limit hard above
    that.
  * Non-zero exit if any server's deploy step failed.

Output:
  * Default: fixed-width table sorted by (panel, server-name).
  * --json: structured JSON for further tooling.

This file is invoked via the `fleet` wrapper which sources ~/.hermes/.env
first, so the per-panel API keys discovered by pterolib are populated.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

# Allow `from pterolib import ...` when run directly via the wrapper.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pterolib  # noqa: E402
from pterolib import (  # noqa: E402
    Panel,
    Server,
    api_get,
    delete_files,
    discover_panels,
    list_servers,
    parallel_map,
    print_table,
    upload_file,
)


SCRIPT_DIR = Path(__file__).resolve().parent
ANNOUNCE_SCRIPT = SCRIPT_DIR / "announce_restart.py"

# Short-hand aliases for the most commonly shipped Vonix mods.
MOD_STEM_ALIASES = {
    "vsu": "vonix_server_utilities",
    "vg": "vonixguardian",
    "viscord": "viscord",
}

LOADERS = ("neoforge", "forge", "fabric")  # neoforge FIRST: substring of forge

# MC version regex: matches 1.18.2, 1.20.1, 1.21, 1.21.1 inside jar filenames.
_MC_RX = re.compile(r"(?:^|[^0-9])1\.(\d{2})(?:\.(\d+))?(?![0-9])")


# ───────────────────────── jar-name inference ────────────────────────────────

def infer_loader(jars: list[str]) -> str | None:
    """Pick the most-common loader hint across all jars in /mods."""
    c: Counter[str] = Counter()
    for j in jars:
        low = j.lower()
        for ldr in LOADERS:
            # Match either `-neoforge-` style or `-neoforge1.20.1-` etc.
            if re.search(rf"[-_]{ldr}\b", low) or f"-{ldr}-" in low or f"-{ldr}1." in low:
                c[ldr] += 1
                break
    if not c:
        return None
    return c.most_common(1)[0][0]


def infer_mc_version(jars: list[str]) -> str | None:
    """Most-common Minecraft version embedded in jar names."""
    c: Counter[str] = Counter()
    for j in jars:
        for m in _MC_RX.finditer(j):
            minor, patch = m.group(1), m.group(2)
            v = f"1.{minor}" + (f".{patch}" if patch else "")
            c[v] += 1
    if not c:
        return None
    return c.most_common(1)[0][0]


def match_local_jar(local_dir: Path, stem: str, version: str,
                    loader: str, mc: str | None) -> Path | None:
    """Pick the jar in local_dir matching this stem+version+loader[+mc].

    Accepts both new-style (mc-suffixed) and legacy (no mc) layouts:
      <stem>-<loader>-mc<mc>-<version>.jar
      <stem>-<loader>-<version>.jar
    Falls back to a permissive regex if those exact names don't exist.
    """
    if not local_dir.is_dir():
        return None
    candidates: list[Path] = []
    exact_new = local_dir / f"{stem}-{loader}-mc{mc}-{version}.jar" if mc else None
    exact_old = local_dir / f"{stem}-{loader}-{version}.jar"
    if exact_new and exact_new.is_file():
        candidates.append(exact_new)
    if exact_old.is_file():
        candidates.append(exact_old)
    if candidates:
        return candidates[0]

    # Fuzzy fallback — scan dir for anything matching the pattern.
    rx = re.compile(
        rf"^{re.escape(stem)}-{loader}-(mc[\d.]+-)?{re.escape(version)}\.jar$",
        re.IGNORECASE,
    )
    for p in sorted(local_dir.iterdir()):
        if p.is_file() and rx.match(p.name):
            # Prefer mc-tagged variant matching this server's MC if we have one.
            if mc and f"mc{mc}-" in p.name:
                return p
            candidates.append(p)
    if candidates:
        # Prefer candidates without mc tag last — they're the legacy fallback.
        candidates.sort(key=lambda c: ("mc" not in c.name, c.name))
        return candidates[0]
    return None


def default_delete_pattern(stem: str) -> re.Pattern[str]:
    """Default cleanup pattern: every prior version of this mod on disk.

    Matches:
      stem-loader-VERSION.jar                           (e.g. vonixguardian-forge-1.2.1.jar)
      stem-loader-MC-VERSION.jar                        (e.g. vonixguardian-forge-1.20.1-1.1.5.jar)
      stem-loader-mcMC-VERSION.jar                      (e.g. vonixguardian-forge-mc1.20.1-1.2.1.jar)
      stem-neoforge-mc1.21.1-VERSION.jar                (neoforge variant)
      + `.jar.bak`  and  ` (1).jar`  duplicates
    """
    # Loader segment
    loader = r"(?:forge|neoforge|fabric)"
    # Optional MC-version segment: either bare (1.20.1) or mc-prefixed (mc1.20.1)
    mc_seg = r"(?:-(?:mc)?\d+\.\d+(?:\.\d+)?)?"
    # Mod version (one or more dot-separated numeric parts, may have suffix like -beta.1)
    ver_seg = r"\d+(?:\.\d+)*(?:[-.][A-Za-z0-9]+)*"
    return re.compile(
        rf"^{re.escape(stem)}-{loader}{mc_seg}-{ver_seg}"
        rf"(?:\s*\(\d+\))?\.jar(?:\.bak)?$",
        re.IGNORECASE,
    )


# ───────────────────────── per-server worker ─────────────────────────────────

def list_mods(panel: Panel, sid: str, remote_dir: str) -> tuple[list[str], str | None]:
    """Return (filenames, error_or_None) for remote_dir on a server."""
    j = api_get(panel, f"servers/{sid}/files/list",
                params={"directory": remote_dir})
    if "_error" in j:
        return [], j["_error"]
    names: list[str] = []
    for f in j.get("data", []) or []:
        a = f.get("attributes", {})
        if a.get("is_file") and a.get("name", "").endswith(".jar"):
            names.append(a["name"])
    return names, None


def launch_announce(sid: str, panel: Panel, minutes: int, reason: str,
                    log_path: Path) -> int | None:
    """Fire-and-forget announce_restart.py for ONE server. Returns the PID."""
    if not ANNOUNCE_SCRIPT.is_file():
        return None
    env = os.environ.copy()
    env["PTERODACTYL_PANEL_URL"] = panel.url
    env["PTERODACTYL_CLIENT_API_KEY"] = panel.key
    log_path.parent.mkdir(parents=True, exist_ok=True)
    fh = open(log_path, "ab", buffering=0)
    proc = subprocess.Popen(
        [
            sys.executable,
            str(ANNOUNCE_SCRIPT),
            "--server-id", sid,
            "--minutes", str(minutes),
            "--reason", reason,
        ],
        env=env,
        stdout=fh,
        stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,
        start_new_session=True,  # detach: survives parent exit
        close_fds=True,
    )
    return proc.pid


def plan_for_server(srv: Server, opts: dict) -> dict:
    """Compute the per-server deploy plan WITHOUT touching anything.

    Returns a dict with keys: panel, sid, name, loader, mc, existing_jars,
    new_jar (local Path or None), to_delete (list[str]), errors (list[str]).
    """
    stem: str = opts["stem"]
    version: str = opts["version"]
    local_dir: Path = opts["local_dir"]
    remote_dir: str = opts["remote_dir"]
    delete_rx: re.Pattern[str] = opts["delete_rx"]

    errors: list[str] = []
    jars, err = list_mods(srv.panel, srv.id, remote_dir)
    if err:
        errors.append(f"list {remote_dir}: {err}")
        return {
            "server": srv, "loader": None, "mc": None,
            "existing": [], "new_jar": None, "to_delete": [],
            "errors": errors,
        }

    loader = infer_loader(jars)
    mc = infer_mc_version(jars)
    if not loader:
        errors.append(f"could not infer loader from /{remote_dir}")
    new_jar = None
    if loader:
        new_jar = match_local_jar(local_dir, stem, version, loader, mc)
        if not new_jar:
            errors.append(
                f"no jar in {local_dir} matches "
                f"{stem}-{loader}[-mc{mc}]-{version}.jar"
            )

    new_name = new_jar.name if new_jar else None
    to_delete = [
        j for j in jars
        if delete_rx.match(j) and j != new_name
    ]
    return {
        "server": srv,
        "loader": loader,
        "mc": mc,
        "existing": [j for j in jars if delete_rx.match(j)],
        "new_jar": new_jar,
        "to_delete": to_delete,
        "errors": errors,
    }


def deploy_one(srv: Server, opts: dict) -> dict:
    """Execute the deploy on ONE server. Honors dry-run."""
    plan = plan_for_server(srv, opts)
    out: dict = {
        "panel": srv.panel.name,
        "sid": srv.id,
        "name": srv.name,
        "loader": plan["loader"] or "?",
        "mc": plan["mc"] or "?",
        "old_jars": plan["existing"],
        "new_jar": plan["new_jar"].name if plan["new_jar"] else None,
        "to_delete": plan["to_delete"],
        "uploaded": False,
        "deleted": False,
        "verified": False,
        "restart_pid": None,
        "errors": list(plan["errors"]),
        "messages": [],
    }
    if opts["dry_run"]:
        out["messages"].append(
            f"WOULD: upload {out['new_jar']} -> {opts['remote_dir']}"
        )
        if out["to_delete"]:
            out["messages"].append(
                f"WOULD: delete {len(out['to_delete'])} old jar(s): "
                + ", ".join(out["to_delete"])
            )
        if opts["restart"] == "announced":
            out["messages"].append(
                f"WOULD: launch announce_restart.py "
                f"--minutes {opts['restart_minutes']} --reason {opts['reason']!r}"
            )
        return out

    if out["errors"]:
        # Don't proceed if the plan itself failed.
        return out

    # 1. Announce restart FIRST so countdown overlaps with file ops.
    if opts["restart"] == "announced":
        log_path = Path("/tmp/hermes-fleet-deploy") / f"{srv.id}-announce.log"
        try:
            pid = launch_announce(srv.id, srv.panel,
                                  opts["restart_minutes"],
                                  opts["reason"], log_path)
            out["restart_pid"] = pid
            out["messages"].append(
                f"announced restart: pid={pid} log={log_path}"
            )
        except Exception as e:
            out["errors"].append(f"announce launch: {e}")

    # 2. Upload new jar.
    ok, msg = upload_file(srv.panel, srv.id, str(plan["new_jar"]),
                          remote_dir=opts["remote_dir"])
    out["uploaded"] = ok
    out["messages"].append(f"upload: {msg}")
    if not ok:
        out["errors"].append(f"upload: {msg}")
        return out

    # 3. Delete old jars.
    if out["to_delete"]:
        ok, msg = delete_files(srv.panel, srv.id, opts["remote_dir"],
                               out["to_delete"])
        out["deleted"] = ok
        out["messages"].append(f"delete: {msg}")
        if not ok:
            out["errors"].append(f"delete: {msg}")
    else:
        out["deleted"] = True
        out["messages"].append("delete: nothing to delete")

    # 4. Verify.
    jars, err = list_mods(srv.panel, srv.id, opts["remote_dir"])
    if err:
        out["errors"].append(f"verify list: {err}")
        return out
    present = out["new_jar"] in jars
    still_old = [j for j in out["to_delete"] if j in jars]
    out["verified"] = present and not still_old
    if not present:
        out["errors"].append(f"verify: new jar {out['new_jar']} not present after upload")
    if still_old:
        out["errors"].append(f"verify: stale jars still present: {still_old}")
    return out


# ───────────────────────── CLI ───────────────────────────────────────────────

def select_servers(panels: list[Panel], spec: str,
                   name_filter: str | None) -> list[Server]:
    """Resolve --servers spec into a Server list."""
    all_srvs: list[Server] = []
    if spec == "all":
        for p in panels:
            all_srvs.extend(list_servers(p))
    elif spec in {p.name for p in panels}:
        p = next(p for p in panels if p.name == spec)
        all_srvs.extend(list_servers(p))
    else:
        wanted_ids = {x.strip() for x in spec.split(",") if x.strip()}
        for p in panels:
            for s in list_servers(p):
                if s.id in wanted_ids:
                    all_srvs.append(s)
    if name_filter:
        sub = name_filter.lower()
        all_srvs = [s for s in all_srvs if sub in s.name.lower()]
    return all_srvs


def main() -> int:
    ap = argparse.ArgumentParser(
        prog="fleet deploy",
        description="One-shot mod-jar fleet deploy across the Vonix Pterodactyl fleet.",
    )
    ap.add_argument("--mod", required=True,
                    help="Mod stem or alias (vsu|vg|<literal stem>).")
    ap.add_argument("--version", required=True,
                    help="Target version, e.g. 1.6.0")
    ap.add_argument("--dir", dest="local_dir", required=True,
                    help="Local directory containing the built jars.")
    ap.add_argument("--servers", default="all",
                    help="all | <panel-name> | comma-separated short IDs (default: all)")
    ap.add_argument("--filter", default=None,
                    help="Server NAME substring filter (case-insensitive).")
    ap.add_argument("--restart", choices=("announced", "none"), default="announced",
                    help="Restart strategy after file swap (default: announced).")
    ap.add_argument("--restart-minutes", type=int, default=15,
                    help="Length of announced restart window (default: 15).")
    ap.add_argument("--reason", default=None,
                    help="Reason string for announce_restart (defaults to '<mod> <version> deploy').")
    ap.add_argument("--delete-pattern", default=None,
                    help="Override default delete regex for old jars.")
    ap.add_argument("--remote-dir", default="/mods",
                    help="Remote directory on each server (default: /mods).")
    ap.add_argument("--max-workers", type=int, default=8,
                    help="Per-panel parallelism cap (default 8).")
    ap.add_argument("--dry-run", action="store_true",
                    help="Print the plan; touch nothing; launch no subprocesses.")
    ap.add_argument("--json", dest="as_json", action="store_true",
                    help="Emit JSON instead of the human table.")
    args = ap.parse_args()

    stem = MOD_STEM_ALIASES.get(args.mod.lower(), args.mod)
    local_dir = Path(args.local_dir).expanduser()
    if not local_dir.is_dir():
        print(f"ERROR: --dir {local_dir} does not exist or is not a directory",
              file=sys.stderr)
        return 2

    delete_rx = (
        re.compile(args.delete_pattern) if args.delete_pattern
        else default_delete_pattern(stem)
    )
    reason = args.reason or f"{args.mod} {args.version} deploy"

    panels = discover_panels()
    if not panels:
        print("ERROR: no panels discovered — check ~/.hermes/config.yaml + env",
              file=sys.stderr)
        return 1

    servers = select_servers(panels, args.servers, args.filter)
    if not servers:
        print("ERROR: --servers / --filter selected zero servers", file=sys.stderr)
        return 1

    opts = {
        "stem": stem,
        "version": args.version,
        "local_dir": local_dir,
        "remote_dir": args.remote_dir,
        "delete_rx": delete_rx,
        "restart": args.restart,
        "restart_minutes": args.restart_minutes,
        "reason": reason,
        "dry_run": args.dry_run,
    }

    results = parallel_map(
        lambda s: deploy_one(s, opts),
        servers,
        max_workers=args.max_workers,
    )
    results.sort(key=lambda r: (r["panel"], r["name"]))

    headers = [
        "panel", "sid", "name", "loader", "mc",
        "new_jar", "to_delete", "up", "del", "ver", "restart_pid", "errors",
    ]
    rows: list[list[str]] = []
    for r in results:
        rows.append([
            r["panel"],
            r["sid"],
            r["name"][:32],
            r["loader"],
            r["mc"],
            (r["new_jar"] or "—")[:48],
            str(len(r["to_delete"])),
            "✓" if r["uploaded"] else ("DRY" if args.dry_run else "✗"),
            "✓" if r["deleted"] else ("DRY" if args.dry_run else "—" if not r["to_delete"] else "✗"),
            "✓" if r["verified"] else ("DRY" if args.dry_run else "✗"),
            str(r["restart_pid"] or "—"),
            (";".join(r["errors"]))[:60] or "—",
        ])

    if args.as_json:
        # Strip non-serializable bits.
        serial = []
        for r in results:
            serial.append({k: v for k, v in r.items() if k != "server"})
        print(json.dumps({
            "dry_run": args.dry_run,
            "mod": args.mod,
            "stem": stem,
            "version": args.version,
            "restart": args.restart,
            "restart_minutes": args.restart_minutes,
            "servers": serial,
        }, indent=2, default=str))
    else:
        print(f"=== fleet deploy: {args.mod} {args.version} "
              f"(stem={stem}, restart={args.restart}, dry_run={args.dry_run}) ===")
        print_table(rows, headers)
        # Show per-server message bundles BELOW the table — they're verbose.
        for r in results:
            if r["messages"] or r["errors"]:
                print(f"\n[{r['panel']}/{r['sid']} {r['name']}]")
                for m in r["messages"]:
                    print(f"  {m}")
                for e in r["errors"]:
                    print(f"  ERROR: {e}")

    # Exit code: non-zero if any non-skipped server failed.
    if args.dry_run:
        return 0
    failed = 0
    for r in results:
        if r["errors"]:
            failed += 1
            continue
        if args.restart != "none" or True:  # restart=none still requires upload+delete+verify
            if not (r["uploaded"] and r["deleted"] and r["verified"]):
                failed += 1
    if failed:
        print(f"\n{failed}/{len(results)} server(s) failed.", file=sys.stderr)
        return 1
    print(f"\nOK — {len(results)} server(s) deployed cleanly.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
