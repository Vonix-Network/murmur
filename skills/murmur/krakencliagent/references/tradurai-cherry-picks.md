# Tradurai cherry-picks

Source: `/var/www/tradurai/` (disabled 2026-06-21 per operator).

Tradurai was a multi-tenant broker-style platform with API + web + worker. KrakenCLIAgent is single-user autonomous. The cherry-pick rule: take the **execution-quality / risk-management primitives**, strip multi-tenancy + tradurai-specific imports, modernize APIs, fit KrakenCLIAgent's structure.

## What was ported (2026-06-22)

| Tradurai source | Destination in KrakenCLIAgent | Why |
|---|---|---|
| `apps/worker/tradurai_worker/risk_guard/slippage_audit.py` + `slippage_guard.py` | `agent/risk/slippage.py` | Audit fills vs expected; project pre-trade slippage; refuse if >50bps |
| `apps/worker/tradurai_worker/agents/pre_trade_gate.py` | `agent/risk/pre_trade_gate.py` | Unified pre-exec gate: kill_switch → connectivity → balance → position_limit → fee → slippage |
| `apps/worker/tradurai_worker/exchange/post_only.py` | `agent/execution/post_only.py` | Maker-rebate limit orders, BBO-shift retry when would cross spread |
| `apps/worker/tradurai_worker/exchange/linked_stop.py` | `agent/execution/linked_stop.py` | Kraken native conditional-close OR manual two-order placement with orphan handling |
| `apps/worker/tradurai_worker/exchange/state_drift.py` | `agent/execution/state_drift.py` | Detect local-vs-exchange position/balance divergence, severity tiering |
| `apps/worker/tradurai_worker/exchange/reconnect_gate.py` | `agent/execution/reconnect_gate.py` | Block new exposure for `min_open_seconds` (30s) after reconnect, verify drift clean |
| `apps/worker/tradurai_worker/exchange/fee_drift.py` | `agent/execution/fee_drift.py` | Detect Kraken volume-based fee-tier changes (5bps tolerance) |
| `apps/worker/tradurai_worker/agents/injection_guard.py` | `agent/guards/injection_guard.py` | `sanitize_for_prompt(text)` — NFKC + zero-width strip + ~17 strongest attack patterns (down from tradurai's 200+ regex blob) |
| `apps/worker/tradurai_worker/exchange/cost_basis.py` | `agent/accounting/cost_basis.py` | `CostBasisTracker(method='fifo'|'lifo'|'avg')` — add_buy/add_sell, realized + unrealized PnL, snapshot/restore via dict |
| `apps/worker/tradurai_worker/news/ingest.py` | `agent/news/ingest.py` | Async httpx fan-out, 5 default RSS + optional CryptoPanic, dedupe by sha256(url|title), 25-item cap, every item passed through injection_guard |

## What was deliberately NOT ported

- **Multi-tenant primitives** (`tenant_id`, `shard.py`, `tenant_reconcile.py`, `tenant_supervisor.py`, `deletion_sweeper.py`) — single-user, no value.
- **`agents/orchestrator.py` + `tools.py`** — KrakenCLIAgent has its own brain loop (`agent/loop.py`), don't double-brain.
- **`apps/api` + `apps/web`** — UI is Discord embeds, not React.
- **`exchange/paper_broker.py`** — KrakenCLIAgent already has paper mode via triple-gate.
- **`exchange/kraken_trader.py` + `kraken_futures.py`** — superseded by `agent/kraken_client.py` + `execution/engine.py`.
- **`telemetry/`, `multiday.py`, `pairs.py`, `awareness.py`** — operationally different concerns.

## Optimization decisions made during port

These are the deliberate divergences from tradurai source — record so future regressions can be debunked:

### Slippage threshold default 50 bps
Matches `RiskLimits.max_slippage_bps` in tradurai. Configurable via `config.risk.max_slippage_bps`.

### Fail-OPEN on missing book
Matches tradurai. The loop's separate `ws.may_trade()` stale-book gate is the actual block — slippage projection just refuses to assert "looks fine" when it can't see the book.

### Depth-exhaustion → +∞ bps → reject
Tradurai convention: treat depth exhaustion as max slippage. Don't silently accept partial fills at deep liquidity.

### Sub-check ordering (pre_trade_gate)
Cheapest/most-fatal first: `kill_switch → connectivity → balance → position_limit → fee_gate → slippage`. First failure short-circuits. Only the failing sub-check appears in `sub_results` (tested).

### Capital-protection exits bypass balance probe
Close/scale_out/flatten don't get blocked by a "low balance" sub-check — exits must always execute.

### Injection guard: 17 strongest patterns, not the full blob
Tradurai's `injection_guard.py` had a ~200-line regex blob. The port distills to ~17 patterns that catch the 95% case: "ignore previous instructions", "system prompt:", "you are now", `\uXXXX` escape-run defang, base64-blob defang >200 chars, role:user/assistant impersonation, fenced code claiming to be instructions.

API: `sanitize_for_prompt(text, *, max_len=4000, source='?') -> (sanitized_text, list_of_redactions)`. Returns sanitized — never rejects. Logs redaction count.

### Cost-basis tracker is pure in-memory
No async, no DB. Persistence layer (`agent/persistence.py`) owns the JSON column via `cost_basis_snapshot` table. The tracker is deterministic + unit-testable without spinning up SQLite.

### News ingest takes a `client` kwarg for test mocking
No monkeypatching httpx — pass in a fake `httpx.AsyncClient` and tests work.

### Linked-stop tries native conditional-close FIRST
Use Kraken's `close_order_type` + `close_price` if available; fall back to two-order placement with orphan handling. Conditional-close failures surface (don't auto-fallback) since a hard exchange reject likely repeats on manual.

