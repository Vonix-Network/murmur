#!/usr/bin/env python3
"""Prompt-cache retention probe: is the cache broken, unreported, or the provider's fault?

Sends ONE byte-identical body N times per route. The sequence matters, not the total:
  * nothing reported at all      -> the route exposes no cache telemetry on that call
  * a MOVING count              -> provider-side (backend rotation / cache expiry)
  * stable, climbing then held  -> prefix cache works; the lever is prefix stability

Reads keys from the environment by NAME only; never prints a value. No third-party deps.

Usage:
    ROUTES='muse:https://host/v1:ENV_VAR:model-id:512' python3 cache_retention_probe.py

ROUTES is colon-separated label:base:key_env:model:max_tokens, comma-separated per route.
Keep max_tokens realistic (>= 512): a diffusion/reasoning model returns content:null at a
small cap because the budget went to reasoning, which is not a cache finding.
"""
import json
import os
import sys
import time
import urllib.request

N = int(os.environ.get("N", "6"))
PREFIX = os.environ.get("PREFIX", "You are a helpful support agent. " * 300)
Q = os.environ.get("Q", "Name one Minecraft block in five words or fewer.")
ROUTES = os.environ.get("ROUTES", "")

if not ROUTES:
    print(__doc__)
    sys.exit(2)

out = {}
for spec in ROUTES.split(","):
    label, base, env, model, cap = spec.split(":")
    cap = int(cap)
    key = os.environ.get(env, "")
    print("=== %s %s (keylen %d)" % (label, model, len(key)), flush=True)
    if not key:
        print("  %s is not set" % env, flush=True)
        continue
    body = json.dumps({
        "model": model, "max_tokens": cap, "temperature": 0.6,
        "messages": [{"role": "system", "content": PREFIX},
                     {"role": "user", "content": Q}],
    }).encode()
    rows = []
    for i in range(N):
        req = urllib.request.Request(
            base + "/chat/completions", data=body, method="POST",
            headers={"Authorization": "Bearer " + key,
                     "content-type": "application/json"})
        t0 = time.time()
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                raw = json.loads(r.read())
        except Exception as exc:                 # noqa: BLE001 - report, never crash
            print("  call%d FAILED %s" % (i + 1, type(exc).__name__), flush=True)
            continue
        u = raw.get("usage") or {}
        det = u.get("prompt_tokens_details") or {}
        cached = det.get("cached_tokens")
        anthropic = u.get("cache_read_input_tokens")
        # Take max of the two namespaces; an absent block is NOT a zero.
        reported = None if (cached is None and anthropic is None) else max(
            cached or 0, anthropic or 0)
        rows.append(reported)
        print("  call%d %5dms in=%s cached=%s cache_read=%s write=%s"
              % (i + 1, (time.time() - t0) * 1000, u.get("prompt_tokens"),
                 cached, anthropic, u.get("cache_creation_input_tokens")), flush=True)
        time.sleep(2)
    out[label] = rows

print()
for label, rows in out.items():
    vals = [v for v in rows if v is not None]
    if not vals:
        verdict = "NO cache telemetry reported on any call"
    elif len(set(vals)) > 1:
        verdict = "OSCILLATES on identical input -> provider-side, not our prompt"
    else:
        verdict = "STABLE at %s" % vals[0]
    print("RESULT %-14s %s -> %s" % (label, rows, verdict))
