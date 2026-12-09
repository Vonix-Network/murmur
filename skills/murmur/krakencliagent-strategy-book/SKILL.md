---
name: krakencliagent-strategy-book
description: Inventory and edit the KrakenCLIAgent strategy book — the 12 self-aware strategies the Opus brain picks from each tick. Load when WeedMeister asks "what strategies does the bot have", wants to add/remove/tune one, or is auditing whether the brain has enough edge to actually trade.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: trading
---

<!-- provenance: hermes-oro:trading/krakencliagent-strategy-book sha256:7ceb765077d49c8b; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: when_to_use -->
# KrakenCLIAgent Strategy Book

Repo: `/root/DEV/KrakenCLIAgent`. The agent is **self-aware about its strategies** — the book is embedded in the system prompt so the Opus brain knows exactly which algorithms it owns and picks per regime.

## The three sources of truth (keep them in lockstep)

| Layer | File | Role |
|---|---|---|
| Narrative book | `STRATEGIES.md` (418 lines) | Human + LLM-readable book: thesis, activation, sizing, entry, stop, target, invalidate per strategy. Embedded in system prompt. |
| Code registry | `agent/strategies.py` (859 lines) | One pure function per strategy returning `Optional[StrategySignal]`. Registered in the `STRATEGIES` dict (bottom of file). `prescan(features)` runs all of them, conviction-sorts, returns the list. |
| Brain prompt | `SYSTEM_PROMPT.md` | Pulls in `STRATEGIES.md` so the brain "knows them cold". |

If you edit one, edit all three. A strategy that exists in code but not in `STRATEGIES.md` is invisible to the brain — it'll never be picked deliberately. A strategy in the book with no code function is a phantom — prescan can't surface it.

## Current inventory (12 strategies + 5 regimes)

**Regimes** (computed in `agent/regime_detector_v2.py`, narrated in `STRATEGIES.md`):
`trend_up`, `trend_down`, `chop`, `panic`, `euphoria`.

**Strategies** (canonical order, matches `STRATEGIES` dict in `agent/strategies.py`):

1. `ema_trend_pullback` — trend regime, fade to fast EMA
2. `donchian_breakout` — 20-bar break in trend (chop = trap)
3. `mean_revert_chop` — BB extremes + RSI in chop
4. `vol_compression_breakout` — BB squeeze release
5. `news_catalyst_momentum` — headline cluster + price confirm
6. `options_skew_reversal` — 25d RR extreme + spot capitulation
7. `gex_pin_fade` — fade into GEX pin, exit through it
8. `funding_basis_carry` — perp funding / spot-basis carry
9. `panic_exit` — universal flatten in panic regime
10. `euphoria_trim` — partial trim in euphoria
11. `momentum_breakout_retest` — break, retest, continue
12. `range_fade_with_book` — range edge + book imbalance confirm

Plus stacking rules, universal exits, and cost discipline sections — also in `STRATEGIES.md`.

## How prescan ties it together

