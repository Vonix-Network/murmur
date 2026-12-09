# Dynamic brain-controlled watcher — design reference

How the brain↔watcher control plane works in KrakenCLIAgent. Reusable pattern for any event-driven daemon + LLM-decisioner system.

## Problem this solves

A naive trading-bot design has the LLM in the hot loop — wakes every minute, evaluates everything, decides. Token cost: ~$50–500/day depending on model. Most wakes are wasted (no signal, just noise).

The split: cheap **watcher** (Python, no LLM) computes features and fires only on meaningful events. Brain wakes on those events. But that leaves a critical question: who decides what counts as meaningful?

**Answer: the brain decides, by writing config that the watcher reads.** Brain controls hot symbols, per-trigger sensitivity, mode (scanning/holding/risk_off), and its own next-wake cadence — all without touching the watcher's hot loop.

## Two control-plane files

Both under `/root/DEV/KrakenCLIAgent/state/`, atomically written, hot-reloaded by watcher.

### watcher_config.json

```json
{
  "version": 1,
  "mode": "scanning",
  "hot_symbols": ["XBT/USD", "ETH/USD", "SOL/USD"],
  "sensitivity": {
    "vol_surge": 1.5,
    "macro_anomaly": 0.0,
    "oi_divergence": 1.2
  },
  "disabled_triggers": ["news_catalyst"],
  "notes": "Trending market; suppress news (too noisy this week)",
  "written_at": 1782163404
}
```

- `version` — auto-incremented by `save_config()` from on-disk value. Watcher logs it on load/reload so you can correlate with brain wakes.
- `mode` — one of `bootstrap | scanning | holding | risk_off`. Gates which triggers can fire at all (see state machine below).
- `hot_symbols` — which symbols get full feature compute and trigger evaluation. Brain picks ≤8 typically.
- `sensitivity` — per-trigger float multiplier. `1.0` = default threshold. `1.5` = 50% more sensitive. `0.0` = disabled. Clamped 0–5.
- `disabled_triggers` — explicit kill list (separate from sensitivity 0.0 mechanism).
- `notes` — brain's rationale, embedded in the `notify_brain_plan` embed.

### next_wake.json

```json
{
  "wake_at": 1782165204.4762537,
  "requested_minutes": 30,
  "actual_seconds": 1800,
  "reason": "brain_plan_v1",
  "written_at": 1782163404.4762537
}
```

- `wake_at` — unix epoch when brain wants to be re-woken (independent of triggers).
- `actual_seconds` — what brain got after `MIN_WAKE_SEC` floor (5 min) / `MAX_WAKE_SEC` ceiling (4 h) clamp.
- `reason` — free-form. `"brain_plan_v1"`, `"auto-planner default"`, `"reset-pending"` are observed values.

## Mode state machine

| Mode | Purpose | Triggers enabled |
|---|---|---|
| `bootstrap` | Fresh start, no brain plan yet | only `boot_plan_request` |
| `scanning` | Normal operation | all non-disabled triggers |
| `holding` | Open positions; defensive | `position_exit`, `cvd_absorption`, `book_imbalance_flip`, `macro_anomaly`, `vol_regime_change`, `news_catalyst`, `boot_plan_request` |
| `risk_off` | Emergency / extreme vol | `macro_anomaly`, `vol_regime_change`, `news_catalyst`, `position_exit`, `boot_plan_request` |

Implementation: `watcher_config.is_trigger_enabled(cfg, trigger_name)` does the gating. Combines mode-set, disabled_triggers list, and sensitivity > 0 check.

Why this matters: in `holding` mode the brain doesn't waste tokens on `vol_surge` wakes — it only fires on signals relevant to *exiting* what's open.

## Hot-reload mechanics

Watcher does NOT use inotify. It polls `watcher_config.config_mtime()` once per main-loop iteration (which runs every 10 s):

```python
cur_mtime = wcfg.config_mtime()
if cur_mtime and cur_mtime != self._wcfg_mtime:
    self._wcfg = wcfg.load_config()
    self._wcfg_mtime = cur_mtime
    self.logger.info("watcher_config_hot_reload", ...)
```

Trade-off: up to 10 s lag from brain write → watcher pickup. Acceptable for cadence-of-minutes brain decisions. Don't try to optimize this to inotify until you see actual latency complaints.

## Boot sequence (the bootstrap dance)

```
T+0   watcher starts → load_config() returns BOOTSTRAP_CONFIG (mode=bootstrap)
T+3   watcher writes state/tick_requests/<ts>.json with kind=plan, reason=boot
T+3   watcher emits "🚨 Agent Triggered (boot_plan_request)" embed
T+60  cron fires → check_scheduled_wake.py says NOT_DUE → handle_tick.py reads the .json
T+60  handle_tick sees kind=plan → calls agent.planner.run_plan()
T+60  planner.run_plan tries _llm_plan(); on success writes new config + next_wake
T+60  emits "🧠 Brain Plan" embed
T+70  watcher's next loop iter detects config mtime change → hot-reload
T+70  triggers re-enable per new mode
```

