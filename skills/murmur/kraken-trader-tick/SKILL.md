---
name: kraken-trader-tick
description: Handle exactly one Kraken trading decision from a kraken-watcher tick-request: request/snapshot, research, Opus 4.7 once, risk gates, paper/live KrakenCLIAgent, reflection, Discord, archive. Use when processing a watcher tick-request.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: (root)
---

<!-- provenance: hermes-oro:kraken-trader-tick sha256:011fb7197dacd864; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: when_to_use -->
# kraken-trader-tick

## When to Use

Use this skill only when a pending tick-request JSON exists under `/root/DEV/KrakenCLIAgent/state/tick_requests/*.json`, or when the user is explicitly debugging that cron/tick pipeline. One invocation consumes at most one request. Do **not** use it for general Kraken strategy discussion, manual bot development, or broad trading-bot operations — load `krakencliagent`, `krakencliagent-strategy-book`, or `kraken-trader-planner` instead.

Completion criteria: either the oldest request is archived/marked bad by the helper, or the run exits cleanly with `no_pending_ticks` and no order/path side effects.

The kraken-watcher daemon (a cheap, no-LLM loop) watches markets + prescan + macro signals. When it sees something worth thinking about, it writes a tick-request JSON to `state/tick_requests/`. THIS skill is the brain. It runs once per request, makes ONE Opus call against a focused (1–3 symbol) prompt, and routes the decision through the existing KrakenCLIAgent code paths.

Tokens are precious. Do NOT load 25 symbols. Do NOT loop the brain. Do NOT call Opus unless a request is genuinely pending.

## Tick-request file schema

```json
{
  "id": "uuid",
  "ts": 1750000000,
  "trigger": "macro_anomaly | prescan_fresh_setup | position_watch | stop_proximity | scheduled | manual",
  "magnitude": "low | med | high",
  "symbols": ["BTC/USD"],
  "snapshot_path": "/root/DEV/KrakenCLIAgent/state/tick_snapshots/<uuid>.json",
  "notes": "free-text reason from watcher"
}
```

The snapshot file is the watcher's frozen view of the world for that instant — `feats_by_sym`, `positions`, `equity_usd`, `prescan_by_sym`, `reflections_by_sym`, `macro_envelope`, `freshness_map`, `news_brief`. Same shape the live loop builds in `agent/loop.py::_build_signals` / `_build_contexts`. The helper script reuses those code paths verbatim — DO NOT reimplement signal/feature math here.

## Procedure (exact steps)

1. **Pick the oldest pending request.** Glob `/root/DEV/KrakenCLIAgent/state/tick_requests/*.json` (non-recursive, exclude `processed/`). Sort by mtime. Take the oldest. If none → log `no_pending_ticks` and `exit 0`.

2. **Load request + snapshot.** Parse the request JSON. Read the file at `snapshot_path`. Validate `symbols` is 1–3 entries; if more, truncate to the top 3 by snapshot conviction.

3. **Decide whether to spawn a Hermes research subagent BEFORE the brain call:**
   - `trigger == "macro_anomaly" && magnitude == "high"` → spawn a research subagent (web + on-chain modules if available) to research the macro/on-chain context. Pass its JSON output via `--research-file <path>`.
   - `trigger == "prescan_fresh_setup"` AND the symbol does NOT appear in the last 10 decisions (`persistence.get_recent_decisions(10)`) → spawn a research subagent to do news/catalyst search for that one symbol.
   - All other triggers → skip research. The brain decides on the snapshot alone.

   The subagent is OPTIONAL; the helper script accepts `--research-file PATH` and inlines the findings into the prompt. When research is skipped, do not pass the flag.

4. **Invoke the helper:**
   ```bash
   cd /root/DEV/KrakenCLIAgent && \
     .venv/bin/python ~/.hermes/profiles/trader/skills/kraken-trader-tick/scripts/handle_tick.py \
       [--research-file /tmp/research-<id>.json]
   ```
   The helper performs steps 5–10 internally:

5. **Build the Opus prompt** (helper does this). Composes slow / medium / fresh context blocks scoped to the focused symbols using the snapshot. Adds: trigger reason, magnitude, position state, fee model, per-symbol reflections (already in snapshot), and any research findings.

6. **Single Opus call.** `OpusEngine.decide()` is invoked ONCE, with `max_tool_turns=1`. No agentic loop. The brain returns `{action, symbol, side, size_frac, order_type, limit_price, stop_loss, take_profit, reason, expected_edge_bps}` via the `decide` tool, or the call terminates (hold).

7. **Risk gates.** `agent/risk.py::evaluate(decision, risk_state, config, price, atr_pct, symbol_min_size)` — exactly the same call site as the live loop. Denials are persisted; no special-case handling here.

8. **Execute.** `ExecutionEngine.execute(sized, position=pos)` from `agent/execution.py`. Paper or live is determined by `config.mode` + `KRAKEN_LIVE`; this skill must NEVER override mode.

