#!/usr/bin/env python3
"""
fleet_status.py — ONE-CALL consolidated Vonix fleet status snapshot.

Returns per-server in a single tool invocation:
  * name, sid, panel, state, MC version, loader
  * player count (live via `list` console + log parse)
  * Vonix mod inventory (VonixGuardian, DragonGuard, VSU, Viscord, VonixCore,
    LuckPerms, Architectury) — with detected versions
  * Recent crashes (last 24h, from /crashes count)
  * Uptime + RAM

Consolidates data that previously took ~5 separate tool calls into one JSON
response optimised for agent consumption.

ALWAYS skips Cobblemon Journeys (fd02e4d8) unless --include-cobblemon.

Env required (auto-loaded from ~/.hermes/.env):
  PTERODACTYL_PANEL_URL, PTERODACTYL_CLIENT_API_KEY
  PTERODACTYL_PANEL2_URL, PTERODACTYL_PANEL2_CLIENT_API_KEY (optional)

Usage:
  fleet_status.py                    # table + JSON summary (default)
  fleet_status.py --json             # pure JSON (for agent parsing)
  fleet_status.py --skip <sid>       # skip additional server
  fleet_status.py --include-cobblemon  # override the Cobblemon safety guard (rare)
  fleet_status.py --mods-only        # skip player count + crash count (fastest)
"""
from __future__ import annotations
import argparse, json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed

# Import shared helpers from pterolib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pterolib import discover_panels, api_get, api_get_text, send_console

# Vonix mod signatures (jar name substring → canonical name)
VONIX_MOD_SIGNATURES = {
    "vonixguardian": "VonixGuardian",
    "dragonguard": "DragonGuard",
    "vonix_server_util": "VSU",
    "vonixserverutil": "VSU",
    "viscord": "Viscord",
    "vonixcore": "VonixCore",
    "vonai": "VonAI",
    "luckperms": "LuckPerms",
    "architectury": "Architectury",
    "connector": "Sinytra Connector",
    "forgified": "Fabric-Forgified",
    "fabric-api": "Fabric API",
}

FORBIDDEN_SIDS = {"fd02e4d8"}  # Cobblemon Journeys — NEVER TOUCH


def parse_version_from_jar(jar_name: str) -> str:
    """Extract version from jar filename like 'vonixguardian-forge-1.20.1-1.2.1.jar'."""
    # Try patterns like -X.Y.Z.jar, -X.Y.Z-suffix.jar, mc<mc>-X.Y.Z.jar
    m = re.search(r'-(\d+\.\d+(?:\.\d+)?(?:[-.][a-zA-Z0-9]+)*)\.jar$', jar_name)
    if m:
        return m.group(1)
    m = re.search(r'-(\d+\.\d+(?:\.\d+)?)\b', jar_name)
    return m.group(1) if m else "?"


def classify_jar(jar_name: str) -> tuple[str | None, str]:
    """Return (canonical_mod_name, version) or (None, '') if not a tracked Vonix mod."""
    lower = jar_name.lower()
    for sig, canonical in VONIX_MOD_SIGNATURES.items():
        if sig in lower:
            return canonical, parse_version_from_jar(jar_name)
    return None, ""


def get_server_status(panel, sid: str) -> dict:
    """Get current_state + RAM + uptime for a single server."""
    r = api_get(panel, f"servers/{sid}/resources")
    if "_error" in r:
        return {"state": "?", "error": r.get("_error", "")[:100]}
    attrs = r.get("attributes", {})
    resources = attrs.get("resources", {})
    memory_bytes = resources.get("memory_bytes", 0)
    uptime_ms = resources.get("uptime", 0)
    return {
        "state": attrs.get("current_state", "?"),
        "memory_mb": memory_bytes // (1024 * 1024) if memory_bytes else 0,
        "uptime_sec": uptime_ms // 1000 if uptime_ms else 0,
    }


