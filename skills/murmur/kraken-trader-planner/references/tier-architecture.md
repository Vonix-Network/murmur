# Tiered Planner Architecture

The trader's brain planner runs in three escalating tiers. Each tick the
router picks one based on cost, freshness, and trigger context.

## The three tiers

| Tier | Engine | Tools | Cost/run | Use case |
|---|---|---|---|---|
| **tier-0** | pure Python heuristic | none | $0 | routine 30-min wakes, state unchanged |
| **tier-1** | Haiku-4.5 LLM, no tools | none | ~$0.002 | trigger fired but world unchanged |
| **tier-2** | Hermes subprocess w/ full toolset | web + file + skills | ~$0.01 + research | macro_anomaly, first-run-of-day, stale cache |

Total expected cost at default cadence: **~$0.01-0.03/day** (vs ~$0.50/day
for naïve "always Opus + tools").

## Files

| File | Role |
|---|---|
| `agent/planner.py` | `run_plan()` entrypoint; calls router; dispatches tier-0/1/2; persists; rollbacks |
| `agent/planner_router.py` | `decide_tier()` returns `RouterDecision(tier, reason)`; state-delta hash; daily tier-2 gate |
| `agent/planner_tier1.py` | Haiku quick-LLM; compressed universe context; `validate_rationale()` |
| `agent/planner_tier2.py` | Spawns `hermes chat -q ... -s kraken-trader-planner -t web,file,skills` subprocess |
| `agent/research_cache.py` | TTL JSON cache for tier-2 research (default 4h, hard ceiling 6h) |

## Router decision order

1. **Force override** — `PLANNER_FORCE_TIER` env var or `payload.force_tier` (ops escape hatch)
2. **First run of UTC day** → tier-2 (research refresh)
3. **Tier-2 trigger** (`macro_anomaly`, `news_catalyst`, `boot_plan_request`) → tier-2
4. **No research cache OR cache >6h stale** → tier-2
5. **Tier-1 trigger** (`universe_entrant`, `vol_regime_change`, etc.) → tier-1
   - …UNLESS state signature unchanged AND trigger is `heartbeat`/`scheduled_wake` → tier-0
6. **Routine wake, no trigger** → tier-0

State signature is a SHA256 over: mode, hot_symbols, sensitivity, disabled_triggers,
top-10 universe symbols rounded to 2dp, open_positions_count, sorted recent_triggers.

## Persistence + fallback chain

Every tier writes through `_persist_plan()`:
1. Validate schema (mode in VALID_MODES, next_wake 5-240, etc.)
2. Atomic write to `watcher_config.json` + `next_wake.json`
3. Copy of valid config to `state/last_good_watcher_config.json`
4. On schema fail → roll back from `last_good_watcher_config.json`

Tier failures escalate DOWN:
- tier-2 raises → fall back to tier-1
- tier-1 raises → fall back to tier-0
- tier-0 (heuristic) never fails

## Hermes subprocess pattern (tier-2)

Canonical invocation:

```python
argv = [
    hermes_bin,
    "-z", prompt,            # one-shot, final-response-only to stdout
    "-s", "kraken-trader-planner",
    "-t", "web,file,skills",
    "--yolo",
    "--ignore-user-config",
]
proc = await asyncio.create_subprocess_exec(*argv, stdout=PIPE, stderr=PIPE,
                                            env={**os.environ, "HERMES_DISABLE_CRON": "1"})
stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=120)
```

NB: there is no `hermes run` subcommand. `-z` / `--oneshot` is the canonical
flag for one-shot mode. `hermes chat -q` is the longer equivalent. Both
print only the final response text (not tool previews or banners).

### Subprocess gotchas observed

- **Comma-separated `-t web,file,skills` may NOT enable `web_search`** if no
  search backend API key is configured. The toolset loads but each tool's
  `check_fn` self-disables silently. Set one of `BRAVE_SEARCH_API_KEY`,
  `TAVILY_API_KEY`, `EXA_API_KEY`, etc. in `.env` to expose them.
- The subprocess inherits the parent's env, but `HERMES_DISABLE_CRON=1`
  should be forced to prevent recursive scheduling from inside.
- `--ignore-user-config` keeps the subprocess deterministic across profile
  changes — the agent context shouldn't depend on user-level overrides.

## Operator-tunable knobs

| Env var | Effect | Default |
|---|---|---|
| `PLANNER_FORCE_TIER` | Force `tier0`/`tier1`/`tier2` regardless of router | unset |
| `PLANNER_TIER1_MODEL` | Tier-1 model name | `claude-haiku-4-5` |
| `PLANNER_TIER2_TIMEOUT_SEC` | Tier-2 subprocess timeout | 120 |
| `LLM_PRICE_IN_PER_MTOK` | Price per M input tokens | 0.30 |
| `LLM_PRICE_OUT_PER_MTOK` | Price per M output tokens | 0.30 |
| `HERMES_BIN` | Override path to hermes binary | `which hermes` |

## Cost telemetry

Every tier records to `cost_meter` with `kind="plan_tier0"`/`"plan_tier1"`/`"plan_tier2"`.
Tier-2 records `usd=0.0` placeholder because the Hermes subprocess tracks its
own cost in the Hermes ledger; if you need a unified view, query both.