9. **Persist** the decision (`persistence.record_decision`) AND, when the decision was processed (approved or denied), a lightweight reflection-marker row via `persistence.record_reflection` carrying `(symbol, trigger, action, regime, outcome_so_far=None, lesson=trigger:reason)`. Outcome is filled in later when the position closes (the existing loop path already does that on close events).

10. **Notify + archive.** Discord via `agent/observability.py::hermes_notify(target, format_decision_message(...))` when `action != hold` OR `trigger == "prescan_fresh_setup"` (candidate flags must reach the operator even when the brain holds). Then move the request file to `state/tick_requests/processed/<id>.json` for audit. The snapshot file is left in place (watcher rotates those).

## Invocation (cron)

```bash
cd /root/DEV/KrakenCLIAgent && \
  HERMES_PROFILE=trader .venv/bin/python \
    ~/.hermes/profiles/trader/skills/kraken-trader-tick/scripts/handle_tick.py
```

Exit codes:
- `0` — handled (or nothing to do).
- `2` — request malformed / snapshot missing (file is moved to `processed/` with `.bad.json` suffix so cron does not retry forever).
- `1` — transient error (Anthropic 5xx, Kraken outage). Cron retries next minute; the request file is NOT moved.

## Subagent contract (when used)

When the agent (Hermes) spawns a research subagent per step 3, the subagent's job is purely **read-only research**. It must NOT call any KrakenCLIAgent code, NOT touch persistence, NOT place orders. It writes a JSON file:

```json
{
  "symbol": "BTC/USD",
  "summary": "2-3 sentence catalyst summary",
  "bullets": ["…", "…"],
  "sources": ["url1", "url2"],
  "confidence": 0.0
}
```

The helper inlines `summary + bullets` into the fresh-context block under a `_research` key. Sources/confidence are logged but NOT shown to the brain (avoid url injection surface).

## Token budget

- 1 Opus call per request, `max_tool_turns=1`, focused to 1–3 symbols.
- Snapshot is pre-computed by the watcher — no per-symbol signal rebuild.
- Reflections + macro are already cached in the snapshot.
- Expected per-tick cost: O(8–15k input tokens) with prompt caching warm, single output completion.

## Files

- This skill: `~/.hermes/profiles/trader/skills/kraken-trader-tick/SKILL.md`
- Helper: `~/.hermes/profiles/trader/skills/kraken-trader-tick/scripts/handle_tick.py`
- Persona (loaded by OpusEngine via HERMES_PROFILE): `~/.hermes/profiles/trader/skills/kraken-trader-persona/SKILL.md`
- Strategies (loaded by OpusEngine via HERMES_PROFILE): `~/.hermes/profiles/trader/skills/kraken-trading-strategies/SKILL.md`
- Reuses: `agent/opus_engine.py`, `agent/risk.py`, `agent/execution.py`, `agent/persistence.py`, `agent/observability.py`, `agent/tools.py`, `agent/config.py`.

## Two-profile mirror (cron uses `default`, not `trader`)

This skill is authored in profile `trader` BUT cron loads it from profile `default`. After ANY edit to `~/.hermes/profiles/trader/skills/kraken-trader-tick/`, mirror to the default profile:

```bash
cp /root/.hermes/profiles/trader/skills/kraken-trader-tick/scripts/handle_tick.py \
   /root/.hermes/skills/kraken-trader-tick/scripts/handle_tick.py
diff -q /root/.hermes/profiles/trader/skills/kraken-trader-tick/scripts/handle_tick.py \
        /root/.hermes/skills/kraken-trader-tick/scripts/handle_tick.py
```

If you forget, cron silently runs the stale copy and edits look ineffective. The `default`-profile SKILL.md needs the same parity. (The cross-profile soft guard fires on edits to the `trader` profile from a `default`-profile session — use `cross_profile=True` in `patch`/`write_file`, or edit the default-profile copy and mirror BACK if that's the active session's profile.)

## Pitfalls — silent `.bad.json` archive on market-wide triggers

The watcher writes tick-requests for triggers that are **market-wide** rather than per-symbol — `macro_anomaly` (stablecoin mints, ETF flows), `heartbeat`, `vol_regime_change`. These ship with `focus_symbols: []` on purpose (the signal applies to the whole market, not one ticker). The original `handle_tick.py` then rejected them at the schema gate:

```python
if not symbols or not snapshot_path:
    log.error("request_invalid", id=req_id, symbols=symbols, snapshot_path=snapshot_path)
    _archive(req_path, suffix=".bad")
    return 2
```

Real session impact (2026-06-22): out of 42 tick-requests written by the watcher, **31 were silently archived as `.bad.json`** — 28 macro_anomaly events (each one a $200M+ stablecoin mint signal) and 3 heartbeats. The brain never saw any of them. The 11 that did get through were universe_entrant + boot_plan_request events that had `focus_symbols` populated.

