#!/usr/bin/env python3
"""Conclusive test: execute a REAL web_search through the firecrawl provider.

This is Rung 4 of the wiring ladder — the only test that proves the web tool
chain works end-to-end. If it returns success with result rows, the wiring is
100% functional and any "I don't have web_search" from the bot is a MODEL
refusal, not a config bug.

Run with the Hermes VENV python, sourcing the service .env, as the service
user (see web-tool-availability-probe.py header for the exact wrapper).
"""
import sys

sys.path.insert(0, "/usr/local/lib/hermes-agent")

try:
    from plugins.web.firecrawl.provider import FirecrawlWebSearchProvider
    p = FirecrawlWebSearchProvider()
    print("is_available:", p.is_available())
    print("running live search...")
    res = p.search("current Minecraft Java version", limit=3)
    print("success:", res.get("success"))
    if res.get("success"):
        web = res.get("data", {}).get("web", [])
        print("num results:", len(web))
        for r in web[:3]:
            print("  -", (r.get("title") or "")[:70],
                  "|", (r.get("url") or "")[:60])
    else:
        print("ERROR:", res.get("error"))
except Exception as e:  # noqa: BLE001
    import traceback
    print("EXCEPTION:", repr(e))
    traceback.print_exc()
