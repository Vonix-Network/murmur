# Deterministic pre-Opus gates (skip the LLM when the answer is mechanical)

_Source: `trading/krakencliagent/SKILL.md` split from staged optimization 20260702T230816Z._

Pattern: when (regime × config × position) makes the decision mechanically `hold`, emit the hold deterministically in `handle_tick.py` BEFORE the brain call. Saves the Opus tick AND keeps the decision DB populated with a structured `deny_reason`.

Canonical case discovered 2026-06-25: all majors in `trend_down`, spot-only (`futures.enabled=False`), strategy book has no long-side trend_down entry. Brain holds in 27/200 recent decisions citing literally "no futures wallet → can't short". The Opus call is a confirmation tax.

**Gate design rules:**

1. **Gate must be tighter than the strategy book**, not looser. Only `hold` deterministically when EVERY strategy in the registry would deny. Wrong gate = silent missed entries.
2. **Reason field is the contract.** Use a stable greppable code like `spot_long_only_in_downtrend`, not free text — downstream MEMORY.md bridge + cost telemetry both pivot on it.
3. **Log the gate fire to `cost_meter`** with `kind='gate'` and `usd=0` so daily summary shows "47 deterministic skips saved ~$0.05" — invisible savings frustrate the operator.
4. **Bypass the gate when `trigger ∈ {macro_anomaly, news_catalyst, position_exit, kill_switch}`** — urgent events always get the brain. Otherwise a black-swan news flush gets silently dismissed.
5. **Heartbeat is already disabled (v0.3.1) for the same reason.** This gate generalizes the same principle to regime+config impossibility.

**Don't gate based on:** equity floor (the brain already handles that via Kelly), spread (per-pair, brain-side decision), or news-quiet windows (brain's job to weigh).
