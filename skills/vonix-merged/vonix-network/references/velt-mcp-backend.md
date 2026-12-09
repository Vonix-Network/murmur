# Velt MCP backend — operator runbook

The Velt MCP backend is the HMAC-authenticated MCP-over-HTTP server that the public Velt support bot calls for everything Vonix-specific. Lives inside Venary at `server/modules/velt-mcp/`, mounted at `127.0.0.1:3199/mcp/velt`. **Loopback-only** — off-box callers get a flat 404.

This file is the runbook: how to operate it, debug it, rotate its keys, kill-switch it, and verify it's healthy. Pair it with the "Velt MCP backend" section in the main `vonix-network` SKILL.md for the architecture context.

## File layout

```
/var/www/VenaryService/server/modules/velt-mcp/
├── README.md                  ← in-repo operator doc (mirror of much of this file)
├── _lib.js                    ← shared helpers: loadConfig (cached 5s), ok/fail, isLoopback, DEFAULT_TENANT
├── _smoke-test.js             ← run after restart to verify the module is alive
├── audit.js                   ← redactArgs, recordAudit (async, non-blocking)
├── health.js                  ← /health implementation
├── hmac.js                    ← canonicalRequest, hmacMiddleware
├── index.js                   ← main router (loopback gate, dispatcher, audit wrap)
├── kill-switch.js             ← killSwitchAllows()
├── rate-limit.js              ← standardLimit, ticketLimit (per-Discord-user keyGen)
└── tools/
    ├── index.js               ← REGISTRY: { name → { handler, requires_flag, schema_version, rate_class } }
    ├── site-map.js
    ├── mc-servers.js
    ├── faq.js
    ├── discord.js
    └── tickets.js             ← calls into discord/tickets.js::openTicketProgrammatically()
```

Mount point in `server/app.js`:

```js
// ── Velt MCP (loopback-only AI support bot backend) ────────
app.use('/mcp/velt', require('./modules/velt-mcp'));
```

## Initial bring-up (first time after migration 018 applies)

The migration auto-runs on `systemctl restart venary`. After that:

```bash
# 1. Verify migration applied
sudo -u postgres psql -d venary_beta -tAc \
  "SELECT id FROM schema_migrations WHERE id LIKE '018%'"
# expect: 018_velt_mcp.sql

# 2. Verify config row exists
sudo -u postgres psql -d venary_beta -tAc \
  "SELECT enabled, length(hmac_key_current) AS keylen, jsonb_typeof(tool_flags) AS flags_type
   FROM velt_mcp_config WHERE tenant_id='00000000-0000-0000-0000-000000000001'"
# expect: f|64|object

# 3. Verify view exists and returns servers
sudo -u postgres psql -d venary_beta -tAc \
  "SELECT count(*) FROM velt_mc_servers_public"
# expect: 6 (current production count)

# 4. Verify all 7 new tables exist
sudo -u postgres psql -d venary_beta -tAc \
  "SELECT table_name FROM information_schema.tables
   WHERE table_name LIKE 'velt_%' ORDER BY table_name"
# expect: velt_faq_entries, velt_mc_servers_public, velt_mcp_audit,
#         velt_mcp_config, velt_response_audit, velt_site_pages,
#         velt_ticket_routes, velt_wiki_articles
```

## Reading the HMAC key (without leaking it)

The seeded HMAC key is read by a human in a shell — never piped through agent transcripts:

```bash
sudo -u postgres psql -d venary_beta -tAc \
  "SELECT hmac_key_current FROM velt_mcp_config
   WHERE tenant_id='00000000-0000-0000-0000-000000000001'"
```

Copy the value (64 hex chars) into the Velt profile's `.env`:

```
VONIX_MCP_HMAC_KEY=<64-hex-chars>
```

The Velt Phase-3 plugin reads this from `os.environ` and uses it to sign every request. **Never paste the key into the agent transcript** — it grants the same authority as a panel admin would over Velt's data plane.

## Enabling Velt MCP (after initial review)

```bash
# Master switch
sudo -u postgres psql -d venary_beta -c \
  "UPDATE velt_mcp_config SET enabled=TRUE WHERE tenant_id='00000000-0000-0000-0000-000000000001'"

# Enable individual tools (read-only ones safe to ship first)
sudo -u postgres psql -d venary_beta -c "
UPDATE velt_mcp_config
SET tool_flags = '{
  \"vonix_site_map\": true,
  \"vonix_get_page_info\": true,
  \"vonix_mc_servers\": true,
  \"vonix_mc_server\": true,
  \"vonix_mc_status\": true,
  \"vonix_mc_players\": true,
  \"vonix_faq_search\": true,
  \"vonix_faq_by_category\": true,
  \"vonix_faq_categories\": true,
  \"vonix_discord_channels\": true,
  \"vonix_discord_rules\": true,
  \"vonix_get_ticket_status\": true,
  \"vonix_open_ticket\": false
}'::jsonb
WHERE tenant_id='00000000-0000-0000-0000-000000000001'"
```