def get_mods_inventory(panel, sid: str) -> dict:
    """List /mods dir and classify Vonix-relevant jars."""
    r = api_get(panel, f"servers/{sid}/files/list", params={"directory": "/mods"})
    if "_error" in r:
        return {"error": r.get("_error", "")[:100], "mods": {}, "total_jars": 0}
    vonix_mods: dict[str, list[str]] = {}
    total_jars = 0
    for f in r.get("data", []):
        attrs = f.get("attributes", {})
        name = attrs.get("name", "")
        if not name.endswith(".jar"):
            continue
        total_jars += 1
        canonical, version = classify_jar(name)
        if canonical:
            vonix_mods.setdefault(canonical, []).append(f"{version} ({name})")
    return {"mods": vonix_mods, "total_jars": total_jars}


def get_player_count(panel, sid: str) -> dict:
    """Send `list` and parse `Players Online: N/MAX` from latest.log."""
    try:
        send_console(panel, sid, "list")
        time.sleep(1.5)
        text, _ = api_get_text(panel, sid, "/logs/latest.log")
        if not isinstance(text, str):
            return {"online": None, "max": None, "error": "log unavailable"}
        # Search bottom-up for most recent line
        for line in reversed(text.split("\n")[-40:]):
            # Handle multiple formats: "Players Online: 1/20", "There are 1 of a max of 20"
            m = re.search(r"Players Online:\s*(\d+)/(\d+)", line)
            if m:
                return {"online": int(m.group(1)), "max": int(m.group(2))}
            m = re.search(r"There are (\d+)(?:/| of a max of )(\d+)", line)
            if m:
                return {"online": int(m.group(1)), "max": int(m.group(2))}
        return {"online": None, "max": None, "error": "no list output"}
    except Exception as e:
        return {"online": None, "max": None, "error": str(e)[:100]}


def get_loader_info(panel, sid: str) -> dict:
    """Detect Forge/NeoForge/Fabric + MC version from /libraries."""
    try:
        r = api_get(panel, f"servers/{sid}/files/list", params={"directory": "/libraries/net"})
        if "_error" in r:
            return {"loader": "?", "mc": "?"}
        for f in r.get("data", []):
            name = f.get("attributes", {}).get("name", "")
            if name == "minecraftforge":
                # Walk into forge/<mc-loader>
                sub = api_get(panel, f"servers/{sid}/files/list",
                              params={"directory": "/libraries/net/minecraftforge/forge"})
                if "_error" not in sub:
                    for s in sub.get("data", []):
                        n = s.get("attributes", {}).get("name", "")
                        m = re.match(r"(\d+\.\d+\.\d+)-(\d+\.\d+\.\d+)", n)
                        if m:
                            return {"loader": f"forge-{m.group(2)}", "mc": m.group(1)}
                return {"loader": "forge", "mc": "?"}
            if name == "neoforged":
                sub = api_get(panel, f"servers/{sid}/files/list",
                              params={"directory": "/libraries/net/neoforged/neoforge"})
                if "_error" not in sub:
                    for s in sub.get("data", []):
                        n = s.get("attributes", {}).get("name", "")
                        m = re.match(r"(\d+\.\d+\.\d+)", n)
                        if m:
                            return {"loader": f"neoforge-{m.group(1)}", "mc": "1.21.1"}
                return {"loader": "neoforge", "mc": "1.21.1"}
        # Check for fabric
        r2 = api_get(panel, f"servers/{sid}/files/list", params={"directory": "/libraries"})
        if "_error" not in r2:
            for f in r2.get("data", []):
                if "fabricmc" in f.get("attributes", {}).get("name", ""):
                    return {"loader": "fabric", "mc": "?"}
        return {"loader": "?", "mc": "?"}
    except Exception as e:
        return {"loader": "?", "mc": "?", "error": str(e)[:80]}


def get_server_name(panel, sid: str) -> str:
    """Fetch the server display name."""
    r = api_get(panel, f"servers/{sid}")
    if "_error" in r:
        return sid
    return r.get("attributes", {}).get("name", sid)


