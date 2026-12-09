#!/usr/bin/env python3
"""
Multi-viewport browser gate for a built static candidate.

Serves the candidate's built output over a local HTTP server and captures real
Chromium screenshots at every route x viewport, plus computed-geometry checks for
the failure modes that only appear at render time (horizontal overflow, the widest
offending element, console errors).

Why this exists: a CLI worker and an LLM verifier normally have no browser tool, so
they verify layout by reading built HTML and CSS breakpoints. That is NOT a render.
This closes the no-browser residual as a real gate instead of a claimed pass.

Usage:
    python3 multiviewport-capture.py <dist_dir> [out_dir] [route1 route2 ...]

Read-only against the candidate: it never writes into the candidate tree.

--- Playwright/Chromium version mismatch ---------------------------------------
The installed python playwright package and the chromium build on disk are versioned
independently. When they disagree, `p.chromium.launch()` fails and prints a
"playwright install" banner that looks like nothing is installed, while a perfectly
good chromium binary sits in ~/.cache/ms-playwright. Do NOT run `playwright install`
(that is a multi-hundred-MB download). Find the real binary and pass it explicitly:

    find ~/.cache/ms-playwright -maxdepth 3 -type f -name chrome

Prefer `chrome-linux64/chrome` (newer) over `chrome-linux/chrome` (older layout).
This script resolves it automatically.

--- Reading the results --------------------------------------------------------
CORS console errors are EXPECTED and are not defects. A local test origin
(http://127.0.0.1:PORT) is not in the API's origin allowlist, so every live call
correctly refuses. That is the security config working. The consequence is that the
local gate CANNOT show you populated live data — the data surfaces render their
unavailable/empty states. Re-run this same gate against the real preview host after
deploy, where CORS permits the calls, to see live data render for real.

Do not spoof CORS to make screenshots look full. Split the console output into
CORS-origin refusals (expected) and everything else (investigate) before reporting.
"""
import collections
import json
import os
import sys
import http.server
import socketserver
import threading
from functools import partial

VIEWPORTS = [("mobile", 390, 844), ("tablet", 834, 1112), ("desktop", 1440, 900)]
DEFAULT_ROUTES = ["/", "/worlds", "/ledger", "/bench", "/commons", "/signal"]
PORT = 8791


def find_chrome():
    import glob
    pats = [
        os.path.expanduser("~/.cache/ms-playwright/chromium-*/chrome-linux64/chrome"),
        os.path.expanduser("~/.cache/ms-playwright/chromium-*/chrome-linux/chrome"),
    ]
    hits = []
    for p in pats:
        hits.extend(sorted(glob.glob(p)))
    return hits[-1] if hits else None


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    dist = os.path.abspath(sys.argv[1])
    out = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else "/var/tmp/browser-gate"
    routes = sys.argv[3:] or DEFAULT_ROUTES

    if not os.path.isdir(dist):
        raise SystemExit(f"dist not found: {dist}")
    os.makedirs(out, exist_ok=True)

    chrome = find_chrome()
    if not chrome:
        raise SystemExit(
            "no chromium found under ~/.cache/ms-playwright — install once with "
            "`playwright install chromium`"
        )

    handler = partial(Handler, directory=dist)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    from playwright.sync_api import sync_playwright

    results, console = [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=chrome,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        for vname, w, h in VIEWPORTS:
            ctx = browser.new_context(
                viewport={"width": w, "height": h}, device_scale_factor=1
            )
            page = ctx.new_page()
            page.on(
                "console",
                lambda m, v=vname: console.append(
                    {"viewport": v, "type": m.type, "text": m.text[:300]}
                )
                if m.type == "error"
                else None,
            )
            for route in routes:
                rec = {"viewport": vname, "route": route}
                try:
                    r = page.goto(
                        f"http://127.0.0.1:{PORT}{route}",
                        wait_until="networkidle",
                        timeout=25000,
                    )
                    rec["http_status"] = r.status if r else None
                    page.wait_for_timeout(700)
                    rec.update(
                        page.evaluate(
                            """() => {
                        const de = document.documentElement, b = document.body;
                        const overflow = Math.max(de.scrollWidth, b ? b.scrollWidth : 0)
                                         - window.innerWidth;
                        let worst = null, worstRight = window.innerWidth;
                        for (const el of document.querySelectorAll('body *')) {
                            const r = el.getBoundingClientRect();
                            if (!r.width || !r.height) continue;
                            if (r.right > worstRight + 1) {
                                worstRight = r.right;
                                worst = (el.tagName || '') + '.' + (
                                    typeof el.className === 'string'
                                      ? el.className.slice(0, 80) : '');
                            }
                        }
                        return {
                            overflowPx: overflow,
                            worstOverflowEl: worst,
                            docHeight: de.scrollHeight,
                            title: document.title,
                            h1: (document.querySelector('h1') || {}).innerText || null,
                            bodyTextLen: b ? b.innerText.length : 0,
                        };
                    }"""
                        )
                    )
                    rec["overflow"] = rec["overflowPx"] > 1
                    shot = os.path.join(
                        out, f"{vname}__{route.strip('/').replace('/', '_') or 'root'}.png"
                    )
                    page.screenshot(path=shot, full_page=True)
                    rec["screenshot"], rec["screenshot_bytes"] = shot, os.path.getsize(shot)
                except Exception as e:
                    rec["error"] = f"{type(e).__name__}: {e}"[:300]
                results.append(rec)
            ctx.close()
        browser.close()
    httpd.shutdown()

    cors = [c for c in console if "CORS policy" in c["text"]]
    other = [c for c in console if "CORS policy" not in c["text"]]
    summary = {
        "dist": dist,
        "chrome": chrome,
        "captures": len(results),
        "overflow_failures": [r for r in results if r.get("overflow")],
        "fetch_errors": [r for r in results if r.get("error")],
        "non_200": [r for r in results if r.get("http_status") not in (200, None)],
        "console_errors_total": len(console),
        "console_cors_expected": len(cors),
        "console_other_investigate": len(other),
        "other_console_detail": collections.Counter(
            c["text"] for c in other
        ).most_common(15),
        "results": results,
        "console_raw": console,
    }
    with open(os.path.join(out, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    print(
        f"captures={len(results)} overflow_failures={len(summary['overflow_failures'])} "
        f"non_200={len(summary['non_200'])} fetch_errors={len(summary['fetch_errors'])}"
    )
    print(
        f"console: cors_expected={len(cors)} other_investigate={len(other)}"
        f"  (CORS is expected from a local origin; re-run on the real host for live data)"
    )
    for f_ in summary["overflow_failures"]:
        print("  OVERFLOW:", f_["viewport"], f_["route"], f_.get("worstOverflowEl"))
    for e in summary["fetch_errors"]:
        print("  FETCH ERROR:", e["viewport"], e["route"], e.get("error"))
    for t, n in summary["other_console_detail"]:
        print(f"  INVESTIGATE [{n}x] {t[:150]}")


if __name__ == "__main__":
    main()