**Note:** `vonix_open_ticket` is deliberately left disabled until `velt_ticket_routes` is seeded with real panel/button mappings (admin UI does this in Phase 2). Enabling the tool while routes are NULL just causes it to return `503 ticket_routing_not_configured` for every call.

To enable ticket opening once routes are populated:

```bash
sudo -u postgres psql -d venary_beta -c "
UPDATE velt_mcp_config
SET tool_flags = jsonb_set(tool_flags, '{vonix_open_ticket}', 'true'::jsonb)
WHERE tenant_id='00000000-0000-0000-0000-000000000001'"
```

The change takes effect within 5 seconds (config cache TTL).

## Smoke test

After every restart that touches this module:

```bash
# Read the HMAC key (shell-only, do not log)
export VELT_HMAC_KEY=$(sudo -u postgres psql -d venary_beta -tAc \
  "SELECT hmac_key_current FROM velt_mcp_config
   WHERE tenant_id='00000000-0000-0000-0000-000000000001'")

# Run the test
/root/.nvm/versions/node/v22.22.2/bin/node \
  /var/www/VenaryService/server/modules/velt-mcp/_smoke-test.js
```

Expected: 5 sections pass when MCP is enabled. Output looks like:

```
1. Health endpoint (no auth)            ✓
2. HMAC verify — valid signature        ✓
3. HMAC verify — invalid signature      ✓
4. HMAC verify — clock skew             ✓
5. Unknown tool                         ✓
5 passed, 0 failed.
```

If the MCP is disabled (kill switch off), sections 2 and 5 fail informatively with instructions to flip the switch.

## Kill switch (incident response)

If Velt starts misbehaving (output guard miss, novel prompt injection succeeds, anything sketchy in audit logs), flip the master switch:

```bash
sudo -u postgres psql -d venary_beta -c \
  "UPDATE velt_mcp_config SET enabled=FALSE
   WHERE tenant_id='00000000-0000-0000-0000-000000000001'"
```

Within 5 seconds (config cache TTL), every tool call returns `503 velt_mcp_disabled`. Velt's persona is configured to gracefully apologize and direct users to the ticket channel when this happens. **The /health endpoint still returns 200**, so external uptime monitors don't flap.

Restore with the same query and `TRUE`.

The kill switch event is itself audited — every blocked call writes a row to `velt_mcp_audit` with `allowed=false`, `deny_reason='velt_mcp_disabled'`. This gives you a count of how many calls would have been served while the switch was off (useful for post-incident review).

## HMAC key rotation (zero-downtime)

```bash
# Generate new key
NEW=$(openssl rand -hex 32)

# Promote current → previous, install new as current
sudo -u postgres psql -d venary_beta -c "
UPDATE velt_mcp_config
SET hmac_key_previous = hmac_key_current,
    hmac_key_current = '$NEW'
WHERE tenant_id='00000000-0000-0000-0000-000000000001'"

# Update Velt's .env with the new key
# (do this manually in a shell — agent never sees the value)
echo "VONIX_MCP_HMAC_KEY=$NEW" # — paste into ~/DEV/VeltSupport/hermes_home/.env

# Restart Velt so it picks up the new env var
bash ~/DEV/VeltSupport/bin/restart.sh

# Wait at least 5s (config cache TTL) for the server to pick up both keys.
# During this overlap window: both old and new keys are accepted.
sleep 10

# Clear the previous slot
sudo -u postgres psql -d venary_beta -c \
  "UPDATE velt_mcp_config SET hmac_key_previous = NULL
   WHERE tenant_id='00000000-0000-0000-0000-000000000001'"
```

The server tries `hmac_key_current` first, then `hmac_key_previous` if set. As long as both slots are populated during a rotation, no request fails.

## Audit log inspection

Recent activity:

```bash
sudo -u postgres psql -d venary_beta -c "
SELECT
  ts,
  tool_name,
  discord_user_id,
  allowed,
  deny_reason,
  latency_ms
FROM velt_mcp_audit
ORDER BY ts DESC
LIMIT 50;"
```

Group by tool to find usage patterns:

```bash
sudo -u postgres psql -d venary_beta -c "
SELECT
  tool_name,
  COUNT(*) AS total,
  COUNT(*) FILTER (WHERE allowed) AS allowed,
  COUNT(*) FILTER (WHERE NOT allowed) AS denied,
  ROUND(AVG(latency_ms)) AS avg_ms
FROM velt_mcp_audit
WHERE ts > now() - INTERVAL '24 hours'
GROUP BY tool_name
ORDER BY total DESC;"
```

Find a specific Discord user's recent calls:

```bash
sudo -u postgres psql -d venary_beta -c "
SELECT ts, tool_name, allowed, deny_reason
FROM velt_mcp_audit
WHERE discord_user_id = '<DISCORD_USER_ID>'
  AND ts > now() - INTERVAL '7 days'
ORDER BY ts DESC;"
```

