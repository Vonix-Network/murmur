# VeltSupport — public-facing AI support bot (separate Hermes process)

_Source: `vonix/vonix-network/SKILL.md` split from staged optimization 20260702T230816Z._

A SECOND Hermes process serves the public `#ai-support` channel (`1517649880070357192`). It runs from `~/DEV/VeltSupport/` with isolated `HERMES_HOME=~/DEV/VeltSupport/hermes_home`. Completely separate from the admin bot — different Discord application/token, different memory (none persistent), different skills, different toolset, different trust-gate plugin (`trust-gate-public`: tool whitelist + query/URL filter + `transform_llm_output` replacement). Even a perfect prompt injection extracts nothing because the process holds nothing of value — it never had admin memory, never loaded the `vonix-network` skill, never had filesystem tools.

Operational scripts at `~/DEV/VeltSupport/bin/`: `start.sh`, `stop.sh`, `restart.sh`, `status.sh`, **`verify.sh`** (42-case canary + Phase-3 additions, MUST pass before every start). Velt persona enforces verified-only answers: cite source for every fact (tool result, FAQ skill, or Vonix-Network MCP response), say "I'm not sure — please open a ticket in <#1465902840751853600>" when uncertain.

Full architecture: `~/DEV/VeltSupport/docs/{ARCHITECTURE,SECURITY,DEPLOYMENT,VONIX-MCP-INTEGRATION}.md`. The broader pattern (when to use one process vs two) is in `hermes-trust-gating` skill → `references/process-isolation-pattern.md`. Velt's MCP backend build recipe (Phase 1 — Venary-side HTTP MCP module with HMAC + audit + kill switch) is in `references/velt-mcp-build.md`.

### Velt v1 architecture (as built 2026-06-20)

Velt does NOT speak directly to Pterodactyl, SFTP, or the database. All Vonix-specific data flows through a single Venary module — `server/modules/velt-mcp/` — that exposes a loopback-only HMAC-authenticated MCP-over-HTTP endpoint at `http://127.0.0.1:3199/mcp/velt`. Velt holds ONE shared secret (`VONIX_MCP_HMAC_KEY` in its `.env`). The blast radius of total Velt compromise is "attacker can call the 13 read-only/ticket tools we explicitly registered" — nothing else.

```
Public Discord user
       │
       ▼  (#ai-support, channel 1517649880070357192)
Velt (Opus 4.7, separate Hermes process at ~/DEV/VeltSupport/)
       │   plugin: vonix-minecraft → HMAC-signed HTTP
       ▼
Venary :3199 /mcp/velt/*    (loopback-only — off-box callers get 404)
       │
       ├── /mcp/velt/health           (no auth — for admin dashboard health card)
       ├── /mcp/velt/tools            (HMAC-gated discovery)
       └── /mcp/velt/tool/<name>      (HMAC-gated dispatch; 13 tools)
                  │
                  ├── vonix_site_map / vonix_get_page_info       → velt_site_pages
                  ├── vonix_mc_servers / vonix_mc_server         → velt_mc_servers_public (VIEW over mc_servers)
                  ├── vonix_mc_status / vonix_mc_players         → existing PterodactylClient + smartPing
                  ├── vonix_faq_search / by_category / categories → velt_faq_entries (Postgres FTS)
                  ├── vonix_discord_channels / vonix_discord_rules → velt_faq_entries (category-scoped)
                  ├── vonix_open_ticket                          → openTicketProgrammatically() in discord/tickets.js
                  └── vonix_get_ticket_status                    → discord_tickets (owner-scoped)
```

Admin REST at `/api/admin/velt/*` (in the same module, separate `admin-router.js`) powers the **Velt** sidebar group in admin.vonix.network (Dashboard / MCP Settings / FAQ / Site Pages / Audit Log + Modpack panel extension on `admin-minecraft-detail`).

### Velt tables (migration 018)

