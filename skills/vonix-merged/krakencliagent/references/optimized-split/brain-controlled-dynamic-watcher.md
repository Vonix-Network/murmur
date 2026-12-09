# Brain-controlled dynamic watcher

_Source: `trading/krakencliagent/SKILL.md` split from staged optimization 20260702T230816Z._

Watcher is **dumb-fast, brain is the strategist.** All market intelligence lives in the brain via `watcher_config.json`. Boot:

1. Watcher loads `state/watcher_config.json`. Missing/bootstrap → mode=`bootstrap`.
2. Bootstrap mode: only `boot_plan_request` trigger enabled; everything else dropped.
3. Watcher writes a `kind=plan, reason=boot` tick-request.
4. Cron picks it up within 1 min → `handle_tick.py` sees `kind=plan` → `planner.run_plan()`.
5. Brain surveys (LLM `claude-opus-4-7`, `thinking.type='adaptive'`), returns JSON:
   ```json
   { "mode": "scanning|holding|risk_off",
     "hot_symbols": ["XBT/USD","ETH/USD",...],
     "sensitivity": {"vol_surge": 1.5, "macro_anomaly": 0.0},
     "disabled_triggers": ["oi_divergence"],
     "next_wake_minutes": 54,
     "notes": "rationale ≤ 1 sentence" }
   ```
6. Planner writes `watcher_config.json` + `next_wake.json` atomically.
7. Watcher detects mtime change on next loop iter → hot-reloads → triggers re-enable.

**Heuristic fallback:** any LLM failure (network, parse, validation) falls through to `_heuristic_plan` — static 8-symbol list, scanning mode, 30-min wake. Never let the LLM path brick the system.

### Mode state machine

| Mode | Triggers enabled |
|---|---|
| `bootstrap` | only `boot_plan_request` |
| `scanning` | all non-disabled triggers |
| `holding` | exit-related: `position_exit`, `cvd_absorption`, `book_imbalance_flip`, `macro_anomaly`, `vol_regime_change`, `news_catalyst` |
| `risk_off` | urgent only: `macro_anomaly`, `vol_regime_change`, `news_catalyst`, `position_exit` |

### Per-trigger sensitivity

`cfg["sensitivity"]["vol_surge"] = 1.5` → 50% more sensitive. `0.0` = disabled. Clamped 0–5.

### Scheduled wake

Brain writes `next_wake.json{wake_at, requested_minutes, ...}`. `scripts/check_scheduled_wake.py` (cron step 0) fires a synthetic `kind=plan, reason=scheduled` when `wake_at ≤ now` and no plan is pending. Floor 5 min, ceiling 4 h enforced in `watcher_config.save_next_wake()`.
