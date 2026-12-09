---
name: kraken-trader-planner
description: Tier-2 deep-research planner for the Kraken trading bot — decide
license: MIT
author: Oro / Vonix
version: 1.0.0
category: finance
---

<!-- provenance: hermes-oro:finance/kraken-trader-planner sha256:d29548b687cb702a; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: when_to_use -->
# Kraken Trader Planner (Tier-2)

## When to Use

Use this skill only inside KrakenCLIAgent's tier-2 planner path, where the watcher/router has escalated from cheap heuristics to a research-backed plan update. It writes watcher configuration and wake timing; it does **not** make or execute trade decisions. For one concrete trading decision, use `kraken-trader-tick`; for bot architecture or operations, use `krakencliagent`.

Completion criteria: output JSON matches the parent schema, states whether fresh web research was actually available, and updates only the expected watcher plan files.

## Job

Decide the next watcher plan with general-purpose research. Outputs to
`/root/DEV/KrakenCLIAgent/state/watcher_config.json` and
`/root/DEV/KrakenCLIAgent/state/next_wake.json`, using the exact schema the
watcher daemon expects.

You are invoked by `agent/planner.py:_tier2_plan()` as a Hermes subprocess.
The parent invokes you via:

```bash
hermes chat -q "<prompt>" -t "web,file,skills" -s "kraken-trader-planner" --yolo -Q
```

Toolsets pre-locked: **web, file, skills**. No terminal, no browser, no
delegation. (NB: there is no `hermes run` subcommand — `chat -q` is the
canonical one-shot. `-Q` suppresses banners so the parent can parse JSON
cleanly from stdout.)

### Heads-up: `web` toolset can silently no-op

The `web` toolset registers `web_search` + `web_extract` but each tool has
a `check_fn` that requires one of: `BRAVE_SEARCH_API_KEY`, `TAVILY_API_KEY`,
`EXA_API_KEY`, `PARALLEL_API_KEY`, `FIRECRAWL_API_KEY`, or a working Nous
Portal Tool Gateway. If none are set, the toolset still "loads" but the
tools self-disable — you'll see `file` + `skills` tools only, no error.

