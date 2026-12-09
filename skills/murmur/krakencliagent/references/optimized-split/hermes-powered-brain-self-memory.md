# Hermes-powered brain — self-memory

_Source: `trading/krakencliagent/SKILL.md` split from staged optimization 20260702T230816Z._

`HERMES_PROFILE=trader` is the contract. **Persisted in `/root/DEV/KrakenCLIAgent/.env`** — without it the bridge no-ops and the subprocess brain falls back to the calling user's profile. With it set:

- `agent/hermes_memory.py::HermesMemoryBridge` resolves the profile MEMORY.md at `~/.hermes/profiles/trader/memories/MEMORY.md`.
- `handle_tick.py` calls `bridge.read_recent(n)` at prompt-assembly time and injects the entries as `_self_memory` in fresh_ctx — the brain sees what it has learned (trade wins/losses, regime flips, kill events, drawdown halts, universe shifts).
- After execution, the same bridge writes notable outcomes (kill, dd_halt, trade.win/loss ≥1.5% or stop/halt/regime/panic/kill keywords, regime.flip dramatic transitions, universe.shift ≥3 changes). Idempotent fingerprint dedupe, file-locked, budget-trimmed at 8000 chars.