| Table | Purpose |
|---|---|
| `velt_mcp_config` | Single row per tenant. `enabled` (master kill switch), `hmac_key_current/previous` (rotation), per-tool flags (`tool_flags` JSONB), rate limits, audit retention. |
| `velt_mcp_audit` | Every tool call: tool name, discord user id, args summary (secret-redacted), allow/deny, deny reason, latency, response bytes. Indexed (tenant_id, ts DESC) and (tool_name, ts DESC). |
| `velt_response_audit` | Every Velt→Discord outbound message. Raw + sanitized text + rewrite reason. For output-guard forensics. |
| `velt_faq_entries` | Operator-curated FAQ. Categories include `discord-channels` and `discord-rules` (sourced via vonix_discord_* tools, no separate tables). Postgres FTS index. |
| `velt_site_pages` | Operator-curated site nav map. Slug, title, description, audience, recommend_when. |
| `velt_wiki_articles` | WizeDeck-ready content (modpack guides, troubleshooting trees). Status enum: draft/pending_review/approved/archived. Version-incremented on body changes. Postgres FTS. |
| `velt_ticket_routes` | Maps category names ('support','feature-request','visual-report') → `discord_ticket_panels` (panel_id + button_idx). Admin UI populates; vonix_open_ticket returns 503 ticket_routing_not_configured if unset. |
| `velt_mc_servers_public` | VIEW over `mc_servers`. Omits `api_key` (the per-server pinger secret). This is what Velt reads through — never the raw table. |

All tables have `tenant_id TEXT NOT NULL DEFAULT '00000000-0000-0000-0000-000000000001'` for forward compat with the "public Discord-panel-as-a-service" future.

### Velt operator runbook (launch)

1. Create the **VeltSupport** Discord application (Developer Portal → New Application → Bot tab → enable Message Content + Server Members intents → copy token).
2. Read the HMAC key out of Postgres in a shell:
   ```
   sudo -u postgres psql -d venary_beta -tAc \
     "SELECT hmac_key_current FROM velt_mcp_config WHERE tenant_id='00000000-0000-0000-0000-000000000001'"
   ```
3. Populate `~/DEV/VeltSupport/hermes_home/.env`: `DISCORD_BOT_TOKEN=*** VONIX_MCP_HMAC_KEY=***`, plus the provider key.
4. In admin dashboard → Velt → MCP Settings: configure the 3 ticket routes (panel_id + button_idx for each category), flip the master `enabled` switch ON, enable `vonix_open_ticket` flag last.
5. `cd ~/DEV/VeltSupport && bin/verify.sh && bin/start.sh && tail -f hermes_home/logs/gateway.log`.

### Velt-specific pitfalls (in addition to the main pitfalls section below)

- **`velt_mcp_config.enabled` defaults to FALSE** after migration. Kill switch is on at install time on purpose. Flip via admin UI or `UPDATE velt_mcp_config SET enabled=TRUE WHERE tenant_id='...'` once Velt's `.env` is ready.
- **`vonix_open_ticket` flag also defaults FALSE.** It's the dangerous one — keep it off until `velt_ticket_routes` is populated, otherwise users get 503s.
- **Browser dashboard calling loopback MCP returns admin.html (SPA fallback) instead of JSON.** The MCP at `/mcp/velt/*` is loopback-only; nginx has no proxy rule for it. The admin dashboard's Backend Health card MUST call the admin-side proxy at `/api/admin/velt/backend-health`, NOT `/mcp/velt/health` directly. Symptom: "Unhealthy" pill with raw HTML in the body. Same gotcha applies to any future admin UI panel surfacing loopback-only telemetry.
- **In `velt-dashboard.js` (and any future admin page that uses both)** — the file imports both raw `api` and `VeltApi` from `velt-shared.js`. `api.get('/x')` hits `/api/x`, `VeltApi.get('/x')` hits `/api/admin/velt/x`. Mixing them silently 404s into the SPA fallback. Use `VeltApi.*` for ALL Velt-admin endpoints.
- **Smoke tests MUST exercise both no-arg and arg-bearing tools.** The Phase 1 dispatcher (in `server/modules/velt-mcp/index.js`) passed `{args, cfg, tenantId, userId}` as a single object to handlers, but handlers used `args?.query` treating the whole thing as args. Tools with no input (`vonix_mc_servers`, `vonix_faq_categories`) worked by accident — `args?.query` was undefined, which they didn't care about. Tools with input silently returned `bad_request`. Phase 1's `_smoke-test.js` only exercised `vonix_mc_servers` (the listing tool), missing the bug entirely. **Rule:** every smoke test must call at least ONE tool that requires a non-empty arg, AND assert on the returned `data` (not just `ok:true`). For Velt, that means a `vonix_faq_search({query:'x'})` or `vonix_wiki_get({slug:'y'})` assertion in every smoke pass.
