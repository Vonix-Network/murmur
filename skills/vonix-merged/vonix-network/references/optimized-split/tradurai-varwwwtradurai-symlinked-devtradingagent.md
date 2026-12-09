# Tradurai (`/var/www/tradurai`, symlinked `~/DEV/TradingAgent`)

_Source: `vonix/vonix-network/SKILL.md` split from staged optimization 20260702T230816Z._

Tradurai is the **trading agent** stack — pnpm monorepo with three runtime services and a Vault dependency. Lives on the same `servercheap` host but is a fully separate codebase from VenaryService.

### Service topology

| Unit | Role | Wrapper | Depends on |
|---|---|---|---|
| `tradurai-vault.service` | Vault server (KEK backend, AppRole, transit key `tradurai`) | `/usr/bin/vault server -config=/var/www/tradurai/infra/deploy/vault/vault.hcl` | none |
| `tradurai-api.service` | FastAPI / Uvicorn | `infra/deploy/bin/tradurai-api.sh` (AppRole login → `VAULT_TOKEN` → exec uvicorn) | postgres + redis + **tradurai-vault** |
| `tradurai-worker.service` | Cycle driver + watchdog + WS ingest | `infra/deploy/bin/tradurai-worker.sh` | postgres + redis + **tradurai-vault** |
| `tradurai-web.service` | Next.js / web | (independent of vault) | postgres + redis |
| `tradurai-db-backup.timer` | scheduled `pg_dump` | static `.service`, fired by timer | postgres |
| `tradurai-db-backup-verify.timer` | scheduled restore verify | static `.service`, fired by timer | postgres |

Service envfile: `/etc/tradurai/production.env` (0640 `root:tradurai`). Vault creds at `/etc/tradurai/vault/{role-id,secret-id}`. **Treat both as secret-class** — no `cat`/`grep -A/-B/-C`.

### ⚠️ Vault-sealed-on-boot crash loop (the gotcha)

After ANY reboot or `systemctl start tradurai-vault`, **Vault comes up sealed** (Shamir 3-of-5, 0/3 progress). The api+worker wrappers do an AppRole login at start; against a sealed Vault that login returns **503**, the wrapper exits non-zero, systemd restart-loops it until the start-limit kills it (`StartLimitBurst=5` for api, `=3` for worker).

Symptom in journal: `curl: (22) The requested URL returned error: 503` followed by `Main process exited, code=exited, status=22/n/a` followed by `Scheduled restart job`.

**Correct sequence when bringing Tradurai up cold:**

```bash
# 1. Bring up vault first (already correct in Requires=, but verify)
sudo systemctl start tradurai-vault.service
curl -s http://127.0.0.1:8200/v1/sys/seal-status | python3 -c "import sys,json; d=json.load(sys.stdin); print(f'sealed={d[\"sealed\"]} progress={d[\"progress\"]}/{d[\"t\"]}')"

# 2. STOP if sealed. Operator must unseal manually — agent never touches Shamir shares.
#    They run `vault operator unseal` three times. NEVER offer to do this for them.
#    NEVER store, paste, or log shares — they must not appear in transcripts.

# 3. Once sealed=False, start api+worker
sudo systemctl start tradurai-api.service tradurai-worker.service

# 4. Verify per Service restart discipline below.
```

If api/worker have already burned through their restart budget (`active=failed`), `systemctl stop` them BEFORE unsealing so they don't immediately re-fail and re-burn budget on the next manual start. Then `systemctl reset-failed tradurai-api tradurai-worker` if needed.

### Tradurai code layout (worker)

```
/var/www/tradurai/apps/worker/tradurai_worker/
├── exchange/
│   ├── kraken.py, kraken_trader.py, kraken_futures.py, kraken_budget.py
│   ├── live_placer.py, paper_broker.py
│   ├── cost.py, cost_basis.py, fee_drift.py, asset_pairs.py
│   ├── post_only.py, linked_stop.py, fill_stop_armer
│   ├── balance_provider.py, permissions.py, reconnect_gate.py, state_drift.py
├── agents/
│   ├── orchestrator.py, tool_handlers.py, tools.py
│   ├── pre_trade_gate.py, injection_guard.py, prompt_layout.py
│   ├── news_agent.py, sub_agents.py, screener_cache.py
├── paper_mounts.py, paper_runtime.py    # ← paper↔live boundary lives here
├── cycle_driver.py                      # ← TenantSnapshot construction
├── persistence/{live_repo.py, paper_repo.py}  # ← separate ledger storage (mig 0048)
├── risk_guard/guard.py
├── tenant_reconcile.py, signals_publisher.py
├── manual_orders.py, opsctl.py, ops_diag.py
├── log_formatter.py, regime.py, track_record.py, catalysts.py
└── analytics/{db,rollup,runner}.py
```

