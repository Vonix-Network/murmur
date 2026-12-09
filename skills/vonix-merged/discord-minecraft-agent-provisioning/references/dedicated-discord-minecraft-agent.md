# Dedicated Discord Minecraft Agent — session detail

## Verified wiring pattern

- Keep the specialist profile separate from the default profile.
- Put Pterodactyl client keys in the specialist profile `.env` under named variables; config uses `${PTERODACTYL_CLIENT_API_KEY}` and `${PTERODACTYL_KINETIC_API_KEY}`.
- For the legacy Pterodactyl MCP implementation, use an isolated venv with `mcp[cli]>=1.0.0,<2.0.0`; the upstream import path `mcp.server.fastmcp` is incompatible with MCP 2.0.
- Configure `tools.include` as a YAML list, not a comma-separated scalar. A safe client allowlist is `list_servers`, `get_server_info`, `get_server_utilization`, `send_power_action`, `send_console_command`, `list_server_files`, and `get_server_databases`.
- A native `hermes mcp test` may list admin tools even when Hermes filters them from the agent; verify both the selected count in `hermes mcp list` and the native discovery result.

## Discord routing pattern

Use a unique bot token in the specialist profile. Set:

```text
DISCORD_ALLOWED_USERS=<owner IDs>
DISCORD_HOME_CHANNEL=<channel ID>
DISCORD_FREE_RESPONSE_CHANNELS=<channel ID>
```

The home/free-response channel can accept messages without a mention or thread. Keep the user allowlist; do not open the bot globally merely to remove ping friction.

## 24/7 systemd pattern

```bash
HERMES_HOME=/root/.hermes/profiles/<profile> hermes gateway install --system --run-as-user root --no-start-now
HERMES_HOME=/root/.hermes/profiles/<profile> hermes gateway start --system
systemctl is-active hermes-gateway-<profile>.service
systemctl is-enabled hermes-gateway-<profile>.service
```

If the agent is running inside the default gateway, its self-kill guard can block `hermes gateway restart`; use the profile-aware system command from a detached/outside process or let systemd restart the process after a targeted termination. Always read back the new PID, active state, logs, and MCP child processes.

## Evidence expectations

- MCP transport connected is not panel auth proof.
- `GET /api/client` returning 200 plus server names/identifiers proves the API key and panel route.
- SFTP `pwd` against panel-provided host/port proves the public key was accepted; keep private key paths and contents out of reports.
- `403 AccessDeniedHttpException` after a fresh key usually means the panel key's IP allowlist, especially when no-auth is 401.
