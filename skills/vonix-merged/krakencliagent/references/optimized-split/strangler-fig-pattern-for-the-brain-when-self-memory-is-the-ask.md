# Strangler-fig pattern for the brain — when self-memory IS the ask

_Source: `trading/krakencliagent/SKILL.md` split from staged optimization 20260702T230816Z._

When the operator's ask is **literally just self-memory** ("brain should see what it learned", "remember big wins/losses across ticks"), and they have NOT asked for full Hermes-agent shape, the host-side bridge pattern is the right call:

1. **Keep `OpusEngine.decide()` as the LLM call** (one SDK call per tick, max_tool_turns=4, focused payload).
2. **Inject self-memory into the prompt** by reading recent MEMORY.md entries via `agent.hermes_memory.HermesMemoryBridge.read_recent()` and adding them to `fresh_payload._self_memory` BEFORE `json.dumps(fresh_payload)`. Budget tight (8 entries × 1800 chars) so it can't dominate the fresh_ctx leg.
3. **Write notable outcomes back** via `bridge.write_decision(...)` after `_archive(req_path)`. Gate to trades / risk-blocks / exec-failures only — plain holds would flood MEMORY.md.
4. **`HERMES_PROFILE=trader` is the contract.** `run_tick.sh` sets it; `.env` persists it; the bridge resolves the profile path automatically. Best-effort everywhere — wrap memory ops in try/except + `log.debug` so memory bookkeeping never fails a tick.

This pattern shipped in v0.1.0 (619/619 tests green). It now lives **alongside** the full Hermes-subprocess brain — bridge writes are the STRUCTURED BACKSTOP, brain's native `memory` tool writes are PRIMARY. See `agent/hermes_memory.py` for the bridge and the `_self_memory` injection block in `handle_tick.py`.