### Post-only skipped in paper mode
Kraken paper CLI doesn't honor `--oflags`. Market/stop orders also skip it (those must execute).

## Wiring into the trader

These ports are LIVE in `agent/loop.py`:

- **Pre-trade gate** (loop.py L1079-1163): every BUY/SELL/CLOSE goes through `run_pre_trade_gate()` between `risk.evaluate()` approval and `execution.execute()`. On `ok=False`: log `pre_trade_gate_blocked`, fire `notifier.notify_watcher_status('gate_blocked', ...)`, abort trade.
- **Post-only + linked-stop** (loop.py L1251-1335): execution dispatch routes `limit` / `post_only_limit` entries through `place_with_linked_stop()` (if `stop_loss` set) or `place_post_only()` (otherwise). Market/stop fallbacks still go through `ExecutionEngine`.
- **ReconnectGate** (loop.py L163-173): instantiated in agent init, gates all new exposure with `if not reconnect_gate.is_open(): refuse`.
- **Execution-quality monitor** (loop.py L208-258): background task every 5min calls `check_drift()` + `check_fee_tier()`.
- **Injection guard** (planner.py L273-300; loop.py L956-979): universe view, macro envelope, news brief all pass through `sanitize_for_prompt` before LLM.
- **Cost-basis snapshot** (persistence.py): new `cost_basis_snapshot(mode, ts, snapshot_json)` table — WAL DB-native. `save_cost_basis_snapshot(dict)` / `load_cost_basis_snapshot() -> dict|None`. Mode-locked so paper/live state stays isolated. Integration with `record_fill()` is the next wiring step (clean primitive boundary kept).

## When to re-cherry-pick

If you find yourself reinventing something tradurai already had (rate limiting, audit logs, multi-source RSS aggregation, signal lifecycle hooks), check `/var/www/tradurai/apps/worker/tradurai_worker/` first. Source is intact, just disabled. The cherry-pick rule still applies: optimized, single-user, modernized — never copy verbatim.
