#!/usr/bin/env python3
"""Audit Opus token usage from KrakenCLIAgent logs.

Usage:
    python3 audit_opus_usage.py [logs_dir]

Default logs_dir = /root/DEV/KrakenCLIAgent/logs

Reads agent.jsonl + rotated agent.jsonl.YYYY-MM-DD files, finds records with
a .usage field, computes per-call cost at Opus 4.x LIST pricing, and prints
a per-day breakdown.

PRICING CAVEAT: this uses Anthropic LIST pricing ($15/$75/$1.5/$18.75 per
Mtok for input/output/cache_read/cache_create). KrakenCLIAgent on servercheap
runs on g0i.ai with FLAT pricing ($0.25/$0.50/$0.30/free per Mtok) — confirm
provider via `grep -cE '^ANTHROPIC_BASE_URL=' /root/DEV/KrakenCLIAgent/.env`
before reporting numbers to the operator. If presence=1, divide by ~60.

KNOWN BUG (2026-06-26+): the .usage field is zero-populated in agent.jsonl
after some point on 06-26. Pre-regression dates (06-22 through 06-25) give
real numbers; 06-26+ undercounts. Always cross-check the smoking-gun day
against Anthropic Console for the actual bill.
"""
from __future__ import annotations
import json
import collections
import pathlib
import sys

RATES = {"in": 15.0, "out": 75.0, "cr": 1.5, "cc": 18.75}  # USD per Mtok, Opus 4.x list


def cost(u: dict) -> float:
    return (
        (u.get("input_tokens", 0) or 0) * RATES["in"]
        + (u.get("output_tokens", 0) or 0) * RATES["out"]
        + (u.get("cache_read_input_tokens", 0) or 0) * RATES["cr"]
        + (u.get("cache_creation_input_tokens", 0) or 0) * RATES["cc"]
    ) / 1_000_000.0


def main() -> int:
    logs_dir = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "/root/DEV/KrakenCLIAgent/logs")
    if not logs_dir.is_dir():
        print(f"ERROR: {logs_dir} not a directory", file=sys.stderr)
        return 1

    files = sorted(logs_dir.glob("agent.jsonl*"))
    if not files:
        print(f"ERROR: no agent.jsonl* files in {logs_dir}", file=sys.stderr)
        return 1

    totals = collections.defaultdict(lambda: [0, 0.0])  # day -> [calls, usd]
    per_call_samples = []

    for p in files:
        # Day key: agent.jsonl.2026-06-22 -> "2026-06-22"; agent.jsonl -> "current"
        suffix = p.name[len("agent.jsonl"):].lstrip(".")
        day = suffix or "current"
        try:
            fh = p.open()
        except OSError as e:
            print(f"WARN: can't read {p}: {e}", file=sys.stderr)
            continue
        for line in fh:
            try:
                d = json.loads(line)
            except Exception:
                continue
            u = d.get("usage") or d.get("u")
            if not isinstance(u, dict):
                continue
            if not any(u.get(k) for k in ("input_tokens", "cache_read_input_tokens",
                                          "output_tokens", "cache_creation_input_tokens")):
                continue
            totals[day][0] += 1
            c = cost(u)
            totals[day][1] += c
            if len(per_call_samples) < 5:
                per_call_samples.append((day, u, c))
        fh.close()

    if not totals:
        print("No usage records found. Either logs are empty or the .usage field is broken.")
        return 0

    grand_calls = sum(n for n, _ in totals.values())
    grand_usd = sum(d for _, d in totals.values())
    print(f"Total: {grand_calls} calls, ~${grand_usd:.2f} (Opus 4.x LIST pricing)")
    print()
    print(f"{'Day':>15}  {'Calls':>6}  {'Spend':>10}  {'Avg/call':>10}")
    print(f"{'-'*15}  {'-'*6}  {'-'*10}  {'-'*10}")
    for day in sorted(totals):
        n, usd = totals[day]
        avg = usd / max(n, 1)
        print(f"{day:>15}  {n:>6}  ${usd:>8.2f}  ${avg:>8.3f}")

    if per_call_samples:
        print()
        print("Sample calls (verify usage shape is being logged correctly):")
        for day, u, c in per_call_samples:
            in_t = u.get("input_tokens", 0)
            out_t = u.get("output_tokens", 0)
            cr_t = u.get("cache_read_input_tokens", 0)
            cc_t = u.get("cache_creation_input_tokens", 0)
            print(f"  [{day}] in={in_t} out={out_t} cr={cr_t} cc={cc_t}  ${c:.4f}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
