#!/usr/bin/env python3
"""
ptero-fleet.py — single-call fleet snapshot for Pterodactyl Minecraft servers.

Returns per-server: name, sid, state, MC version, loader, jar advice,
RAM used/limit, uptime, players online (from `list` console + log tail).

Reads PTERODACTYL_PANEL_URL + PTERODACTYL_CLIENT_API_KEY from environment
or /root/.hermes/.env.

Usage:
    ptero-fleet.py                  # all servers, table output
    ptero-fleet.py --json           # JSON
    ptero-fleet.py --skip <sid>     # exclude a server (repeatable, e.g. fd02e4d8)
    ptero-fleet.py --filter <substr> # only servers matching name substring
    ptero-fleet.py --no-players     # skip the list-command + log fetch (faster)
    ptero-fleet.py --jars           # also print recommended VonixGuardian v1.0.0 jar URL per server

Implementation notes (lessons baked in):
  * /files/contents 400s on big logs (FileSizeTooLargeException); always use
    /files/download → signed wings URL → urlopen for log reads.
  * Player-count line has THREE known shapes (vanilla "There are N of a max of MAX",
    old "There are N/MAX", mod-augmented "Players Online: N/MAX") — handle all.
  * Loader detection walks /libraries/net/{minecraftforge/forge, neoforged/neoforge,
    fabricmc} subdir; version-string parse picks MC + loader version.
  * 8-way thread pool keeps fleet snapshot ~4s for 6-7 servers.
"""
from __future__ import annotations
import argparse, json, os, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

ENV_FILE = "/root/.hermes/.env"

def load_env():
    if "PTERODACTYL_PANEL_URL" in os.environ and "PTERODACTYL_CLIENT_API_KEY" in os.environ:
        return
    if not os.path.exists(ENV_FILE):
        return
    with open(ENV_FILE) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            v = v.strip().strip('"').strip("'")
            if k in ("PTERODACTYL_PANEL_URL", "PTERODACTYL_CLIENT_API_KEY"):
                os.environ.setdefault(k, v)

load_env()
PANEL = os.environ.get("PTERODACTYL_PANEL_URL", "").rstrip("/")
KEY   = os.environ.get("PTERODACTYL_CLIENT_API_KEY", "")
if not PANEL or not KEY:
    sys.stderr.write("ERROR: PTERODACTYL_PANEL_URL or PTERODACTYL_CLIENT_API_KEY missing\n")
    sys.exit(2)

HDR = {
    "Authorization": f"Bearer {KEY}",
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0 ptero-fleet/1.0",
}

def api(path: str, method: str = "GET", data: dict | None = None, timeout: int = 20, raw: bool = False):
    url = f"{PANEL}{path}"
    body = None
    headers = dict(HDR)
    if data is not None:
        body = json.dumps(data).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            buf = r.read()
            if raw:
                return buf.decode("utf-8", "replace")
            if not buf:
                return {}
            return json.loads(buf)
    except urllib.error.HTTPError as e:
        return {"_error": f"HTTP {e.code}", "_body": e.read().decode("utf-8", "replace")[:300]}
    except Exception as e:
        return {"_error": str(e)[:300]}

def fetch_log_tail(sid: str) -> str:
    """Fetch /logs/latest.log via signed download URL (handles FileSizeTooLargeException)."""
    d = api(f"/api/client/servers/{sid}/files/download?file=" + urllib.parse.quote("/logs/latest.log"))
    if not isinstance(d, dict) or "_error" in d:
        return ""
    url = d.get("attributes", {}).get("url")
    if not url:
        return ""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": HDR["User-Agent"]})
        with urllib.request.urlopen(req, timeout=25) as resp:
            return resp.read().decode("utf-8", "replace")
    except Exception:
        return ""

def list_servers():
    r = api("/api/client?per_page=100")
    return [s["attributes"] for s in r.get("data", [])]

def get_state(sid: str):
    r = api(f"/api/client/servers/{sid}/resources")
    a = r.get("attributes", {})
    res = a.get("resources", {})
    return {
        "state": a.get("current_state"),
        "memory_bytes": res.get("memory_bytes", 0),
        "uptime_ms": res.get("uptime", 0),
    }