If `web_search` isn't available, do NOT pretend you researched. Say so in
`rationale.thinking` ("no fresh research — web toolset unavailable, planning
from snapshot only") and set `research_summary` to an honest one-liner so
the parent knows the cache entry is snapshot-derived, not researched.

## Inputs (the parent prompt will give you)

- `request_payload.json` path — the tick request that triggered this plan
- `state_snapshot.json` path — current watcher_config, universe top, open
  positions, recent triggers, today's spend
- `research_cache.json` path — last cached research bundle (if any, may be stale)

## Steps

### 1) Read the snapshot first
```python
import json
state = json.load(open(state_path))
print("Current hot symbols:", state["current_cfg"]["hot_symbols"])
print("Top universe:", [(r["symbol"], r["score"]) for r in state["universe_top"][:5]])
print("Open positions:", state["open_positions"])
print("Recent triggers:", state["recent_triggers"])
print("Today's spend:", state["cost_today_usd"])
```

### 2) Research — only what's actually missing/stale
Check the research cache first. Only fire fresh web/news calls if cache is
stale or the trigger reason demands fresh info.

**Macro check (run unless cache fresh <4h):**
- web_search: "crypto market news today fed rate decision bitcoin"
- web_search: "stablecoin mint USDC USDT today" (only on macro_anomaly trigger)

**On-chain (run unless cache fresh <2h):**
- Skip if no macro signal. Otherwise web_search exchange flows / large transfers.

**Symbol-specific (only if a hot symbol fired a trigger):**
- web_search for the symbol + "news today"

**DO NOT** run general "is crypto going up" searches. That's noise.

### 3) Decide the plan

Choose:
- **mode**: scanning / holding / risk_off
  - holding when open_positions > 0 OR market_quiet (top score <0.30)
  - risk_off when macro adverse (sharp BTC drawdown, Fed hawkish surprise)
  - scanning otherwise
- **hot_symbols**: 3-8 Kraken websocket names (XBT/USD, ETH/USD, SOL/USD,
  ...). Always include BTC + ETH. Add majors with score >0.25 and/or fresh
  trigger relevance.
- **sensitivity**: per-trigger multiplier; 1.0 default. Bump 1.2-1.5 on
  triggers that match the macro/news context. Lower 0.7-0.9 only if a trigger
  is spamming false positives recently.
- **next_wake_minutes**: 5-240 integer.
  - 15-30 when actively hunting (scanning + multiple high-score entrants)
  - 30-60 when holding/quiet
  - 60-120 when spend high or risk_off

### 4) Write rationale — REQUIRED, two parts

This is the tradurai-style audit trail. Silence is unacceptable.

- **thinking** (1-4 sentences): plain English explaining what you see in the
  data and why this plan. Reference specific numbers. Example:
  > "BTC consolidating $63-66k, score 0.27, RSI 47. Latest macro pull shows
  > Fed minutes due Thursday, no fresh stablecoin mints in the last 4h. SOL
  > entered watchlist with score 0.31 + ATR 5.8%, worth tracking. Staying
  > scanning, bumping macro_anomaly to 1.3× ahead of Thursday."

- **triggers** (1-5 concrete conditions to re-evaluate on):
  > [
  >   "BTC clean break >$66,400 + retest",
  >   "Stablecoin mint delta_24h >$500M",
  >   "Fed minutes release (Thursday 14:00 ET)",
  >   "SOL ATR_pct >7% → escalate sensitivity"
  > ]

"Nothing interesting" is unacceptable in either part.

### 5) Emit JSON to stdout — single fenced block

```json
{
  "mode": "scanning",
  "hot_symbols": ["XBT/USD", "ETH/USD", "SOL/USD"],
  "sensitivity": {"macro_anomaly": 1.3},
  "disabled_triggers": [],
  "next_wake_minutes": 45,
  "rationale": {
    "thinking": "<your plain-English analysis>",
    "triggers": ["<condition 1>", "<condition 2>"]
  },
  "research_summary": "<2-3 sentence summary of fresh research findings — empty string if cache reused>"
}
```

The parent process parses this from your stdout and writes it to
watcher_config.json + next_wake.json. Do NOT write those files yourself —
the parent has validation/fallback logic.

### 6) Update research cache (parent will do this)

The parent process takes your `research_summary` and stores it in
research_cache.json under key `tier2_research` with 4h TTL. Tier-1 ticks
between now and 4h from now will reuse it for free.

## Pitfalls

- **Don't waste budget**: if research cache <4h old, skip web_search entirely
  and just write the plan from the snapshot. The cache exists because
  research doesn't change every 30 min.
- **Don't write files directly**: emit JSON, parent writes. Direct writes
  bypass schema validation and fallback.
- **Don't propose orders**: this is the planner, not the trader. You decide
  what to *watch*, not what to *buy*.
- **Don't use symbols Kraken doesn't list**: stick to USD pairs in current
  universe view or known majors.
- **Don't make up news**: if web_search returns nothing relevant, say so in
  rationale.thinking instead of inventing a catalyst.
- **Don't pretend you researched if `web_search` is unavailable**: the
  toolset loads silently without a backend key. If you only see
  `read_file` / `write_file` / `skill_view` etc., the web tools are gated
  off — confess this in `rationale.thinking` ("planning from snapshot,
  web toolset unavailable") and let the parent record an honest cache entry.

## Cross-profile editing note

`handle_tick.py` is mirrored to BOTH `~/.hermes/profiles/trader/skills/...`
and `~/.hermes/skills/kraken-trader-tick/scripts/...`. When the running
profile is `default` (cron context) but you need to patch the trader-profile
copy, the `patch` tool refuses by default. Pass `cross_profile=True` after
explicit operator direction. Always mirror both copies — cron loads from
`default`, the trader CLI loads from `trader`.

## Further reading (this skill's references/)

- `references/structured-rationale.md` — full tradurai-style rationale spec:
  thinking + triggers, validation rules, Discord rendering, pitfalls.
- `references/tier-architecture.md` — tier-0/1/2 router logic, persistence,
  Hermes subprocess invocation pattern, operator-tunable env vars.

## Verification

After emitting JSON, the parent will:
1. Schema-validate (mode in valid set, next_wake 5-240, etc.)
2. Write watcher_config.json + next_wake.json
3. Post a Discord embed with your rationale.thinking + triggers
4. Cache your research_summary for 4h
5. Mark "tier2 ran today" so tomorrow's first run escalates again

If your JSON fails validation, parent falls back to last known-good config and
posts an embed showing the validation error. So get the schema right.
