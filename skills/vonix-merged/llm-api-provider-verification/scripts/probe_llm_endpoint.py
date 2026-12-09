#!/usr/bin/env python3
"""Probe an LLM endpoint for OpenAI/Anthropic compatibility and proxy fingerprints.

No secrets are hardcoded or printed. Provide:
  LLM_PROBE_BASE_URL=https://example.com
  LLM_PROBE_API_KEY=sk-...
  LLM_PROBE_MODEL=claude-sonnet-5

Optional:
  LLM_PROBE_TIMEOUT=75
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Dict, Optional, Tuple

BASE = os.environ.get("LLM_PROBE_BASE_URL", "").rstrip("/")
KEY = os.environ.get("LLM_PROBE_API_KEY", "")
MODEL = os.environ.get("LLM_PROBE_MODEL", "")
TIMEOUT = int(os.environ.get("LLM_PROBE_TIMEOUT", "75"))

if not BASE or not KEY or not MODEL:
    print("Set LLM_PROBE_BASE_URL, LLM_PROBE_API_KEY, and LLM_PROBE_MODEL", file=sys.stderr)
    sys.exit(2)

print(f"base={BASE}")
print(f"model={MODEL}")
print(f"key_sha256_12={hashlib.sha256(KEY.encode()).hexdigest()[:12]}")

SAFE_HEADERS = {
    "server", "date", "content-type", "x-request-id", "request-id", "cf-ray",
    "anthropic-version", "anthropic-organization-id",
    "anthropic-ratelimit-requests-limit", "anthropic-ratelimit-requests-remaining",
    "anthropic-ratelimit-tokens-limit", "anthropic-ratelimit-tokens-remaining",
}


def request(name: str, method: str, path: str, headers: Dict[str, str], body: Optional[dict] = None) -> Tuple[Optional[int], Any]:
    data = json.dumps(body).encode() if body is not None else None
    hs = dict(headers)
    if body is not None:
        hs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(BASE + path, data=data, headers=hs, method=method)
    start = time.time()
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            raw = resp.read().decode("utf-8", "replace")
            elapsed = time.time() - start
            safe = {k: v for k, v in resp.headers.items() if k.lower() in SAFE_HEADERS}
            print(f"\n## {name} OK status={resp.status} elapsed={elapsed:.2f}s")
            print("headers=" + json.dumps(safe, indent=2))
            try:
                obj = json.loads(raw)
                print(json.dumps(obj, indent=2)[:2500])
                return resp.status, obj
            except Exception:
                print(raw[:2500])
                return resp.status, raw
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        elapsed = time.time() - start
        safe = {k: v for k, v in e.headers.items() if k.lower() in SAFE_HEADERS}
        print(f"\n## {name} HTTP status={e.code} elapsed={elapsed:.2f}s")
        print("headers=" + json.dumps(safe, indent=2))
        print(raw[:2500])
        return e.code, raw
    except Exception as e:
        print(f"\n## {name} ERROR {type(e).__name__}: {e}")
        return None, str(e)

bearer = {"Authorization": f"Bearer {KEY}"}
anth = {"x-api-key": KEY, "anthropic-version": "2023-06-01"}

# Discovery and basic OpenAI-compatible probes.
request("openai models", "GET", "/models", bearer)
request("openai v1 models", "GET", "/v1/models", bearer)
openai_body = {
    "model": MODEL,
    "messages": [{"role": "user", "content": "Reply exactly: PONG-17"}],
    "max_tokens": 20,
    "temperature": 0,
}
request("openai chat", "POST", "/chat/completions", bearer, openai_body)
request("openai v1 chat", "POST", "/v1/chat/completions", bearer, openai_body)

# Anthropic-compatible probes.
anth_body = {
    "model": MODEL,
    "max_tokens": 64,
    "system": "Answer exactly with ANTHROPIC-PONG-23.",
    "messages": [{"role": "user", "content": "ping"}],
}
request("anthropic messages", "POST", "/messages", anth, anth_body)
request("anthropic v1 messages", "POST", "/v1/messages", anth, anth_body)
request("anthropic no version", "POST", "/messages", {"x-api-key": KEY}, anth_body)

# Claude Sonnet 5 API-fidelity probes. These are expected 400 on first-party Sonnet 5.
for field, value in [("temperature", 0.2), ("top_p", 0.5), ("top_k", 10)]:
    b = {"model": MODEL, "max_tokens": 40, "messages": [{"role": "user", "content": "Reply OK."}], field: value}
    request(f"sonnet5_sampling_{field}", "POST", "/messages", anth, b)

thinking_body = {
    "model": MODEL,
    "max_tokens": 80,
    "thinking": {"type": "enabled", "budget_tokens": 1024},
    "messages": [{"role": "user", "content": "Reply OK."}],
}
request("sonnet5_manual_thinking", "POST", "/messages", anth, thinking_body)

prefill_body = {
    "model": MODEL,
    "max_tokens": 80,
    "messages": [
        {"role": "user", "content": "Complete this:"},
        {"role": "assistant", "content": "The answer is"},
    ],
}
request("sonnet_prefill", "POST", "/messages", anth, prefill_body)
