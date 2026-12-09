#!/usr/bin/env python3
"""mint_panel.py — MintServers game-panel access (Pterodactyl via SSO handoff).

See SKILL.md for the full recipe and gotchas. Workspace copy lives at
~/.hermes/cache/scratch/mint_panel.py — keep the two in sync.

Subcommands: login | status | services | server | stats | api <path> |
             dump <url> [out] | console <cmd> --allow-write
Exit codes: 0 ok, 2 not-logged-in, 3 profile missing, 5 refused.
"""
import os, sys, json, pathlib, argparse

PROFILE = pathlib.Path(os.path.expanduser("~/.hermes/mint-panel-profile"))
BILLING = "https://mintservers.com"
PANEL = "https://panel.mintservers.com"
SERVICE_ID = "33797"
SERVER_ID = "0e680027"
UUID = "0e680027-573b-4e8b-b176-923cf36712ea"
SSO_URL = f"{BILLING}/pterodactyl/{SERVICE_ID}/login-panel"
LIBDIR = os.path.expanduser("~/.hermes/cache/scratch/chromium-libs/root/usr/lib/x86_64-linux-gnu")

os.environ["LD_LIBRARY_PATH"] = LIBDIR + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")

from playwright.sync_api import sync_playwright

ARGS = ["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]


def _ctx(headless=True):
    if not PROFILE.exists():
        print("PROFILE_MISSING", PROFILE); sys.exit(3)
    pw = sync_playwright().start()
    ctx = pw.chromium.launch_persistent_context(
        user_data_dir=str(PROFILE), headless=headless, args=ARGS,
        viewport={"width": 1400, "height": 900})
    return pw, ctx


def _logged_in(page):
    return "/auth/login" not in page.url and "/auth" not in page.url


def _sso(page):
    page.goto(SSO_URL, wait_until="networkidle", timeout=90000)
    return page.url


def _api(page, path):
    return page.evaluate(
        """async (p) => {
            const r = await fetch(p, {headers:{'Accept':'application/json'}});
            return {status: r.status, body: await r.text()};
        }""", path)


def cmd_login():
    print(f"Opening a VISIBLE browser (profile: {PROFILE})")
    pw, ctx = _ctx(headless=False)
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto(BILLING, wait_until="domcontentloaded", timeout=60000)
    input(">>> Log in fully, then press Enter... ")
    page.goto(f"{BILLING}/dashboard", wait_until="domcontentloaded", timeout=60000)
    ok = _logged_in(page)
    print("LOGIN_SAVED" if ok else "LOGIN_NOT_DETECTED", "url=", page.url)
    ctx.close(); pw.stop()
    return 0 if ok else 2


def cmd_status():
    pw, ctx = _ctx()
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto(f"{BILLING}/dashboard", wait_until="networkidle", timeout=90000)
    ok = _logged_in(page)
    print("LOGGED_IN" if ok else "NOT_LOGGED_IN", "url=", page.url)
    ctx.close(); pw.stop()
    return 0 if ok else 2


def cmd_server():
    pw, ctx = _ctx()
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    print("sso ->", _sso(page))
    res = _api(page, f"/api/client/servers/{SERVER_ID}")
    print(json.dumps(json.loads(res["body"]).get("attributes", {}), indent=2))
    ctx.close(); pw.stop()
    return 0


def cmd_stats():
    pw, ctx = _ctx()
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    print("sso ->", _sso(page))
    res = _api(page, f"/api/client/servers/{SERVER_ID}/resources")
    a = json.loads(res["body"]).get("attributes", {})
    r = a.get("resources", {})
    print(json.dumps({
        "state": a.get("current_state"),
        "memory_used_mb": round((r.get("memory_bytes") or 0)/1048576, 1),
        "cpu_percent": r.get("cpu_absolute"),
        "disk_used_mb": round((r.get("disk_bytes") or 0)/1048576, 1),
        "uptime_min": round((r.get("uptime") or 0)/60000, 1),
    }, indent=2))
    ctx.close(); pw.stop()
    return 0


def cmd_api(path):
    pw, ctx = _ctx()
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    _sso(page)
    print(json.dumps(_api(page, path), indent=2)[:4000])
    ctx.close(); pw.stop()
    return 0


def cmd_console(command, allow_write):
    if not allow_write:
        print("REFUSED: console is a write op; pass --allow-write"); return 5
    pw, ctx = _ctx()
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    _sso(page)
    res = page.evaluate(
        """async ([sid, cmd]) => {
            const r = await fetch('/api/client/servers/'+sid+'/command', {
                method:'POST', headers:{'Accept':'application/json','Content-Type':'application/json'},
                body: JSON.stringify({command: cmd})});
            return {status: r.status};
        }""", [SERVER_ID, command])
    print("CONSOLE:", json.dumps(res))
    ctx.close(); pw.stop()
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="MintServers panel access (Pterodactyl via SSO)")
    ap.add_argument("cmd", choices=["login","status","server","stats","api","console"])
    ap.add_argument("arg", nargs="?")
    ap.add_argument("--allow-write", action="store_true")
    a = ap.parse_args()
    if a.cmd == "login": sys.exit(cmd_login())
    if a.cmd == "status": sys.exit(cmd_status())
    if a.cmd == "server": sys.exit(cmd_server())
    if a.cmd == "stats": sys.exit(cmd_stats())
    if a.cmd == "api": sys.exit(cmd_api(a.arg))
    if a.cmd == "console": sys.exit(cmd_console(a.arg, a.allow_write))
