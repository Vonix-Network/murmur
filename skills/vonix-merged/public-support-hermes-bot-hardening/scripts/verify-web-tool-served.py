#!/usr/bin/env python3
"""Prove web_search/web_extract are actually served to the model, end-to-end.

Run as the SERVICE USER against the VENV python (system python lacks httpx and
mis-resolves availability):

  sudo -u <svc> bash -c '
    set -a; source /opt/<svc>/hermes_home/.env 2>/dev/null; set +a
    export HERMES_HOME=/opt/<svc>/hermes_home
    /usr/local/lib/hermes-agent/venv/bin/python /path/to/verify-web-tool-served.py
  '

Steps:
  1. Load the plugin manager FIRST (registers web provider + vonix_* tools).
     Without this the checks below are FALSE NEGATIVES (verified 2026-07-12).
  2. Backend + check_fn availability (check_web_api_key must be True).
  3. registry.get_definitions -> web_search/web_extract must survive check_fn.
  4. LIVE search via the firecrawl provider -> must return real rows.

Exit 0 only if the tool is served AND executes. Any layer that fails prints
WHERE the chain breaks. If all pass and the bot still says "not wired up",
the fault is the MODEL, not the wiring.
"""
import sys
sys.path.insert(0, "/usr/local/lib/hermes-agent")

FAIL = []

# --- Step 1: load plugins (MANDATORY — see module docstring) ---
try:
    from hermes_cli.plugins import get_plugin_manager
    get_plugin_manager().discover_and_load(force=True)
    print("[1] plugins loaded OK")
except Exception as e:
    print(f"[1] PLUGIN LOAD FAILED: {e!r}")
    FAIL.append("plugin-load")

# --- Step 2: backend + check_fn availability ---
try:
    import tools.web_tools as wt
    backend = wt._get_backend()
    avail = wt.check_web_api_key()
    print(f"[2] backend={backend!r}  check_web_api_key()={avail}")
    if not avail:
        print("    -> web tools will be STRIPPED from the schema (check_fn False).")
        print("       firecrawl+use_gateway relies on a Nous OAuth token (hermes auth),")
        print("       NOT an env key; a 'not set' Firecrawl key is fine if OAuth resolves.")
        FAIL.append("check_fn")
except Exception as e:
    print(f"[2] AVAILABILITY PROBE ERROR: {e!r}")
    FAIL.append("availability")

# --- Step 3: registry emits the tools (runs the real check_fn filter) ---
try:
    from tools.registry import registry
    defs = registry.get_definitions({"web_search", "web_extract"}, quiet=True)
    names = sorted({d["function"]["name"] for d in defs})
    print(f"[3] registry.get_definitions -> {names}")
    if "web_search" not in names or "web_extract" not in names:
        print("    -> tool(s) NOT in resolved schema; model literally cannot call them.")
        FAIL.append("schema")
except Exception as e:
    print(f"[3] SCHEMA RESOLVE ERROR: {e!r}")
    FAIL.append("schema")

# --- Step 4: LIVE execution (definitive) ---
try:
    from plugins.web.firecrawl.provider import FirecrawlWebSearchProvider
    p = FirecrawlWebSearchProvider()
    res = p.search("current software version check probe", limit=3)
    ok = bool(res.get("success"))
    rows = res.get("data", {}).get("web", []) if ok else []
    print(f"[4] live search success={ok} rows={len(rows)}")
    if ok and rows:
        print(f"    sample: {(rows[0].get('title') or '')[:60]!r}")
    else:
        print(f"    -> ERROR: {res.get('error')}")
        FAIL.append("live-exec")
except Exception as e:
    print(f"[4] LIVE EXEC ERROR: {e!r}")
    FAIL.append("live-exec")

print()
if FAIL:
    print(f"RESULT: web tool chain BROKEN at: {', '.join(FAIL)}")
    sys.exit(1)
else:
    print("RESULT: web tools are SERVED and EXECUTE. If the bot claims otherwise,")
    print("        the fault is MODEL BEHAVIOR (false self-description), not wiring.")
    sys.exit(0)
