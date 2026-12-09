# Tradurai-Style Structured Rationale

The audit-grade explanation format the operator (WeedMeister) expects on every
brain cycle and every planner decision. Borrowed from tradurai's
`analysis_rationale` contract (see `/var/www/tradurai/apps/worker/tradurai_worker/agents/prompt_layout.py`).

The single rule: **silence is unacceptable**, especially on HOLD / stand-down
decisions. The operator audits these to make sure the agent wasn't asleep.

## Two-part shape

```json
{
  "rationale": {
    "thinking": "Part 1 — plain English, 1-4 sentences, cite numbers",
    "triggers": ["Part 2 — 1-5 concrete watch-conditions", "..."]
  }
}
```

### Part 1: `thinking`

1-4 sentences in plain English. Must:
- Reference **specific data points** (price, RSI, score, ATR, regime, etc.)
- State the decision (open / scale-in / hold / risk_off / etc.)
- State WHY in terms of those data points

Bad: "Nothing interesting, holding."
Bad: "No edge here, standing down."
Bad: "Waiting for setup."

Good: "BTC $64,221, RSI 47, regime chop, ADX 18. Donchian breakout failed
earlier and price now consolidating below $66.4k. No fresh catalyst on the
wire. Standing down — no edge without a reclaim."

Good: "SOL entered watchlist with score 0.31 + ATR 5.8% + vol_z 2.1. Fed
minutes Thursday could trigger broad risk-on. Bumping macro_anomaly to 1.3×
and shortening wake to 30 min to catch any pre-print positioning."

### Part 2: `triggers`

1-5 concrete conditions. Each MUST be machine-checkable in the next cycle —
no vague "if conditions improve" or "if market turns bullish." Name levels,
numbers, time windows.

Good examples:
- `"BTC clean break >$66,400 + retest"`
- `"Stablecoin mint delta_24h >$500M"`
- `"Open position drawdown >2%"`
- `"SOL ATR_pct >7% (regime change)"`
- `"Fed minutes release (Thursday 14:00 ET)"`
- `"RSI <35 + bullish divergence on 1h"`
- `"ADX >25 + EMA fast > slow + 1h close above breakout level"`

Bad examples:
- `"if market improves"` (vague)
- `"watch for opportunities"` (no condition)
- `"BTC moves"` (which direction, what magnitude?)
- `"news"` (what news? what does it have to do?)

## Where the contract is enforced

| Layer | Mechanism | Path |
|---|---|---|
| Brain tool schema | `decide()` tool has optional `rationale` object with `thinking` + `triggers` required when present | `agent/tools.py` `decide` schema |
| Brain system prompt | Tells the LLM rationale is REQUIRED on every call, especially HOLD | `SYSTEM_PROMPT.md` |
| Planner tier-1 / tier-2 | `validate_rationale()` rejects missing/short thinking, non-list triggers | `agent/planner_tier1.py` |
| Discord embed | `notify_decision()` and `notify_brain_plan()` render rationale as description + "Watching for:" bullets | `agent/notifier.py` |

## Validation rules (from `validate_rationale()`)

- `thinking` is **required**, must be a non-empty string ≥20 chars
- `triggers` is a list (can be empty, but discouraged); strings stripped and
  empty entries dropped; capped at 8
- Legacy single-string rationale auto-wraps to `{thinking: <str>, triggers: []}`
  for backward compat — new code should always emit the structured form
- Non-dict, non-string rationale is rejected (raises `ValueError`)

## Discord rendering

The `notes` / description field of the embed becomes a stack of:
1. Tier provenance: `_[tier1 · trigger=universe_entrant]_`
2. The `thinking` text (truncated at ~500-1200 chars)
3. A `**Watching for:**` header + bullet list of up to 5 triggers

Operator wants this on EVERY decision embed including HOLD — full firehose to
DM, mute when noisy.

## Pitfalls observed in production

- LLM tries to skip rationale on HOLD because "nothing happened" — the
  whole point is to confirm it deliberated. Reject `rationale=None` on HOLD.
- LLM emits triggers like "wait for better setup" — that's still vague.
  The `analysis_rationale REQUIRED SHAPE` section in tradurai's
  prompt_layout.py is the canonical inspiration; mirror its strictness.
- Triggers should be **falsifiable next tick** — if the only way to evaluate
  a trigger is "ask the LLM again," it's not a trigger, it's a vibe.
