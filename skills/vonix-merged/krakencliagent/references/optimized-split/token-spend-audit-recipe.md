# Token-spend audit recipe

_Source: `trading/krakencliagent/SKILL.md` split from staged optimization 20260702T230816Z._

When operator says "how much have I spent" / "my Anthropic bill looks high" / "is the bot bleeding money" — three sources to reconcile, ranked by trust:

1. **Anthropic Console / provider dashboard** = ground truth. This is the bill. Everything else is an estimate.
2. **`logs/agent.jsonl` `.usage` field** — per-call breakdown, only trustworthy on pre-regression dates (see pitfall above; broken from 06-26+). Useful for finding outlier days and per-call cost distribution.
3. **`state/cost_log.jsonl`** — `cost_meter.record_wake()` emissions. Lags behind real spend because `_self_memory` injections and tool-loop continuations aren't always counted.

Recipe (run from `/root/DEV/KrakenCLIAgent`):

```bash
# Find candidate rotated logs
ls -la logs/agent.jsonl* 2>/dev/null

# Per-day spend breakdown — Opus 4.x list pricing (in/out/cache_read/cache_create per Mtok)
python3 <<'PY'
import json, collections, pathlib
RATES = {"in": 15.0, "out": 75.0, "cr": 1.5, "cc": 18.75}  # USD/Mtok, Opus 4.x list
def cost(u):
    return ((u.get("input_tokens",0) or 0)*RATES["in"]
          + (u.get("output_tokens",0) or 0)*RATES["out"]
          + (u.get("cache_read_input_tokens",0) or 0)*RATES["cr"]
          + (u.get("cache_creation_input_tokens",0) or 0)*RATES["cc"]) / 1e6
totals = collections.defaultdict(lambda: [0, 0.0])  # day -> [calls, usd]
for p in sorted(pathlib.Path("logs").glob("agent.jsonl*")):
    day = p.suffix.lstrip(".") if "." in p.name[len("agent.jsonl"):] else "current"
    for line in p.open():
        try: d = json.loads(line)
        except Exception: continue
        u = d.get("usage")
        if isinstance(u, dict) and any(u.get(k) for k in ("input_tokens","cache_read_input_tokens")):
            totals[day][0] += 1
            totals[day][1] += cost(u)
for day in sorted(totals):
    n, usd = totals[day]
    print(f"{day:>15}  {n:>6} calls  ${usd:>8.2f}  avg ${usd/max(n,1):.3f}/call")
PY
```

**Important pricing caveat:** if the box is on a custom provider (g0i.ai, Bedrock, etc.), the per-Mtok rates above are wrong — for KrakenCLIAgent specifically, g0i.ai is **$0.25/$0.50/$0.30/free** per Mtok (~60× cheaper than Opus list). Always confirm provider FIRST:

```bash
grep -cE '^ANTHROPIC_BASE_URL=' /root/DEV/KrakenCLIAgent/.env  # presence-only
# 1 = custom provider, check `notifier.py` / `planner.py` for LLM_PRICE_* envs
# 0 = Anthropic-direct, list pricing applies
```

**Smoking-gun pattern (what runaway-bot looks like):** one day with 100×–1000× the expected call count vs all neighboring days. Expected count = `(24h × 60min) / cron_interval_minutes`. For `every 45m` that's 32 calls/day. Anything above ~100/day on a 45-min cron is a runaway loop — usually `handle_tick.py` getting stuck retrying a failed tick-request and the watcher pumping new ones faster than the cron can drain. Check `state/tick_requests/` queue depth + `state/tick_requests/processed/` archive growth rate.

**Operator answer template:**
> "Real cost: ~$X over Y days, with $Z of it concentrated on `<date>` (~N calls). Average day is $W."
> Then: smoking gun (if any) + provider clarification (Anthropic vs custom) + what's stopped now.