Outbound Velt → Discord messages (separate audit table — captures the actual user-visible response):

```bash
sudo -u postgres psql -d venary_beta -c "
SELECT ts, discord_user_id, rewrite_reason, length(sanitized_response) AS resp_len
FROM velt_response_audit
WHERE ts > now() - INTERVAL '1 hour'
ORDER BY ts DESC;"
```

`rewrite_reason` is non-NULL when the output guard had to modify Velt's response (regex catch, refusal-line enforcement, etc.). High frequencies of one reason mean the persona is producing borderline output — patch the persona, not the guard.

## Audit retention

The `audit_retention_days` column on `velt_mcp_config` is configured (default 90 days) but **not yet enforced by the module**. Add a daily cron to prune:

```bash
# Cron daily at 03:00 UTC
0 3 * * * sudo -u postgres psql -d venary_beta -c \
  "DELETE FROM velt_mcp_audit WHERE ts < now() - INTERVAL '90 days'; \
   DELETE FROM velt_response_audit WHERE ts < now() - INTERVAL '90 days';"
```

Or wire this into the existing Hermes cron via the `cronjob` tool with `no_agent=True` and a script that runs the SQL.

## Known gaps + future work

- **`mc_servers.pterodactyl_server_id` column doesn't exist yet.** `vonix_mc_status` therefore falls back to `smartPing` only (no panel-side uptime). When you wire this up, add a migration `019_mc_pterodactyl_link.sql` adding the column + an admin-dashboard UI to populate it.
- **Audit retention is not enforced** (see above).
- **`pgcrypto` extension** is needed for `gen_random_bytes` in the migration's seed step. The migration `CREATE EXTENSION IF NOT EXISTS pgcrypto` is included. On a DB user without `CREATE EXTENSION` privilege, you must precreate it as superuser once: `CREATE EXTENSION pgcrypto;` in `venary_beta`.
- **`GET /mcp/velt/tools` discovery endpoint** doesn't honor per-tool flags — lists everything in `REGISTRY`. Acceptable: the response is just names, no schema. If you want "only what's actually callable right now", add `?enabled_only=1` support.
- **`vonix_open_ticket` rate limiting is per-Discord-user, not per-IP.** The `keyGenerator` reads `req.body.discord_user_id` first — make sure the calling client (the Velt plugin) actually sets this field on every ticket-open request. Without it, the limiter degrades to per-IP, and since everything is loopback the limit becomes effectively global.

## Debugging path when smoke test fails

| Symptom | Diagnostic | Fix |
|---|---|---|
| `/health` returns 500 | `journalctl -u venary -n 30 --no-pager \| grep velt-mcp` | Look for module import errors. Check that all 6 tool files exist under `tools/`. |
| `/health` returns 503 | Postgres connection error in deps | `sudo -u postgres psql -d venary_beta -c '\\dt'` — DB accessible? |
| HMAC valid sig returns 401 | Likely clock skew between Velt's box and Venary's | `date -u` on both; ensure NTP is running |
| HMAC valid sig returns 503 | Master kill switch is off | `SELECT enabled FROM velt_mcp_config` — flip TRUE |
| HMAC valid sig returns 403 | Per-tool flag is FALSE | `SELECT tool_flags FROM velt_mcp_config` — set the tool's flag to true |
| Tool returns `unknown_tool` | Tool name typo OR tool not in REGISTRY | Check `tools/index.js::REGISTRY` keys |
| `vonix_open_ticket` returns `ticket_routing_not_configured` | `velt_ticket_routes` rows have NULL `panel_id` | Populate via admin UI or directly: `UPDATE velt_ticket_routes SET panel_id=<N>, button_idx=<I> WHERE category='support'` |
| Audit log empty after calls | `recordAudit` failing silently | `journalctl -u venary -n 50 \| grep audit` — pg insert error? |

## Why this architecture instead of just letting Velt hit Venary's existing /api/* directly?

- **Single auth boundary** — Velt holds ONE HMAC key for the MCP. The MCP talks to Postgres/Pterodactyl/Discord with its own scoped credentials. Velt never gets a panel key, DB password, SFTP key.
- **Curated tool surface** — Velt has access to 13 named tools, not 200+ Venary routes. The blast radius from a Velt compromise is bounded by the tool list.
- **Audit-by-default** — every call is logged, before any prompt-injection can cover its tracks. Postgres rows can be tampered with, but the kill switch is independent.
- **Rate limiting in the right layer** — per-Discord-user, enforced server-side, can't be model-policed.
- **Kill switch in the right layer** — flip one bool, no service restart needed.
- **Schema versioning ready** — every response carries `_schema_version: 1`. When we add fields in v2, Velt's plugin knows what it's talking to.

This is the same shape as a public-API-for-AI-agents design — and the future "Discord support bot as a public service" mode just needs multi-tenant scoping bolted on (already designed: every table has a `tenant_id` column, default tenant is the Vonix one).