def detect_loader_and_mc(sid: str) -> tuple[str, str]:
    """Walk /libraries/net to find {minecraftforge/forge, neoforged/neoforge, fabricmc}."""
    r = api(f"/api/client/servers/{sid}/files/list?directory=" + urllib.parse.quote("/libraries/net"))
    if r.get("_error"):
        return ("unknown", "unknown")
    names = {f["attributes"]["name"] for f in r.get("data", []) if not f["attributes"]["is_file"]}

    if "neoforged" in names:
        r2 = api(f"/api/client/servers/{sid}/files/list?directory=" + urllib.parse.quote("/libraries/net/neoforged/neoforge"))
        for f in r2.get("data", []):
            n = f["attributes"]["name"]
            if "-" in n:
                ver = n.split("-")[0]
                if re.match(r"^1\.\d+\.\d+$", ver):
                    return (f"neoforge-{n}", ver)
        return ("neoforge", "1.21.1")  # best effort

    if "minecraftforge" in names:
        r2 = api(f"/api/client/servers/{sid}/files/list?directory=" + urllib.parse.quote("/libraries/net/minecraftforge/forge"))
        ver_dirs = [f["attributes"]["name"] for f in r2.get("data", []) if not f["attributes"]["is_file"]]
        ver_dirs.sort(reverse=True)
        for n in ver_dirs:
            m = re.match(r"^(\d+\.\d+\.\d+)-(\d+\.\d+(?:\.\d+)?)", n)
            if m:
                return (f"forge-{n}", m.group(1))
        return ("forge", "unknown")

    if "fabricmc" in names:
        return ("fabric", "unknown")

    return ("unknown", "unknown")

# Vonix Guardian jar advice — kept here so the fleet snapshot can recommend a jar.
VG_RELEASE_BASE = "https://github.com/Vonix-Network/VonixGuardian/releases/download/v1.0.0"
def vg_jar(loader: str, mc: str) -> str:
    if loader.startswith("neoforge") and mc.startswith("1.21"):
        return f"{VG_RELEASE_BASE}/vonixguardian-neoforge-1.21.1-1.0.0.jar"
    if loader.startswith("forge"):
        if mc in ("1.18.2", "1.19.2", "1.20.1"):
            return f"{VG_RELEASE_BASE}/vonixguardian-forge-{mc}-1.0.0.jar"
    if loader.startswith("fabric"):
        if mc in ("1.18.2", "1.19.2", "1.20.1", "1.21.1"):
            return f"{VG_RELEASE_BASE}/vonixguardian-fabric-{mc}-1.0.0.jar"
    return "n/a (unsupported MC/loader combo for VG v1.0.0)"

def get_players(sid: str) -> tuple[int, int, list[str]]:
    """Send `list`, sleep, fetch latest.log via signed-download fallback, parse Players Online line."""
    api(f"/api/client/servers/{sid}/command", method="POST", data={"command": "list"})
    time.sleep(2.0)
    text = fetch_log_tail(sid)
    if not text:
        return (-1, -1, [])

    # Three known player-count line shapes:
    #   1. Vanilla:    "There are N of a max of MAX players online: name1, name2"
    #   2. Old:        "There are N/MAX players online: name1, name2"
    #   3. Mod/plugin: "Players Online: N/MAX"  (no name list)
    lines = text.splitlines()
    pat_v1 = re.compile(r"There are (\d+) of a max of (\d+) players online[:\.]?\s*(.*)$", re.I)
    pat_v2 = re.compile(r"There are (\d+)/(\d+) players online:?\s*(.*)$", re.I)
    pat_mod = re.compile(r"Players Online:\s*(\d+)/(\d+)", re.I)
    for ln in reversed(lines[-1500:]):
        m = pat_v1.search(ln) or pat_v2.search(ln)
        if m:
            n, lim, names = m.group(1), m.group(2), m.group(3)
            names_list = [x.strip() for x in names.split(",") if x.strip()] if names else []
            return (int(n), int(lim), names_list)
        m = pat_mod.search(ln)
        if m:
            return (int(m.group(1)), int(m.group(2)), [])
    return (-1, -1, [])

