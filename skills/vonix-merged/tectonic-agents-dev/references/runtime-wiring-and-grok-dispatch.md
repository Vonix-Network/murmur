# Tecton runtime wiring + Grok dispatch pattern

## Chat RPC — already wired (do not re-wire)

`control-plane/src/runtime/hermes_rpc.rs` — JSON-RPC 2.0 client over Unix
socket at `/run/tecton/tenants/{tenant_id}/hermes.sock`.

`control-plane/src/chat/mod.rs` — `POST /chat` handler fully wired to
`HermesClient::send_message()`. Returns 503 only when the tenant systemd
unit is not `Active`. **Do not touch this file.**

The tenant unit `infra/systemd/tecton-tenant@.service` runs:
`ExecStart=/usr/local/bin/hermes gateway run`

**`hermes gateway run` IS the Unix socket server** — it listens on the socket
path configured by `HERMES_HOME`. `HermesClient` connects to it directly.
Chat is fully wired; it just needs a live provisioned tenant with
`TECTON_AGENT_TOKEN` and `TENANT_DISCORD_TOKEN` in its `.env`.

## Discord bot — separate from the socket server

`tenant-runtime/agent/bot.py` — `!ask` Discord command → `_real_agent_turn`
→ `_run_hermes_oneshot` (runs `hermes` CLI one-shot mode).

The bot is **NOT started by the Hermes gateway unit** — it needs its own
systemd unit `tecton-discord-bot@.service` (instance unit, `%i` = slug):

```ini
[Unit]
Description=Tecton per-tenant Discord bot (tenant=%i)
After=tecton-tenant@%i.service network-online.target
Requires=tecton-tenant@%i.service

[Service]
Type=simple
User=tecton-runtime
Group=tecton-runtime
Environment=HERMES_HOME=/opt/tecton/tenants/%i
EnvironmentFile=/opt/tecton/tenants/%i/secrets/tenant.env
WorkingDirectory=/opt/tecton/tenants/%i
ExecStart=/usr/bin/python3 /opt/tecton/tenant-runtime/agent/bot.py
Restart=on-failure
RestartSec=10
```

Bot env vars: `TENANT_DISCORD_TOKEN`, `TECTON_AGENT_TOKEN`, `HERMES_HOME`
from `/opt/tecton/tenants/%i/secrets/tenant.env`.

Enable bot unit in `provision.py` only when `TENANT_DISCORD_TOKEN` is
present in the tenant env; dry-run prints commands, `--apply` enables it.

## Panel-MCP effectors — not yet wired (as of July 2026)

`control-plane/src/servers/mod.rs`:
- `power_server_handler` — honest-503 stub; needs `panel_bridge.rs` PanelClient
- `server_console_handler` — stub; needs panel-mcp `get_console_lines` call

`control-plane/src/panel_bridge.rs` — bridge that calls panel-mcp; PanelClient
pattern already established; wire both handlers through it.

Trust gate `trust_permits_power()` is non-negotiable; keep it in place.
`confirm_server_owned` check must run before any panel call.
Console is read-only (observe+ may read); power requires act trust level.

## Custom provider live probe — not yet wired (as of July 2026)

`control-plane/src/custom_providers/mod.rs` — `probe_custom_provider` returns
`{ok:true, detail:"endpoint validated; live probe pending"}` stub.

Fix: pass provider URL through `urlguard::validate()` → real HTTP GET/HEAD
with 5s timeout via `reqwest` → 2xx/4xx = valid, timeout/error = invalid.
4xx counts as "server is up" — endpoint exists, auth is separate from
reachability. Never log URL params (may contain API key fragments).

## Multi-server deployment topology

- **Node 1 (control node):** postgres + control-plane + dashboard + caddy via compose
- **Node 2+ (runtime nodes):** tenant systemd units only; reach control-plane via
  `TECTON_API_BASE=https://tectonicagents.net` (not localhost)
- Tenant runtimes always run outside compose as systemd units on the host
- Only 443 public; nodes communicate internally

## Grok dispatch pattern for Tecton work

1. Create worktree: `git worktree add /tmp/tecton-grok-<task> -b grok/<task>`
2. Write `.workflow/<task>.md` brief (see template below)
3. Launch background with `notify_on_complete=true`:
```bash
grok --prompt-file .workflow/<task>.md \
  -m grok-4.5 \
  --cwd /tmp/tecton-grok-<task> \
  --always-approve \
  --max-turns 120 \
  --no-subagents \
  --output-format plain \
  > /tmp/tecton-grok-<task>.log 2>&1
```
4. Continue other parent work; wait for notify rather than polling.
5. After notify: read actual diff + log; do not trust exit code or summary.
6. Parent reruns full verification gates (cargo test, pytest, bot selftest).

## Grok task brief template structure

Required sections (in order):
1. **Branch + Worktree + Repo root** — exact paths, "do not touch main worktree"
2. **Context** — current state, what is wired, what is not, what is soft-live
3. **Architecture** — subsections per subsystem; explicit "do not touch" callouts
4. **Tasks** — numbered with exact constraints per task; include mock/test requirements
5. **Verification gates** — exact bash commands with expected output format
6. **Hard constraints** — numbered, absolute, non-negotiable items
7. **Output format** — exact schema for the final report

Key items always in hard constraints:
- No secrets logged, echoed, or returned to client
- RLS spine inviolable (all tenant reads via `db::tenant_conn`)
- Panel calls: urlguard before any outbound request
- Trust gate for power actions (`trust_permits_power()`)
- No mocks in production (`NEXT_PUBLIC_USE_MOCK=0`)
- Honest stubs only if path cannot be wired
- Commit with `--author="Tecton Build <build@tecton.local>"`

Key items always in verification gates:
```bash
cargo fmt --all -- --check
cargo test --all-targets --quiet
uv run --with pytest ... pytest -q tenant-runtime/tests
./panel-mcp/run_tests.sh
python3 tenant-runtime/agent/bot.py --selftest
scripts/launch-candidate-verify.py
scripts/launch-readiness-audit.py
```