`agent/strategies.py::prescan(features)`:
- Iterates the `STRATEGIES` dict.
- Each function returns `None` or a `StrategySignal(name, side, conviction, reason, suggested_stop, suggested_target)`.
- Exceptions are swallowed and logged (one bad strategy can't kill the tick).
- Returns the list sorted by conviction descending.
- Brain receives this list in the tick payload and makes the final call.

## Quick inventory commands

```bash
# All registered strategies (code truth)
grep -oP '"\w+":' /root/DEV/KrakenCLIAgent/agent/strategies.py | grep -v "STRATEGIES" | sort -u

# Sections in the book (narrative truth)
grep -E "^## " /root/DEV/KrakenCLIAgent/STRATEGIES.md

# Drift check — strategies in code but not in book (should be empty)
comm -23 \
  <(grep -oP '"\K\w+(?=":\s*\w+_)' /root/DEV/KrakenCLIAgent/agent/strategies.py | sort -u) \
  <(grep -oP '^## \d+\. \K\S+' /root/DEV/KrakenCLIAgent/STRATEGIES.md | tr '[:upper:]-' '[:lower:]_' | sort -u)
```

## Adding a new strategy (full checklist)

1. **Design first** — what regime(s) does it activate in, what's the thesis edge, what's the stop structure, what invalidates? Write this as prose before code (matches WeedMeister's design-first standing rule).
2. **Code** — add `def <name>(f: dict) -> Optional[StrategySignal]:` in `agent/strategies.py`. Use `_f()` for nested-dict access, `_clip01()` for conviction. Set `regime_fit` via `_regime_fit(name, regime, default=…)` so off-regime activations are penalized, not banned.
3. **Register** — add to the `STRATEGIES` dict at the bottom of `agent/strategies.py`.
4. **Document** — add a `## N. Strategy-Name` section to `STRATEGIES.md` matching the template the others use (Thesis / Activate when / Side & sizing / Entry / Stop / Target / Invalidate).
5. **Tests** — add to `tests/test_strategies.py` (golden features dict → expected signal/None). Existing tests are the template.
6. **Bump** — CHANGELOG.md + VERSION (SemVer minor for new strategy, patch for tuning, major if you break the StrategySignal contract). Tag `vX.Y.Z`.

## Removing or renaming

Strategy names appear in: `STRATEGIES` dict key, function name, `StrategySignal.name`, `STRATEGIES.md` heading, `agent/strategies.py` docstring header list, and historical trade journal rows. Renaming breaks reflection-RAG lookups against past trades. **Prefer deprecation** (keep the function, set `conviction = 0`, mark deprecated in book) over hard rename.

## The honest meta-question

WeedMeister's KPI is "is it trading and making money", not "how many strategies are listed". A book of 12 is plenty — the failure modes that actually matter are:

- **Prescan returns empty every tick** → check `features` dict shape vs. `_f()` paths; one missing key cascades.
- **Conviction never crosses brain's act threshold** → tune `base_conv` per strategy or loosen activation gates.
- **Regime classifier stuck on `chop`** → only 3 of 12 strategies fire in chop; bot will look "asleep".
- **Brain is told the book but ignores it** → check the brain's tick decisions in `agent/trade_journal.py` / `state/*.db`; if it's freelancing instead of citing strategy names in `reason`, the cache breakpoints or system-prompt order is off.

If WeedMeister is asking because the bot isn't trading, the answer is rarely "add more strategies" — it's "audit why prescan/conviction/regime isn't surfacing the ones we have". See the `krakencliagent` skill for the IS-IT-TRADING audit ladder.

## Known broken state — verify before debugging downstream symptoms

Two real bugs in the close-trade attribution pipeline as of 2026-06-26. **Check these first** if the daily summary or any P&L-attribution screen looks wrong, because they cascade into everything downstream:

### Bug 1: `reflections.strategy` holds wake-triggers, not strategies

Live DB (`state/agent.live.db`, `reflections` table) currently contains:

```
strategy        count
heartbeat       143
universe_entrant 125
macro_anomaly    18
```

**Those are NOT strategy names** — they are watcher wake-trigger names from `watcher/triggers.py` (`priority='review' | 'normal'`). The brain's actual strategy pick (one of the 12 real strategies in the registry) is being **overwritten or never written** somewhere in the close-trade path:

```
agent/loop.py → agent/trade_journal.py::record_closed_trade → persistence.reflections
```

If a future session is asked to "show strategy P&L" or "which strategies are profitable", it will pull from `reflections.strategy` and get this lie. **Always cross-check against `agent/strategies.py::STRATEGIES.keys()`** — anything in the journal that isn't in that dict is the wake-trigger bug, not a real strategy.

Quick probe:
```python
import sqlite3
c = sqlite3.connect('/root/DEV/KrakenCLIAgent/state/agent.live.db')
journal = {r[0] for r in c.execute("SELECT DISTINCT strategy FROM reflections WHERE mode='live'")}
# Then compare to STRATEGIES dict keys — overlap should be ~12; in reality it's 0.
```

### Bug 2: `reflections.pnl_usd = NULL` on every closed row

All 286 live `reflections` rows have `pnl_usd = NULL`. The `pnl_dashboard.py::snapshot` silently sums them to `0.0` (the `_pnl()` helper coerces None). So:

- `total_trades` looks real (286)
- `today_pnl_usd`, `cumulative_pnl_usd`, every `by_strategy.pnl` → all 0.0
- `win_rate` is computed against pnl > 0 → defaults to 0%

The bot looks like it has traded a lot and made nothing. The truth is closer to: it traded, exited, and the close-trade write path forgot to populate the realized P&L column. Audit `record_closed_trade` callers in `agent/loop.py` (search for `pnl_usd=`).

### Daily-summary cron has a labeling fix in place

`scripts/daily_summary_cron_prompt.md` was patched 2026-06-26 to:
- Suffix strategy keys with `(N trades)` so the count is visible even when P&L is zero
- Coerce `None` → `0.0` defensively
- Auto-post a follow-up `notify_watcher_status("daily_summary_caveat", ...)` embed whenever `by_strategy` has data, explaining it's wake-reasons not strategies

**Do not delete that caveat embed until both bugs above are fixed.** It is the only honest signal in the daily until then.

## CRITICAL pitfall — "the daily only shows 3 strategies"

**Symptom that lured the question:** Daily PnL embed lists `heartbeat`, `universe_entrant`, `macro_anomaly` — three "strategies", every `pnl_usd = NULL`, hundreds of "trades". This looks like a thin strategy book. It is not.

**Root cause:** Those three names are **watcher trigger names** from `watcher/triggers.py` (`heartbeat`/`macro_anomaly`/`universe_entrant`/`atr_move`/`prescan_fresh_setup`/`kill_switch`/`sl_approach`), NOT entries from `agent/strategies.py::STRATEGIES`. Something in the close-trade pipeline is writing the **wake trigger** into `reflections.strategy` instead of the strategy the brain actually picked. `pnl_usd = NULL` on every row confirms these are not closed trades — they are wake events being mis-recorded as trades.

**The wrong reaction:** "Add more strategies." There are already 12. The bot is being woken hundreds of times and recording none of its actual strategy decisions.

**The right diagnosis ladder** (do this BEFORE any strategy tuning):

1. **Confirm the contamination.** From `/root/DEV/KrakenCLIAgent`:
   ```bash
   python3 scripts/audit_reflections_strategy.py   # see references below
   ```
   If any `reflections.strategy` value matches a name in `watcher/triggers.py` rather than `agent/strategies.py::STRATEGIES`, the journal-write path is broken.

2. **Find the bad writer.** Trace callers of `TradeJournal.record_closed_trade` / `Persistence` reflection inserts (`agent/trade_journal.py` lines ~125, ~604). Look for any call site passing `strategy=trigger`, `strategy=wake_reason`, or `strategy=tick_request["trigger"]`. The brain's decided strategy lives on the `StrategySignal.name` or the brain's `decision.strategy` field — that's what should be written.

3. **Backfill or quarantine.** Rows with `pnl_usd IS NULL` and a strategy that's actually a trigger name are not real trades — they should not appear in the daily. Either delete them or filter the daily snapshot to `WHERE pnl_usd IS NOT NULL AND strategy IN (<STRATEGIES keys>)` until the writer is fixed.

4. **Re-run the daily.** `cronjob action='run' job_id=<kraken-trader-daily-summary id>` and confirm the by_strategy block now shows real entries (or honestly empty if no real trades closed).

## Daily-summary delivery routing (Discord)

`agent/notifier.py` routing precedence:

| `DISCORD_WEBHOOK_URL` | `DISCORD_BOT_TOKEN` | `DISCORD_DM_USER_ID` | `DISCORD_CHANNEL_ID` | Where it goes |
|---|---|---|---|---|
| set | — | — | — | webhook URL (firehose channel) |
| — | set | set | — | DM to user (lazily opens DM channel) |
| — | set | set | set | DM only (channel is NOT a fallback by default) |
| — | set | set + `DISCORD_DM_FALLBACK_TO_CHANNEL=1` | set | DM, falls back to channel if DM open fails |
| — | — | set | set | **channel** (no bot token → can't open DM → silently falls through) |
| — | — | — | set | channel |
| — | — | — | — | nothing (or webhook log only) |

**The "why is my daily in the wrong place" gotcha:** `DISCORD_DM_USER_ID` alone is not enough. The notifier needs `DISCORD_BOT_TOKEN` to call `POST /users/@me/channels` and resolve the DM channel. Without the bot token, the DM path is dead and routing falls through to `DISCORD_CHANNEL_ID`. Set both, or use `DISCORD_WEBHOOK_URL` if you want a fixed-channel firehose.

After editing `/root/DEV/KrakenCLIAgent/.env`, the daily-summary cron picks up new env on its next tick (it spawns a fresh process). The watcher itself needs `systemctl restart kraken-watcher` to see new env.

## Reusable scripts

- `scripts/audit_reflections_strategy.py` — dumps `by_strategy` from each `state/agent*.db` and flags any value that's actually a watcher trigger name rather than a real strategy. Run this whenever the daily looks wrong.

## Related: notifier / DM streaming

If the user asks why the daily summary, decisions, or signal stream is
going to a channel instead of their DMs — or why "only N strategies" show
up in the daily — see `references/notifier-dm-streaming.md`. It covers
the full Tradurai-parity notify_* surface, env-key recipe, trust-gate-
safe `.env` edit pattern, the 3-surface smoke test (status + decision +
signal), and the daily-summary wake-reason-vs-strategy labeling fix.

## Pitfalls

- **"My daily summary only shows 3 strategies, not 12" is a labeling bug, not a strategy-coverage gap.** The `by_strategy` field in `agent/pnl_dashboard.py` reads `reflections.strategy`, which is currently populated with watcher *wake-reason* names (`heartbeat`, `universe_entrant`, `macro_anomaly`) instead of the brain's selected strategy. The 12 strategies in `agent/strategies.py` may never appear in the daily even if the brain is picking them. Symptom check: if operator says "I see N strategies in the daily and there should be 12", check `state/agent.live.db reflections.strategy` for distinct values — if they're trigger names (heartbeat/universe_entrant/macro_anomaly), confirm the labeling bug and fix at the close-trade write path, not by adding strategies. See the parent `krakencliagent` skill's pitfall on this.
- Editing `STRATEGIES.md` without bumping the cache-breakpoint message in `agent/opus_engine.py` is fine (it's in the slow-cache block), but you'll pay one fresh-prompt tick while the cache refills. Expected.
- `prescan` swallows exceptions per-strategy — silent failures show up only in logs (`log.exception("strategy %s raised; skipping", name)`). After tuning, grep logs for that line.
- The brain treats the book as **memorized**; it won't be re-fetched at runtime. Drift between `STRATEGIES.md` and `agent/strategies.py` is invisible to the brain until the next restart.
- Don't confuse `watcher/triggers.py` (event-driven tick triggers — kill_switch, sl_approach, atr_move, prescan_fresh_setup) with `agent/strategies.py` (signal-generation strategies). Triggers decide *when* to wake the brain; strategies decide *what* to trade.
