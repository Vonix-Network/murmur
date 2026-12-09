# Triggers (watcher-side, NO LLM)

_Source: `trading/krakencliagent/SKILL.md` split from staged optimization 20260702T230816Z._

`watcher/triggers.py`. ~12 active: `universe_entrant`, `macro_anomaly`, `volume_surge`, `book_imbalance_flip`, `funding_flip`, `oi_divergence`, `cvd_absorption`, `mtf_alignment`, `vol_regime_change`, `vwap_reclaim`, `spread_compression`, `news_catalyst`, `heartbeat` (15-min liveness), `position_exit` (deterministic), `boot_plan_request` (system).

### Suppression windows

`SUPPRESS_WINDOWS` in `watcher/main.py`. Sticky conditions need LONG windows:

| Trigger | Window | Why |
|---|---|---|
| `macro_anomaly` | 4h | stablecoin Δ24h can sit above threshold all day |
| `universe_entrant` | 30 min | rescans this often anyway |
| `heartbeat` | 15 min | natural cadence |
| `prescan_fresh_setup` | 30 min | same setup repeating isn't news |
| `kill_switch`, `position_exit` | 0 | NEVER suppress |

### Persistent suppression across restarts (CRITICAL)

In-memory `_trigger_suppress_state` resets on systemd restart → sticky triggers re-fire. Fix is already in place: persist `seen_triggers` to `state/watcher.json`, rehydrate on boot, prune entries older than 6h after each save. Verify: `python3 -c "import json; print(json.load(open('/root/DEV/KrakenCLIAgent/state/watcher.json')).get('seen_triggers'))"`.
