# Token-cost telemetry & cost-blind brain

_Source: `trading/krakencliagent/SKILL.md` split from staged optimization 20260702T230816Z._

`agent/cost_meter.py` writes JSONL `{ts, usd, tokens_in, tokens_out, kind, model}` to `state/cost_log.jsonl`. Pricing for `claude-opus-4-7` on g0i.ai:

| Leg | Rate | Env var |
|---|---|---|
| Input fresh | $0.25/Mtok | `LLM_PRICE_IN_PER_MTOK=0.25` |
| Output | $0.50/Mtok | `LLM_PRICE_OUT_PER_MTOK=0.50` |
| Cache creation | $0.30/Mtok | `LLM_PRICE_CACHE_CREATE_PER_MTOK=0.30` |
| Cache retrieval | FREE | `LLM_PRICE_CACHE_READ_PER_MTOK=0.0` |

Cost formula: `usd = fresh_in × p_in + output × p_out + cache_create × p_cc`. Defaults live in BOTH `agent/planner.py` AND `agent/notifier.py` — update both together.

**Cost-blind brain (operator rule, default ON via `TRADER_COST_BLIND=1`):** the brain MUST NOT see its own spend in any prompt. `cost_meter` still tracks + DMs spend for the operator. Removing this gate distorts trade cadence — never re-add spend to planner prompts without re-checking the flag. Set `TRADER_COST_BLIND=0` to restore cost-aware planning if Anthropic-direct pricing returns.

**Flat pricing → always Opus everywhere.** On g0i.ai, Haiku/Sonnet/Opus cost the same. Defaulting any tier to Haiku is a regression. Tier-0 stays heuristic ($0). Tier-1/2 → Opus. Only swap to Haiku for *latency*, never cost.