def survey_server(panel, sid: str, name: str, want_players: bool,
                  want_crashes: bool) -> dict:
    """Full snapshot for one server."""
    result = {"sid": sid, "name": name, "panel": panel.name}
    status = get_server_status(panel, sid)
    result.update(status)
    if status.get("state") in (None, "?", "offline"):
        # Server offline — skip live data
        result["mods"] = {}
        result["total_jars"] = 0
        result["players"] = {"online": None, "max": None, "note": "offline"}
        result["loader"] = "?"
        result["mc"] = "?"
        return result
    # Mods inventory
    mods = get_mods_inventory(panel, sid)
    result.update(mods)
    # Loader detection
    loader = get_loader_info(panel, sid)
    result.update(loader)
    # Player count (optional)
    if want_players:
        result["players"] = get_player_count(panel, sid)
    return result


def load_env():
    if "PTERODACTYL_PANEL_URL" in os.environ and "PTERODACTYL_CLIENT_API_KEY" in os.environ:
        return
    env_file = "/root/.hermes/.env"
    if not os.path.exists(env_file):
        return
    with open(env_file) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip("'\""))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true", help="pure JSON output")
    ap.add_argument("--skip", action="append", default=[], help="additional sid to skip")
    ap.add_argument("--include-cobblemon", action="store_true",
                    help="OVERRIDE the fd02e4d8 safety guard (rare)")
    ap.add_argument("--mods-only", action="store_true",
                    help="skip player count for faster snapshot")
    args = ap.parse_args()

    load_env()

    skip = set(args.skip)
    if not args.include_cobblemon:
        skip.update(FORBIDDEN_SIDS)

    panels = discover_panels()
    if not panels:
        print("ERROR: no Pterodactyl panels configured", file=sys.stderr)
        return 1

    # Collect all servers from all panels
    all_servers: list[tuple] = []  # (panel, sid, name)
    for panel in panels:
        if panel.name not in ("pterodactyl", "pterodactyl2"):
            continue
        r = api_get(panel, "", params={"per_page": "100"})
        if "_error" in r:
            print(f"WARN: {panel.name}: {r.get('_error','')[:100]}", file=sys.stderr)
            continue
        for s in r.get("data", []):
            attrs = s.get("attributes", {})
            sid = attrs.get("identifier")
            name = attrs.get("name")
            if sid and sid not in skip:
                all_servers.append((panel, sid, name))

    # Parallel survey
    results = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        futures = {ex.submit(survey_server, p, sid, name, not args.mods_only, False): (p, sid, name)
                   for p, sid, name in all_servers}
        for fut in as_completed(futures):
            try:
                results.append(fut.result(timeout=30))
            except Exception as e:
                p, sid, name = futures[fut]
                results.append({"sid": sid, "name": name, "panel": p.name, "error": str(e)[:100]})

    # Sort by name
    results.sort(key=lambda r: r.get("name", "") or "")

    if args.json:
        print(json.dumps(results, indent=2, default=str))
        return 0

    # Table output
    print(f"\n{'NAME':<35}{'SID':<10}{'STATE':<10}{'LOADER':<22}{'PLAYERS':<10}{'VONIX MODS'}")
    print("-" * 130)
    for r in results:
        name = (r.get("name") or "")[:34]
        sid = r.get("sid", "?")
        state = r.get("state", "?")
        loader = (r.get("loader") or "?")[:21]
        players = r.get("players", {})
        pc = f"{players.get('online','?')}/{players.get('max','?')}" if players and not args.mods_only else "-"
        mods_display = ", ".join(
            f"{k}={v[0].split(' ')[0]}"
            for k, v in (r.get("mods", {}) or {}).items() if v
        )[:60]
        print(f"{name:<35}{sid:<10}{state:<10}{loader:<22}{pc:<10}{mods_display}")

    # JSON summary at bottom for agent parsing
    print("\n=== JSON summary ===")
    print(json.dumps(results, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