**Fix (now in `handle_tick.py`):** when `focus_symbols` is empty, fall back to `watcher_config.hot_symbols` (the brain's chosen list) so market-wide triggers still get processed against the active hot list:

```python
# Schema fallback: macro_anomaly / heartbeat are market-wide signals.
# Empty focus_symbols is INTENTIONAL — don't archive as bad.
if not symbols:
    try:
        _cfg_path = REPO_ROOT / "state" / "watcher_config.json"
        if _cfg_path.exists():
            _wc = json.loads(_cfg_path.read_text())
            symbols = list(_wc.get("hot_symbols") or [])[:3]
    except Exception:
        symbols = []
    if not symbols:
        symbols = ["BTC/USD", "ETH/USD", "SOL/USD"]   # universal default
    log.info("request_focus_fallback_to_hot_symbols",
             trigger=trigger, hot_symbols=symbols)
```

**Why this matters operationally:** the only `.bad.json` symptom is the file extension. There is no error embed, no Discord notification, no journalctl warning above INFO level. If you don't grep for it, you'll never know the brain is missing 75% of its triggers.

## Diagnostic recipe: "what was the watcher actually doing?"

When the operator asks "did you get those?" or "is the bot working?", run this 6-point sweep before answering. It produces evidence, not vibes:

```bash
cd /root/DEV/KrakenCLIAgent

# 1. Brain-controlled config (mode, hot symbols, sensitivity, last brain-plan time)
python3 -c "
import json, time
cfg = json.load(open('state/watcher_config.json'))
print('mode      :', cfg['mode'])
print('hot_syms  :', cfg['hot_symbols'])
print('sens      :', cfg['sensitivity'])
print('written   :', time.strftime('%H:%M:%S', time.localtime(cfg['written_at'])))
print('notes     :', cfg.get('notes',''))
"

# 2. Universe top-5 (rolling)
python3 -c "
import json
st = json.load(open('state/watcher.json'))
for s in (st.get('last_universe_top') or [])[:5]:
    print(f'  {s[\"symbol\"]:10s} score={s[\"score\"]:.3f} vol24=\${s[\"vol_24h_usd\"]/1e6:.1f}M ret24={s[\"abs_return_24h_pct\"]:+.1f}%')
"

# 3. Tick request counts — good vs bad ratio
python3 -c "
from pathlib import Path
import collections, json
processed = list(Path('state/tick_requests/processed').glob('*.json'))
good = [p for p in processed if not p.name.endswith('.bad.json')]
bad  = [p for p in processed if p.name.endswith('.bad.json')]
print(f'total={len(processed)} good={len(good)} bad={len(bad)} bad_ratio={len(bad)/max(1,len(processed)):.0%}')
trig = collections.Counter()
for p in bad:
    try: trig[json.loads(p.read_text()).get('trigger','?')] += 1
    except: pass
if bad: print('bad by trigger:', dict(trig))
"

# 4. Last 5 successful triggers
python3 -c "
from pathlib import Path
import json, time
good = sorted(p for p in Path('state/tick_requests/processed').glob('*.json') if not p.name.endswith('.bad.json'))
for p in good[-5:]:
    d = json.loads(p.read_text())
    ts = time.strftime('%H:%M:%S', time.localtime(d.get('ts',0)))
    print(f'  {ts}  {d.get(\"trigger\",\"?\"):20s} focus={(d.get(\"focus_symbols\") or d.get(\"symbols\") or [])[:3]}')
"

# 5. Live notifier code-path probe — proves prod transport hits the right sink
set -a; source /root/.hermes/.env; set +a
python3 -c "
import asyncio, os, sys
from agent.notifier import TraderNotifier
n = TraderNotifier(
    bot_token=os.environ['DISCORD_BOT_TOKEN'],
    channel_id=os.environ.get('DISCORD_HOME_CHANNEL'),
    dm_user_id=os.environ.get('DISCORD_DM_USER_ID'),
)
async def main():
    ok = await asyncio.wait_for(
        n.notify_watcher_status('ok', 'Live notifier probe — verifies prod code path.'),
        timeout=10,
    )
    print('RESULT ok=', ok, file=sys.stderr)
asyncio.run(main())
" 2>&1 | grep -vE 'Unclosed|client_session|connector' | tail -5

# 6. Watcher health
systemctl is-active kraken-watcher
journalctl -u kraken-watcher --since '5 min ago' --no-pager | grep -cE 'tick_request_written' | xargs echo 'ticks written last 5min:'
```

This sweep answers: what was watched (1, 2), what triggers fired (3, 4), did delivery work end-to-end (5), is the daemon healthy (6). Run it BEFORE claiming the bot is/isn't working — silent breakage hides behind "active" systemd state.

**`focus_symbols` empty + bad ratio > 50%?** You're hitting the market-wide-trigger archive bug. Apply the fallback patch above and mirror to both profile copies.