def probe_one(srv: dict, with_players: bool) -> dict:
    sid = srv["identifier"]
    name = srv["name"]
    out = {
        "sid": sid,
        "name": name,
        "memory_limit_mb": srv.get("limits", {}).get("memory"),
        "docker_image": srv.get("docker_image", ""),
        "node": srv.get("node", ""),
    }
    state = get_state(sid)
    out.update(state)
    out["memory_used_mb"] = round(state["memory_bytes"] / 1024 / 1024)
    out["uptime_h"] = round(state["uptime_ms"] / 1000 / 3600, 1) if state["uptime_ms"] else 0
    loader, mc = detect_loader_and_mc(sid)
    out["loader"] = loader
    out["mc"] = mc
    out["vg_jar"] = vg_jar(loader, mc)
    if with_players and state["state"] == "running":
        n, lim, names = get_players(sid)
        out["players_online"] = n
        out["players_max"] = lim
        out["players_names"] = names
    else:
        out["players_online"] = -1
        out["players_max"] = -1
        out["players_names"] = []
    return out

def render_table(rows: list[dict]) -> str:
    if not rows:
        return "(no servers)"
    header = ["NAME", "SID", "STATE", "MC", "LOADER", "RAM", "UPTIME", "PLAYERS"]
    body = []
    for r in rows:
        ram = f"{r['memory_used_mb']}/{r['memory_limit_mb']}M"
        up = f"{r['uptime_h']}h" if r['uptime_h'] else "-"
        if r["players_online"] >= 0:
            ply = f"{r['players_online']}/{r['players_max']}"
            if r["players_names"]:
                ply += " (" + ", ".join(r["players_names"][:4])
                if len(r["players_names"]) > 4:
                    ply += f", +{len(r['players_names'])-4}"
                ply += ")"
        else:
            ply = "?"
        body.append([
            r["name"][:32], r["sid"], r["state"] or "?", r["mc"],
            r["loader"][:24], ram, up, ply
        ])
    widths = [max(len(str(row[i])) for row in [header] + body) for i in range(len(header))]
    fmt = "  ".join(f"{{:<{w}}}" for w in widths)
    lines = [fmt.format(*header), fmt.format(*["-" * w for w in widths])]
    for row in body:
        lines.append(fmt.format(*row))
    return "\n".join(lines)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--json", action="store_true", help="JSON output instead of table")
    p.add_argument("--skip", action="append", default=[], help="Skip server by SID (repeatable)")
    p.add_argument("--filter", default="", help="Only show servers whose name contains this substring (case-insensitive)")
    p.add_argument("--no-players", action="store_true", help="Skip live player count (faster, no console command sent)")
    p.add_argument("--jars", action="store_true", help="Append recommended VonixGuardian v1.0.0 jar URL per server")
    args = p.parse_args()

    servers = list_servers()
    if args.filter:
        servers = [s for s in servers if args.filter.lower() in s["name"].lower()]
    servers = [s for s in servers if s["identifier"] not in args.skip]
    if not servers:
        print("(no matching servers)", file=sys.stderr)
        sys.exit(0)

    rows: list[dict] = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(probe_one, s, not args.no_players): s for s in servers}
        for f in as_completed(futs):
            try:
                rows.append(f.result())
            except Exception as e:
                rows.append({"sid": futs[f]["identifier"], "name": futs[f]["name"], "error": str(e)[:200]})
    rows.sort(key=lambda r: r.get("name", ""))

    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        print(render_table(rows))
        if args.jars:
            print("\nRecommended VonixGuardian v1.0.0 jars:")
            for r in rows:
                if "vg_jar" in r:
                    print(f"  {r['name']:<32}  {r['vg_jar']}")
        if args.skip:
            print(f"\n(skipped: {', '.join(args.skip)})")

if __name__ == "__main__":
    main()