If LLM is unavailable, `_llm_plan` raises → `_heuristic_plan` runs → still writes a valid config (static 8-symbol scanning, 30-min wake). System never gets stuck in bootstrap.

## Scheduled wake (the self-timer path)

Brain doesn't only wake on triggers — it can wake itself on a timer. `next_wake.json` is brain's request: "wake me again at X."

Cron has TWO check paths per minute:

```
Step 0 (check_scheduled_wake.py):
  if is_wake_due():
    if no pending plan tick-request exists:
      write kind=plan, reason=scheduled tick-request
    reset next_wake_at to +4h so we don't refire next minute

Step 1+ (existing):
  process oldest tick_requests/*.json via handle_tick.py
```

Why the +4h reset on fire: prevents thrashing when a plan tick is already pending but cron fires multiple minutes before handle_tick runs. Brain's next planner call will overwrite next_wake with whatever value it picks fresh.

Floor enforcement: `MIN_WAKE_SEC=300` (5 min), `MAX_WAKE_SEC=14400` (4 h). Brain asking for 1 min silently gets 5; asking for 999 min silently gets 240. No errors, just clamps.

## Planner prompt design (LLM path)

System prompt establishes role: "set watcher attention + next wake." User prompt contains:

1. **plan reason** — `"boot"`, `"scheduled"`, `"manual"`
2. **current watcher_config** — mode, hot_symbols, sensitivity, disabled, version
3. **cost_meter.summary()** — today's spend, projected daily, current floor
4. **trimmed universe view** — top 25 from state/watcher_view.json (8 KB cap)
5. **macro envelope** — if present (4 KB cap)

Brain returns a single ```json``` block with the new config shape. Parser prefers fenced block, falls back to first `{...}` substring. Validates:
- `mode ∈ VALID_MODES`
- `hot_symbols` is list of ≤8 strings
- `sensitivity` is dict of floats
- `disabled_triggers` is list of strings
- `5 ≤ next_wake_minutes ≤ 240`

Any validation failure → fallback to heuristic.

Model: `claude-opus-4-7`, `max_tokens=1500`, `thinking.type='adaptive'` (g0i.ai requirement; the standard `'enabled'` doesn't work on the custom endpoint).

Cost per plan tick (observed): ~$0.024 for 754 in / 164 out tokens.

## Anti-thrash considerations (deferred but worth knowing)

The current design lets the brain rotate `hot_symbols` arbitrarily on each plan tick. In theory this could oscillate — symbol pops in based on momentum, pops out next plan because momentum cooled, but the WS subscribes flap.

Mitigations not yet implemented (priority queue when we see thrashing in practice):
- 30-min cooldown on re-adding a rotated-out symbol
- Two-tier symbol pool: hot (brain-picked, full feature compute) + cold (top-50 by volume, lightweight scan every 60s). Cold tier means a rotated-out symbol stays observable cheaply.

Reason these are deferred: brain is currently called every 30 min by default; oscillation requires faster rotation than that. Revisit when brain starts asking for `<10 min` cadences regularly.

## Persistent state — what survives a watcher restart

Persisted in `state/watcher.json`:
- `last_tick_ts` — last main-loop iteration timestamp
- `seen_setups` — prescan signal dedupe
- `last_universe_top` — for warm-start universe context
- `position_reference_prices` — entry prices for open paper/live positions
- `last_view` — last full equity+positions snapshot
- `seen_triggers` — **trigger suppression state** (added 2026-06-22). Without this, sticky conditions like macro_anomaly stablecoin Δ re-fire on every restart.

Pruning: `seen_triggers` entries older than 6h drop on each `save_state()` call so the file doesn't grow unbounded.

## Cost-meter integration

Each plan tick records to `state/cost_log.jsonl`:

```jsonl
{"ts": 1782163404, "usd": 0.02361, "tokens_in": 754, "tokens_out": 164, "kind": "plan", "model": "claude-opus-4-7"}
```

`cost_meter.recommended_min_wake_minutes(budget=2.0)` returns:
- 5 min (base floor) if projected_daily < budget
- 10 min if 2× over
- 20 min if 4× over (doubling)
- Cap 120 min

This is *advisory* — planner doesn't enforce it on the brain's choice. Future tightening: planner could compare brain's `next_wake_minutes` against the recommended floor and override if too aggressive. For now, soft signal in the brain's context (today's spend included in user prompt).

## Reusable pattern (when to apply this to other systems)

This brain↔watcher split works for any "dumb-fast feature daemon + smart-slow decisioner" pair:
- Always-on monitoring with occasional intelligent intervention
- Per-event significance varies (most events are noise)
- Decisioner cost is non-trivial (LLM tokens, expensive API calls, human-in-loop)
- Decisioner needs to influence WHAT the daemon watches (not just react to what it sees)

The control-plane file approach (vs RPC, vs message queue) wins for:
- Atomic config swap (write-tmp-rename)
- Crash-survival for free (state is on disk)
- Inspectable by humans + ops tools (`cat` the config to see what's live)
- No daemon-restart needed to change behavior

The downsides (poll latency, no streaming) don't matter at minute-scale cadence.
