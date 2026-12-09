# Effector-wiring completeness audit — "is the core loop closed?"

The recurring high-value ask: **map the panel/SFTP/artifact effector chain and
adversarially decide what is REAL vs an HONEST STUB vs NEVER-DEPLOYED.** Tecton's
effector loop spans FOUR layers, and a feature can be "done" in three of them
and still be dead because the fourth is missing. Audit all four, in order, or you
will over-report readiness.

## The four layers (trace every effector through all of them)

1. **panel-MCP sidecar** (`panel-mcp/src/panel_mcp/`) — the actual side-effecting
   client. `HttpPanelClient` (`http_panel_client.py`) makes REAL Pterodactyl
   client-API calls: `list_servers` / `get_server_info` /
   `get_server_utilization` / `send_power_action` (POST `/power`) / `list_backups`.
   Policy core `service.py` = two tiers: READ (`panel:read`) and ACT
   (`panel:act` **AND** tenant `trust == "act"`); per-tenant rate-limit; audit on
   every ACT + every denial. Contract in `contract.py` (`_TOOL_CONTRACTS`). App
   binds **127.0.0.1:8791 ONLY** (`app.py`, `BIND_HOST`/`BIND_PORT`).
2. **Deployment / wiring of that sidecar** — is it actually RUN, and with REAL
   adapters? `__main__.py` ships a FAIL-CLOSED dev assembly: `InMemoryTokenResolver`
   + `_default_owned_server_ids` (returns empty → `_DenyAllPanelClient`) +
   `_default_credential` (raises). Production must inject a **DB-backed
   `TokenResolver`**, a real `OwnedServerIdsLookup`, and a `CredentialLookup`.
   → **CHECK: does a DB-backed resolver class even exist?** (This session: NO —
     only the `InMemoryTokenResolver` stub in `auth.py`.)
   → **CHECK: is there a systemd unit / deploy script that launches the sidecar?**
     `search_files pattern="panel-mcp|8791|tecton-panel" path=infra/systemd/`.
     (This session: NONE — only `panel-mcp/run_tests.sh`. The sidecar is never
     deployed.)
3. **Tenant Hermes runtime MCP registration** — even a deployed sidecar is
   invisible unless the tenant's Hermes config points at it. The trust-gate
   allowlist (`tenant-runtime/trust_gate_plugin.py`, `ALLOWED_TOOLS`) already lists
   `get_server_info`/`list_servers`/`list_backups`/`get_server_utilization` AND the
   `mcp__mcpanel__*`-prefixed forms — but that only permits the tools; something
   must REGISTER the server.
   → **CHECK: does `tenant-runtime/templates/config.yaml` have an `mcp:` /
     `mcp_servers:` block, and does `provision.py` write one?**
     `search_files pattern="mcp|panel|8791|PANEL" path=tenant-runtime/`.
     (This session: NEITHER. `config.yaml` has no MCP block; `provision.py` has
     zero `mcp`/`panel`/`8791` hits. The bot (`agent/bot.py`) delegates to
     `hermes -z` and brokers no panel tools itself.) This is the SINGLE missing
     link that keeps the READ loop open even though layers 1 + 3-allowlist exist.
4. **Control-plane HTTP surface** (`control-plane/src/servers/mod.rs`, `status/`,
   `ssh_targets/`, `artifacts/`) — the dashboard/API path. Power = **503
   `NotImplemented`** after REAL Admin+RBAC + RLS 404 + trust `act` gate
   (fail-honest, never fake `{ok:true}`). Console = synthetic tail. crash-diffs =
   empty list. status sampler `fetch_live` = the one stub; normalizer is real.

## The "real vs honest-stub vs never-deployed" taxonomy (report in these buckets)

- **REAL (works if reached):** `HttpPanelClient`, policy/auth/rate-limit/audit
  cores, fail-closed factory, `ssh_targets` CRUD + server-side ed25519 keygen +
  KEK envelope (AAD `tenant:ssh-target:id`) + host SSRF + Admin+ RBAC,
  `scratch_manager` (finally-cleanup/cap/disk-guard/hardlink farm), `artifacts`
  HMAC sign/verify/purge core.