Live operator runbooks in `/var/www/tradurai/`: `OPERATOR_LAUNCH_CHECKLIST.md`, `OperatorFinalization.md`, `LaunchChecklist.md`, `LAUNCH_SETUP.md`, `AGENT_AUDIT_2026-06-18.md` (the post-mortem doc).

### Paper↔live boundary — source-of-truth pattern (DON'T REGRESS)

The 2026-06-18 blowup ($10K → $68) was a **paper/live boundary leak**: when one of the live providers transiently failed (Kraken nonce/rate-limit blip), the old `actor.is_live` property — derived from "are all live providers wired?" — flipped `False`, causing `TenantSnapshot.dry_run` to be stamped `True` on a real-money account. The LLM was then told "PAPER MODE" and sized one trade to 100% of cash. The fix is now memorialized at **five independent points** — do not regress any of them:

1. `cycle_driver.py:107-123` — `TenantSnapshot.trading_mode: str` is the source of truth. `dry_run` is a derived property; they cannot disagree. (Hardening followup: make `trading_mode` field required — no default.)
2. `paper_runtime.py:332-348` — `actor.is_live = (mounted_mode == "live")`. Provider wiring state can no longer flip mode.
3. `paper_mounts.py:1648-1672` — live wiring failure fails **CLOSED** with `LIVE_MOUNT_REFUSED` critical alert. No silent paper-fallback.
4. `paper_mounts.py:1944-1952` — live mount refuses to mount if `fill_stop_armer` can't construct.
5. Separate `live_repo` / `paper_repo` (migration 0048) with fail-closed refusal to write live state to the paper repo.

Tests that lock this in: `tests/test_paper_mounts_mode_flip.py`, `tests/test_mount_anomaly_alert.py`, `tests/test_live_mount.py`.

When auditing for "is this safe to turn on live?", the question is whether the boundary is intact at all five points — not whether stops/risk-guard look fine in isolation. See `references/tradurai-audit-playbook.md` for the delegated-subagent audit pattern.

### Kraken fee handling — passes the bar (don't break)

| Criterion | File:line |
|---|---|
| Maker/taker tiers known | `exchange/cost.py:31-32` — 25/40 bps spot, verified vs real fill; `XSTOCKS_FEE_SCHEDULE` separate; live tier via `KrakenAdapter.get_fee_volume()` (`kraken.py:493-529`) |
| Cost basis includes fees | `exchange/cost_basis.py:80-91, 163-167` — tracks both `avg_entry_price` (Kraken-UI) and `avg_break_even_price` (fees folded) |
| Drift reconciliation | `exchange/fee_drift.py:93-182` — checks on mount + 24h, CRITICAL log on >5 bps drift |
| Pre-submit cost calc | `exchange/cost.py:167-210` — `compute_effective_cost()` returns notional/fee/slippage breakdown |
| Maker-preferred routing | `exchange/live_placer.py:343-346` post-only by default; market path gated to stop-loss fallback (`kraken.py:151`); watchdog `force_market_exit` is the only taker path |
| Agent tools expose fees | `agents/tool_handlers.py:1185-1202` (`get_account want=['fees']`), `agents/tools.py:213-217` (`get_pair_constraints`), `agents/tools.py:486-518` (`trade_card.fee_math` schema) |

**Known relaxation (intentional, documented):** `agents/pre_trade_gate.py:135-160` — fee-gate fail-OPEN on missing `fee_math`, 5 bps absolute floor (changed 2026-06-18 from `edge ≥ 2× round_trip_fee`). Defensible because RiskGuard caps + armed stops are supposed to catch what slips. Don't tighten or loosen without understanding this dependency.

### Tradurai-specific pitfalls

- **Vault sealed-on-boot blocks api+worker.** See above. Always check `seal-status` before starting api/worker.
- **Operator's lived knowledge of incidents > the post-mortem doc.** `AGENT_AUDIT_2026-06-18.md` § 1.1 attributes the blowup to unwired `fill_stop_armer`. WeedMeister corrected this: the actual root cause was the paper/live boundary leak (now fixed). The unstop'd-buy class is real but wasn't the trigger. When auditing, ask the operator what they think caused it before treating the audit doc as canonical.
- **Three "audit" docs exist in the repo root**: `AGENT_AUDIT_2026-06-18.md`, `FinalReview.md`, `AgentThinking.md`. Read all three when forming a verdict — they're not always consistent.
- **`apps/worker/tradurai_worker/exchange/` has 28 files**. The big ones are `kraken.py` (945 lines), `live_placer.py` (382), `cost_basis.py` (232), `fee_drift.py` (189) — start there.
- **Fee gate is BUY-only** (`pre_trade_gate.py:99-100`). SELL exits are never edge-checked. Defensible (exits reduce capital) but worth knowing.
