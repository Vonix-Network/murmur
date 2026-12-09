#!/usr/bin/env python3
"""Probe a Pterodactyl schedule's real constraints instead of assuming them.

Answers, empirically, for THIS panel build:
  - is time_offset seconds or minutes?
  - what is the maximum time_offset?
  - are negative offsets accepted?
  - what task fields does the API require?

Creates one throwaway INACTIVE schedule named __probe_limits_do_not_use and
deletes it at the end. No server action is ever queued (is_active=False and the
probe tasks are inert `say` commands).

Run this BEFORE building any countdown/restart ladder. Hard-coding units or
bounds from another panel's docs is how you ship a ladder that fires in seconds.

Usage:  python3 probe_schedule_limits.py <SERVICE_ID> <SERVER_ID>
"""
import os, sys, json, uuid

os.environ.setdefault("LD_LIBRARY_PATH", os.path.expanduser(
    "~/.hermes/cache/scratch/chromium-libs/root/usr/lib/x86_64-linux-gnu"))
from playwright.sync_api import sync_playwright

SERVICE_ID = sys.argv[1] if len(sys.argv) > 1 else "33797"
SERVER_ID = sys.argv[2] if len(sys.argv) > 2 else "0e680027"
PROFILE = os.path.expanduser("~/.hermes/mint-panel-profile")
BILLING_SSO = f"https://mintservers.com/pterodactyl/{SERVICE_ID}/login-panel"
PANEL = "https://panel.mintservers.com"

# Writes need the panel's CSRF meta, and the response must not be truncated
# mid-string (json.loads -> Unterminated string).
JS = """async ([m,p,b]) => {
    const meta=document.querySelector('meta[name="csrf-token"]');
    const opts={method:m, credentials:'same-origin',
        headers:{'Accept':'application/json','Content-Type':'application/json',
                 'X-CSRF-TOKEN':meta?meta.getAttribute('content'):''}};
    if(b!==null) opts.body=JSON.stringify(b);
    const r=await fetch(p,opts);
    return {s:r.status, b:(await r.text()).slice(0,20000)};
}"""


def call(page, m, p, b=None):
    return page.evaluate(JS, [m, p, b])


def detail(resp):
    try:
        return json.loads(resp["b"])["errors"][0]["detail"]
    except Exception:
        return resp["b"][:200]


with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        PROFILE, headless=True,
        args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"],
        viewport={"width": 1600, "height": 1000})
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    # SSO handoff first, then a PANEL page so the CSRF meta is present.
    page.goto(BILLING_SSO, wait_until="networkidle", timeout=90000)
    page.goto(f"{PANEL}/server/{SERVER_ID}/schedules",
              wait_until="networkidle", timeout=90000)

    if not page.evaluate("() => !!document.querySelector('meta[name=\"csrf-token\"]')"):
        print("NO_CSRF_META — session may be logged out; re-run the visible login")
        ctx.close(); sys.exit(2)

    body = {"name": "__probe_limits_do_not_use", "is_active": False,
            "only_when_online": False, "minute": "0", "hour": "0",
            "day_of_month": "*", "month": "*", "day_of_week": "*",
            "timezone": "America/New_York"}
    r = call(page, "POST", f"/api/client/servers/{SERVER_ID}/schedules", body)
    print("create schedule:", r["s"], detail(r) if r["s"] not in (200, 201) else "OK")
    if r["s"] not in (200, 201):
        print("cannot write schedules — check abilities/CSRF")
        ctx.close(); sys.exit(1)

    sid = json.loads(r["b"])["attributes"]["id"]

    print("\n-- time_offset acceptance --")
    for off in (0, 1, -1, 900, 901):
        t = call(page, "POST", f"/api/client/servers/{SERVER_ID}/schedules/{sid}/tasks",
                 {"action": "command", "payload": "say probe", "time_offset": off})
        verdict = "ACCEPTED" if t["s"] in (200, 201) else detail(t)
        print(f"  offset={off:<5} -> {t['s']} {verdict}")

    print("\n-- read back with units resolved --")
    rb = call(page, "GET", f"/api/client/servers/{SERVER_ID}/schedules/{sid}")
    a = json.loads(rb["b"])["attributes"]
    for t in sorted(a["relationships"]["tasks"]["data"],
                    key=lambda x: x["attributes"]["time_offset"]):
        ta = t["attributes"]
        print(f"  offset={ta['time_offset']}")

    print("\n-- cleanup --")
    print("  delete:", call(page, "DELETE",
          f"/api/client/servers/{SERVER_ID}/schedules/{sid}")["s"])
    print("\nCross-check the UI: each task renders its delay as e.g. '15s later'."
          "\nIf your intended gap was minutes, your values are in the wrong unit.")
    ctx.close()