- **HONEST STUB (correct posture, returns 503/empty/"pending"):** server power
  503, console synthetic, crash-diffs empty, status `fetch_live`, ssh `/test`
  ("host validated; live ssh connect pending").
- **NEVER-DEPLOYED / UNROUTED (the actual blockers):**
  1. panel-MCP sidecar has no systemd unit + no DB-backed resolver → never runs
     in prod.
  2. Tenant Hermes config has no `mcp:` block → panel tools can never appear.
  3. `artifacts` module has **no `routes()`** and is **not merged in `main.rs`**
     (grep `artifacts::` in main.rs = 0). Its docstring OVERSTATES it
     ("RLS-scoped record/list/purge") — it is a signing LIBRARY only; no
     `/artifacts/:id/download` endpoint, no `ARTIFACT_SIGNING_KEY` reader wired.
     Durable lesson: **trust the code, not the module docstring — grep `.merge(`
     in main.rs and `pub fn routes` in the module before believing a docstring's
     claimed HTTP surface.**
  4. SFTP `sftp_put/get/list` is design-only (`docs/ssh-sftp-design.md`); no tool,
     no `russh`/`ssh2` dep, no allowlist entry. `runtime_health.py` reports
     `DEVELOPER_LOCKED` for exactly these three gates
     (`scratch_manager_build_runner`, `trust_gated_sftp_effector`,
     `artifact_delivery_pipeline`).

## Fast audit method (read-only, ~8 targeted reads + 3 greps)

1. Read the sidecar chain: `service.py` → `contract.py` → `http_panel_client.py`
   → `app.py` → `__main__.py` → `auth.py`/`credentials.py`. Note which resolvers
   are stubs.
2. Grep deployment: `infra/systemd/` for a panel-mcp unit; `scripts/` for a
   launcher. No unit = layer-2 blocker.
3. Grep tenant wiring: `tenant-runtime/` for `mcp|panel|8791`. No hit in
   `config.yaml`/`provision.py` = layer-3 blocker.
4. Read `servers/mod.rs` power/console/crash-diff handlers — confirm 503/stub
   posture (search for `NotImplemented` / synthetic tail), NOT fake success.
5. Grep `main.rs` for `.merge(` and each module for `pub fn routes` — any module
   with handlers-but-no-route, or a claimed surface with no `routes()`, is
   unrouted-dead.
6. Run the suites to confirm the REAL parts are green:
   `panel-mcp/.venv/bin/python -m pytest -q` (offline; ~69 tests),
   `tenant-runtime && python3 -m pytest tests/ -q`, `control-plane && cargo test`.

## Smallest scoped wiring to close the loop (recommend this, don't over-build)

- **Server Manager READ now:** deploy panel-mcp as a loopback systemd sidecar
  with a DB-backed `TokenResolver` + real `owned_server_ids`/`credential`
  adapters, THEN add an `mcp:` block to the tenant `config.yaml` template +
  `provision.py` pointing at `127.0.0.1:8791` exposing ONLY the 4 READ tools.
  Trust-gate already allowlists them. Do NOT open terminal/fs — everything
  routes through the existing choke points (`ToolExecutor.run` → trust-gate;
  panel-MCP policy core; RLS `tenant_conn`).
- **Server Manager ACT:** flip the `servers/mod.rs` power 503 to call the sidecar
  `send_power_action`; keep the existing Admin+ RBAC + trust `act` + RLS 404
  guards in front (they are already real).
- **Developer:** add `artifacts::routes()` (record/list/`GET
  /artifacts/:id/download` verifying the existing signing core) + wire
  `ARTIFACT_SIGNING_KEY`; implement SFTP per `ssh-sftp-design.md` §3 as a SEPARATE
  higher-trust allowlist capability (`sftp_put` > `sftp_get`/`sftp_list`),
  `target_id`-only, host re-validated + host-key pinned at connect, key decrypted
  in-memory only.
