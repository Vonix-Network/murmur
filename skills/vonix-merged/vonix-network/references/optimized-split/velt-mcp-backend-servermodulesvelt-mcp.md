# Velt MCP backend (server/modules/velt-mcp/)

_Source: `vonix/vonix-network/SKILL.md` split from staged optimization 20260702T230816Z._

Phase 1 of the Velt rollout shipped a full **MCP-over-HTTP server inside Venary** that the VeltSupport bot calls for everything Vonix-specific (server list, FAQ, ticket creation, site nav). Lives at `/var/www/VenaryService/server/modules/velt-mcp/`, mounted at `127.0.0.1:3199/mcp/velt` (loopback-only — off-box callers get a flat 404).

The bot never talks to the Pterodactyl panel directly, never reads `mc_servers` directly, never holds an admin key. Single trust boundary: **Velt ↔ Venary**, authenticated by HMAC-SHA256. Even total compromise of Velt limits the blast radius to "can list public site pages + open tickets via your existing ticket system."

Key facts a future agent needs:

- **Tools**: 13 registered (12 read tools enabled by default, `vonix_open_ticket` disabled until `velt_ticket_routes` is populated via admin UI). Tool list and rate classes in `server/modules/velt-mcp/tools/index.js::REGISTRY`.
- **Config row**: `SELECT * FROM velt_mcp_config WHERE tenant_id='00000000-0000-0000-0000-000000000001'`. Holds `enabled` (kill switch), `hmac_key_current` + `hmac_key_previous` (rotation), `tool_flags` (per-tool boolean JSONB), rate limits, audit retention.
- **Master kill switch**: `UPDATE velt_mcp_config SET enabled=FALSE` → every tool call returns `503 velt_mcp_disabled` within 5s (config cache TTL). Health endpoint still works.
- **Audit log**: every tool call writes a row to `velt_mcp_audit` (allow/deny + reason + latency + response preview). Every outbound Discord message logs to `velt_response_audit`. 90-day retention configured but NOT YET ENFORCED — needs a daily cron.
- **Health endpoint**: `curl http://127.0.0.1:3199/mcp/velt/health` returns `{ status, version, uptime_s, deps: { postgres, pterodactyl }, config: { enabled, tools_enabled_count } }`. No auth required; useful for the admin dashboard's health page.
- **Smoke test**: `VELT_HMAC_KEY=<hex> node /var/www/VenaryService/server/modules/velt-mcp/_smoke-test.js`. Tests health, valid HMAC, invalid HMAC, clock skew, unknown tool. Run after every venary restart that touches this module.
- **HMAC scheme**: canonical request `METHOD\nPATH\nSHA256_HEX(rawBody)\nTIMESTAMP_MS`. Headers `X-Velt-Signature` (hex) + `X-Velt-Timestamp` (unix ms). 60-second replay window. Constant-time compare. Tries current key, then previous, for zero-downtime rotation.
- **Pterodactyl integration**: `vonix_mc_status` reads from `mc_servers.pterodactyl_server_id` if present — column doesn't exist yet, so currently falls back to `smartPing` only. Future migration will add it.
- **Ticket routing**: `velt_ticket_routes` table maps category names (`support`, `feature-request`, `visual-report`) to `panel_id` + `button_idx`. NULL until admin UI seeds them. `vonix_open_ticket` returns 503 `ticket_routing_not_configured` until populated.
- **Discord tickets refactor**: `server/modules/discord/tickets.js` now exports `openTicketProgrammatically({ panelId, buttonIdx, discordUserId, discordUsername, intakeAnswers, summary })` for non-interaction callers (Velt). Existing `openTicket(interaction, ...)` unchanged.

Full operator runbook (enable, rotate keys, run smoke test, kill-switch incident response): `references/velt-mcp-backend.md`.

### Velt MCP operational quick-ref

```bash
# Read seeded HMAC key (only in a shell, NEVER into agent transcript)
sudo -u postgres psql -d venary_beta -tAc \
  "SELECT hmac_key_current FROM velt_mcp_config WHERE tenant_id='00000000-0000-0000-0000-000000000001'"

# Enable Velt MCP (after reviewing tool flags)
sudo -u postgres psql -d venary_beta -c \
  "UPDATE velt_mcp_config SET enabled=TRUE WHERE tenant_id='00000000-0000-0000-0000-000000000001'"

# Kill switch (incident response)
sudo -u postgres psql -d venary_beta -c \
  "UPDATE velt_mcp_config SET enabled=FALSE WHERE tenant_id='00000000-0000-0000-0000-000000000001'"

# Recent audit log (does anyone need debugging?)
sudo -u postgres psql -d venary_beta -c \
  "SELECT ts, tool_name, allowed, deny_reason, latency_ms FROM velt_mcp_audit ORDER BY ts DESC LIMIT 20"
```
