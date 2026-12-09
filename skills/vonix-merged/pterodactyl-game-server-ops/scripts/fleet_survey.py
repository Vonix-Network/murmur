#!/usr/bin/env python3
"""
fleet_survey.py — surveys mod versions across the full Vonix Pterodactyl fleet
(both panels in one shot), with optional --filter for arbitrary mod-name substrings.

Why this exists:
  Listing /mods on N servers via N sequential MCP calls is slow and floods the
  agent context with ~300 KB of JSON per server (each /mods listing is 600+
  jars). This script does the same survey in parallel against the Pterodactyl
  Client API and prints a tight table.

  ALSO importantly: when Hermes reads MCP tool results from persisted-output
  files at /tmp/hermes-results/*.txt, those files have ESCAPED JSON quotes
  (\\\"name\\\":\\\"foo\\\") so a naive r'"name":\\s*"([^"]+)"' regex matches
  ZERO entries and silently looks like "no mods installed." This script avoids
  that trap by going to the source (live REST API) and using json.loads.

Env required:
  PTERODACTYL_PANEL_URL          — primary panel base URL (no trailing slash)
  PTERODACTYL_CLIENT_API_KEY     — client key for primary panel
  PTERODACTYL_PANEL2_URL         — secondary panel base URL (optional)
  PTERODACTYL_PANEL2_CLIENT_API_KEY  — client key for secondary panel (optional)
  PTERODACTYL2_CLIENT_API_KEY    — legacy fallback for the secondary key

Usage:
  ./fleet_survey.py                            # default: vonix_server_util + luckperms + vonixguardian
  ./fleet_survey.py --filter sqlite-jdbc
  ./fleet_survey.py --filter biolith
  ./fleet_survey.py --json                     # machine-readable output

Exit codes:
  0  survey ran and returned results (some servers may have errored — see table)
  1  bad config / no panel reachable

Notes:
  * Skips the Cobblemon Journeys server (`fd02e4d8`) — not WeedMeister's.
  * Server identifiers are the SHORT 8-char hex IDs from Pterodactyl's panel
    URL, not the full UUIDs.
  * Output is fixed-width text by default for paste-into-Discord readability.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Iterable

UA = "vonix-fleet-survey/1.0"
TIMEOUT = 20

# Servers excluded from any sweep (not Vonix-owned).
EXCLUDED_SERVER_IDS = {"fd02e4d8"}  # Cobblemon Journeys

# Default mod-name substrings to surface. Case-insensitive.
DEFAULT_FILTERS = ["vonix_server_util", "vonixguardian", "luckperms"]


def panel_config() -> list[tuple[str, str, str]]:
    """Returns (panel_name, base_url, api_key) for every configured panel.

    Discovery order:
      1. Parse ~/.hermes/config.yaml for any `mcp_servers.<name>` entry whose
         env block has PTERODACTYL_PANEL_URL and PTERODACTYL_CLIENT_API_KEY.
         The panel name = the MCP server's key (e.g. "pterodactyl", "pterodactyl2").
         The URL is taken literally; the API key may be a `${VAR}` reference
         that's resolved against the current environment.
      2. Fallback to legacy direct-env discovery for older setups:
           PTERODACTYL_PANEL_URL + PTERODACTYL_CLIENT_API_KEY ("panel1")
           PTERODACTYL_PANEL2_URL + PTERODACTYL_PANEL2_CLIENT_API_KEY ("panel2")
    """
    out: list[tuple[str, str, str]] = []
    seen_urls: set[str] = set()

    # --- 1. yaml-discovered panels ---
    cfg_path = os.path.expanduser("~/.hermes/config.yaml")
    if os.path.exists(cfg_path):
        try:
            import yaml  # type: ignore
            with open(cfg_path) as f:
                cfg = yaml.safe_load(f) or {}
            mcp = cfg.get("mcp_servers") or {}
            for srv_name, srv_cfg in mcp.items():
                if not isinstance(srv_cfg, dict):
                    continue
                env = srv_cfg.get("env") or {}
                if not isinstance(env, dict):
                    continue
                url = (env.get("PTERODACTYL_PANEL_URL") or "").rstrip("/")
                raw_key = env.get("PTERODACTYL_CLIENT_API_KEY") or ""
                if not url or not raw_key:
                    continue
                # Resolve ${VAR} indirection
                key = raw_key
                if key.startswith("${") and key.endswith("}"):
                    key = os.environ.get(key[2:-1], "")
                if not key:
                    continue
                if url in seen_urls:
                    continue
                seen_urls.add(url)
                out.append((srv_name, url, key))
        except Exception:
            # pyyaml may not be installed; fall through to env fallback
            pass

    # --- 2. legacy env fallback ---
    if not out:
        p1_url = os.environ.get("PTERODACTYL_PANEL_URL", "").rstrip("/")
        p1_key = os.environ.get("PTERODACTYL_CLIENT_API_KEY", "")
        if p1_url and p1_key and p1_url not in seen_urls:
            out.append(("panel1", p1_url, p1_key))
            seen_urls.add(p1_url)

        p2_url = (os.environ.get("PTERODACTYL_PANEL2_URL")
                  or os.environ.get("PTERODACTYL2_PANEL_URL")
                  or "").rstrip("/")
        p2_key = (os.environ.get("PTERODACTYL_PANEL2_CLIENT_API_KEY")
                  or os.environ.get("PTERODACTYL2_CLIENT_API_KEY")
                  or "")
        if p2_url and p2_key and p2_url not in seen_urls:
            out.append(("panel2", p2_url, p2_key))
            seen_urls.add(p2_url)
    return out


def http_get(url: str, key: str) -> dict | None:
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {key}",
        "Accept": "application/json",
        "User-Agent": UA,
    })
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return {"_http_error": e.code, "_body": e.read().decode("utf-8", "replace")[:200]}
    except (urllib.error.URLError, TimeoutError) as e:
        return {"_net_error": str(e)[:200]}


def list_servers(panel_name: str, base_url: str, key: str) -> list[dict]:
    """Returns short-identifier + name for every server on the panel."""
    j = http_get(f"{base_url}/api/client", key)
    if not j or "_net_error" in j or "_http_error" in j:
        return [{"panel": panel_name, "_error": j or "no response"}]
    out = []
    for s in j.get("data", []):
        a = s.get("attributes", {})
        sid = a.get("identifier")
        if sid in EXCLUDED_SERVER_IDS:
            continue
        out.append({
            "panel": panel_name,
            "id": sid,
            "name": a.get("name", ""),
            "base_url": base_url,
            "key": key,  # carried through for the worker thread
        })
    return out


def list_mod_jars(server: dict) -> tuple[dict, list[str], str | None]:
    """For one server, returns (server_meta, jar_names, error)."""
    if "_error" in server:
        return (server, [], "list-failed")
    url = (f"{server['base_url']}/api/client/servers/{server['id']}"
           f"/files/list?directory=%2Fmods")
    j = http_get(url, server["key"])
    if not j or "_net_error" in j or "_http_error" in j:
        return (server, [], f"mods-list: {json.dumps(j)[:120]}")
    names = []
    for f in j.get("data", []):
        a = f.get("attributes", {})
        if a.get("is_file") and a.get("name", "").endswith(".jar"):
            names.append(a["name"])
    return (server, names, None)


def filter_jars(jars: Iterable[str], substrings: list[str]) -> dict[str, list[str]]:
    """Group jars by the first matching filter substring (case-insensitive)."""
    out = {s: [] for s in substrings}
    out["_other"] = []  # internal — unused in output but kept for debugging
    for j in jars:
        low = j.lower()
        matched = False
        for s in substrings:
            if s.lower() in low:
                out[s].append(j)
                matched = True
                break
        if not matched:
            out["_other"].append(j)
    return out


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--filter", action="append", default=None,
                   help="Substring filter for mod names. Repeatable. "
                        "Default: vonix_server_util + vonixguardian + luckperms.")
    p.add_argument("--json", action="store_true",
                   help="Emit JSON instead of the human table.")
    p.add_argument("--max-workers", type=int, default=8,
                   help="Parallel HTTP workers per panel (default 8).")
    args = p.parse_args()

    filters = args.filter or DEFAULT_FILTERS

    panels = panel_config()
    if not panels:
        print("ERROR: no panel configured (need PTERODACTYL_PANEL_URL + "
              "PTERODACTYL_CLIENT_API_KEY at minimum)", file=sys.stderr)
        return 1

    all_servers: list[dict] = []
    for pname, url, key in panels:
        all_servers.extend(list_servers(pname, url, key))

    real_servers = [s for s in all_servers if "_error" not in s]
    errored = [s for s in all_servers if "_error" in s]

    results: list[tuple[dict, list[str], str | None]] = []
    with ThreadPoolExecutor(max_workers=args.max_workers) as pool:
        futures = [pool.submit(list_mod_jars, s) for s in real_servers]
        for fut in as_completed(futures):
            results.append(fut.result())

    # Sort: by panel then by name
    results.sort(key=lambda r: (r[0].get("panel", ""), r[0].get("name", "")))

    if args.json:
        out_obj = {
            "panels_surveyed": [p[0] for p in panels],
            "servers": [
                {
                    "panel": s["panel"],
                    "id": s["id"],
                    "name": s["name"],
                    "jars_total": len(jars),
                    "matches": filter_jars(jars, filters),
                    "error": err,
                }
                for (s, jars, err) in results
            ],
            "panel_errors": errored,
        }
        print(json.dumps(out_obj, indent=2))
        return 0

    # Human table
    name_w = max(28, max((len(r[0].get("name", "")) for r in results), default=28))
    panel_w = max(6, max((len(r[0].get("panel", "")) for r in results), default=6))
    print(f"{'Panel':<{panel_w}}  {'ID':<10}  {'Server':<{name_w}}  Matches")
    print("-" * (panel_w + 10 + name_w + 60 + 6))
    for srv, jars, err in results:
        if err:
            print(f"{srv.get('panel',''):<{panel_w}}  {srv.get('id',''):<10}  "
                  f"{srv.get('name',''):<{name_w}}  ERROR: {err}")
            continue
        grouped = filter_jars(jars, filters)
        # First line: server + first filter's matches (or NONE)
        first_filter = filters[0]
        first_hits = ", ".join(grouped[first_filter]) or "NONE"
        print(f"{srv['panel']:<{panel_w}}  {srv['id']:<10}  "
              f"{srv['name']:<{name_w}}  {first_filter}: {first_hits}")
        # Indented lines for remaining filters
        for s in filters[1:]:
            hits = ", ".join(grouped[s]) or "NONE"
            print(" " * (panel_w + 10 + name_w + 4) + f"{s}: {hits}")

    if errored:
        print()
        print("Panel-level errors:")
        for e in errored:
            print(f"  {e}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
