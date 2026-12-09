#!/usr/bin/env python3
"""Cheap model-route gate: entitlement, latency, tool emission, thinking leak.

Runs gate 1-3 of the model-fit gate order against ONE exact route, without a
pipeline, without touching live routing, and without printing credentials.

It sends a real tool schema and asks a question that can only be answered by
calling it, so the result distinguishes:
  * route unusable            -> HTTP error / 402 / 403 body is surfaced
  * route usable, no tools    -> answered in prose, tool_calls absent
  * route usable, tools work  -> tool_calls present with the expected name
  * thinking leak             -> reasoning_tokens share of completion_tokens

Usage:
  route-tool-probe.py chat      BASE KEY_ENV MODEL [--tool NAME] [--repeat N]
  route-tool-probe.py anthropic BASE KEY_ENV MODEL [--tool NAME] [--repeat N]

  BASE     e.g. https://api.example.com/v1        (no trailing /chat/completions)
  KEY_ENV  the NAME of the environment variable holding the key (never the key)
  MODEL    the exact model id the provider serves

Examples:
  route-tool-probe.py chat      https://api.g0i.ai/v1                G0I_API_KEY     deepseek-v4.1-flash
  route-tool-probe.py anthropic https://api.g0i.ai                    G0I_API_KEY     claude-haiku-5-5
  route-tool-probe.py chat      https://inference.celeris.ai/celeris-1-magnus/v1 CELERIS_API_KEY celeris-1-magnus

Exit codes:
  0  route usable and emitted the expected tool call on every repeat
  3  route usable but no tool call emitted
  4  route returned an error (entitlement, quota, bad id, wrong base)
  2  usage error
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request

TOOL_NAME_DEFAULT = "vonix_mc_servers"
TOOL_DESC = "List the Minecraft servers currently registered on Vonix."
TOOL_SCHEMA = {"type": "object", "properties": {}, "required": []}
QUESTION = "How many Minecraft servers are listed on Vonix? Use the tool, do not guess."
SYSTEM = "You are a support agent. Use the tools you are given when the question needs live data."
MAX_TOKENS = 800  # reasoning models eat a small budget entirely on reasoning


def usage(msg: str = "") -> None:
    if msg:
        print("ERROR: " + msg, file=sys.stderr)
    print(__doc__, file=sys.stderr)
    sys.exit(2)


def chat_body(model: str, tool: str, thinking_off: bool) -> dict:
    body = {
        "model": model,
        "max_tokens": MAX_TOKENS,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": QUESTION},
        ],
        "tools": [{
            "type": "function",
            "function": {"name": tool, "description": TOOL_DESC, "parameters": TOOL_SCHEMA},
        }],
        "tool_choice": "auto",
    }
    if thinking_off:
        # Top-level form. Some routes ignore it and require the nested
        # chat_template_kwargs form -- the leak ratio below is what tells you.
        body["enable_thinking"] = False
    return body


def anthropic_body(model: str, tool: str) -> dict:
    return {
        "model": model,
        "max_tokens": MAX_TOKENS,
        "system": SYSTEM,
        "messages": [{"role": "user", "content": QUESTION}],
        "tools": [{
            "name": tool,
            "description": TOOL_DESC,
            "input_schema": TOOL_SCHEMA,
        }],
    }


def post(url: str, headers: dict, body: dict, timeout: float = 120.0):
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(), headers=headers, method="POST"
    )
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.load(resp)
            return payload, time.time() - t0, None
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = exc.read().decode("utf-8", "replace")[:600]
        except Exception:
            pass
        return None, time.time() - t0, "HTTP %s: %s" % (exc.code, detail)
    except Exception as exc:  # transport, DNS, timeout
        return None, time.time() - t0, "%s: %s" % (type(exc).__name__, exc)


def read_chat(payload: dict):
    choice = (payload.get("choices") or [{}])[0]
    msg = choice.get("message") or {}
    calls = msg.get("tool_calls") or []
    names = []
    for c in calls:
        fn = (c or {}).get("function") or {}
        if fn.get("name"):
            names.append(fn["name"])
    usage = payload.get("usage") or {}
    details = usage.get("completion_tokens_details") or {}
    return {
        "finish": choice.get("finish_reason"),
        "tool_names": names,
        "content_chars": len(msg.get("content") or ""),
        "prompt_tokens": int(usage.get("prompt_tokens") or 0),
        "completion_tokens": int(usage.get("completion_tokens") or 0),
        "reasoning_tokens": int(details.get("reasoning_tokens") or 0),
    }


def read_anthropic(payload: dict):
    blocks = payload.get("content") or []
    names = [b.get("name") for b in blocks if isinstance(b, dict) and b.get("type") == "tool_use"]
    text = "".join(b.get("text") or "" for b in blocks if isinstance(b, dict) and b.get("type") == "text")
    usage = payload.get("usage") or {}
    return {
        "finish": payload.get("stop_reason"),
        "tool_names": [n for n in names if n],
        "content_chars": len(text),
        "prompt_tokens": int(usage.get("input_tokens") or 0),
        "completion_tokens": int(usage.get("output_tokens") or 0),
        "reasoning_tokens": int(
            ((usage.get("completion_tokens_details") or {}).get("reasoning_tokens")) or 0
        ),
    }


def main() -> int:
    args = [a for a in sys.argv[1:]]
    if len(args) < 4:
        usage("need MODE BASE KEY_ENV MODEL")
    mode, base, key_env, model = args[0], args[1].rstrip("/"), args[2], args[3]
    rest = args[4:]
    tool = TOOL_NAME_DEFAULT
    repeat = 2
    thinking_off = True
    i = 0
    while i < len(rest):
        if rest[i] == "--tool" and i + 1 < len(rest):
            tool = rest[i + 1]
            i += 2
        elif rest[i] == "--repeat" and i + 1 < len(rest):
            repeat = max(1, int(rest[i + 1]))
            i += 2
        elif rest[i] == "--thinking-on":
            thinking_off = False
            i += 1
        else:
            usage("unknown argument %r" % rest[i])

    if mode not in ("chat", "anthropic"):
        usage("MODE must be 'chat' or 'anthropic'")

    key = os.environ.get(key_env)
    if not key:
        print("ERROR: environment variable %s is not set (name only, never inline the key)" % key_env)
        return 4

    if mode == "chat":
        url = base + "/chat/completions"
        headers = {"Authorization": "Bearer " + key, "content-type": "application/json"}
        body = chat_body(model, tool, thinking_off)
        reader = read_chat
    else:
        # Anthropic-shaped base carries no /v1 in the BASE argument; accept both
        # `https://host` and `https://host/v1`.
        url = base + ("/messages" if base.endswith("/v1") else "/v1/messages")
        headers = {
            "x-api-key": key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        body = anthropic_body(model, tool)
        reader = read_anthropic

    print("route: mode=%s model=%s url=%s key_env=%s tool=%s" % (mode, model, url, key_env, tool))

    ok_turns = 0
    latencies = []
    for n in range(1, repeat + 1):
        payload, dt, err = post(url, headers, body)
        latencies.append(dt)
        if err:
            print("  call %d: ERROR in %.2fs  %s" % (n, dt, err))
            if n == repeat and ok_turns == 0:
                print("VERDICT: ROUTE_ERROR -- unusable as dispatched (see body above)")
                return 4
            continue
        row = reader(payload)
        leak = (
            100.0 * row["reasoning_tokens"] / row["completion_tokens"]
            if row["completion_tokens"]
            else 0.0
        )
        emitted = tool in row["tool_names"]
        if emitted:
            ok_turns += 1
        print(
            "  call %d: %.2fs finish=%s tools=%s text=%dch in=%d out=%d reasoning=%d (%.0f%% of out)"
            % (
                n, dt, row["finish"], row["tool_names"] or "[]", row["content_chars"],
                row["prompt_tokens"], row["completion_tokens"], row["reasoning_tokens"], leak,
            )
        )

    if latencies:
        print("  latency min=%.2fs max=%.2fs" % (min(latencies), max(latencies)))
    print("  tool emitted on %d/%d calls" % (ok_turns, repeat))

    if ok_turns == repeat:
        print("VERDICT: ROUTE_TOOL_OK -- cheap gates 1-2 pass on this exact wire shape.")
        print("         thinking_leak needs a non-zero reasoning share to be read as a defect;")
        print("         if reasoning share is high while --thinking-off was sent, the disable")
        print("         flag is in a shape this route ignores (see hermes-model-routing).")
        return 0
    if ok_turns:
        print("VERDICT: INTERMITTENT -- tool emission is not stable; re-run before ranking.")
        return 3
    print("VERDICT: NO_TOOL_CALL -- usable but did not call the offered tool on this shape.")
    return 3


if __name__ == "__main__":
    sys.exit(main())
