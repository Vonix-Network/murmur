# VeltSupport runtime knowledge/tool audit pattern

Session-derived audit notes for `/opt/veltsupport` public Hermes bot integrations.

## Current runtime shape to verify first

- Service: `/etc/systemd/system/veltsupport.service`
  - `HERMES_HOME=/opt/veltsupport/hermes_home`
  - `ExecStartPre=/opt/veltsupport/bin/verify.sh`
  - `ExecStart=/opt/veltsupport/bin/run.sh`
  - runs as `veltsupport`
- Runtime plugins:
  - `/opt/veltsupport/hermes_home/plugins/trust-gate-public/__init__.py`
  - `/opt/veltsupport/hermes_home/plugins/vonix-minecraft/__init__.py`
- Backend MCP implementation:
  - `/var/www/VenaryService/server/modules/velt-mcp/`
- Legacy Node bot/RAG code may exist under `/var/www/VeltBot/`, but `veltbot.service` can be inactive while `veltsupport.service` is the live public Discord bot.

Never read secret-bearing files. Use metadata, service state, sanitized config extraction, and DB counts only.

## Runtime tool access map

`trust-gate-public._on_pre_tool_call()` is the runtime enforcement layer. Even if request dumps show tool schemas offered to the model, the trust gate decides whether calls execute.

Important paths/functions:

- Allowlist defaults: `/opt/veltsupport/hermes_home/plugins/trust-gate-public/__init__.py`, `_DEFAULTS["allowed_tools"]`.
- Runtime enforcement: same file, `_on_pre_tool_call(tool_name, args, session_id, **_)`.
- Vonix tool registration: `/opt/veltsupport/hermes_home/plugins/vonix-minecraft/__init__.py`
  - `TOOLS` list defines Hermes-visible schemas.
  - `_call(name, args, discord_user_id)` POSTs to loopback backend.
  - `register(ctx)` calls `ctx.register_tool(...)`.
- Backend dispatcher/registry:
  - `/var/www/VenaryService/server/modules/velt-mcp/index.js`
  - `/var/www/VenaryService/server/modules/velt-mcp/tools/index.js`

Typical effective public allowlist after the trust gate:

- Web: `web_search`, `web_extract`
- Read-only browser: `browser_navigate`, `browser_snapshot`, `browser_scroll`, `browser_get_images`, `browser_console`, `browser_vision`
- Vonix public tools: `vonix_site_map`, `vonix_get_page_info`, `vonix_mc_servers`, `vonix_mc_server`, `vonix_mc_status`, `vonix_mc_players`, `vonix_mc_mods`, `vonix_faq_search`, `vonix_faq_by_category`, `vonix_faq_categories`, `vonix_wiki_search`, `vonix_wiki_get`, `vonix_discord_channels`, `vonix_discord_rules`

Common blocked tools despite appearing in request dumps: `browser_back`, `browser_press`, `browser_click`, `browser_type`, terminal/file/memory/skills/ticket tools.

## Knowledge source wiring

The public bot's authoritative runtime knowledge is mostly Postgres + loopback MCP, not the local skill file.

- `vonix_faq_search`
  - Hermes schema: `vonix-minecraft/__init__.py` `TOOLS` entry.
  - Backend: `/var/www/VenaryService/server/modules/velt-mcp/tools/faq.js::vonix_faq_search`.
  - Source: Postgres `velt_faq_entries` with `tenant_id = DEFAULT_TENANT` and `is_public = TRUE`.
  - Search: Postgres FTS via `to_tsvector(...) @@ plainto_tsquery(...)`.
- `vonix_mc_servers` / `vonix_mc_server`
  - Backend: `tools/mc-servers.js`.
  - Source: Postgres `velt_mc_servers_public` safe projection.
- `vonix_mc_status` / `vonix_mc_players`
  - Backend: `tools/mc-servers.js`.
  - Source: `velt_mc_servers_public` + smart ping; best-effort Pterodactyl status when mapped.
- `vonix_mc_mods`
  - Backend: `tools/mc-mods.js`.
  - Source: live Pterodactyl `/mods` directory through `mc_servers.pterodactyl_server_id`.
  - Returns sanitized jar filenames only; does not read file contents.
- `vonix_wiki_search` / `vonix_wiki_get`
  - Backend: `tools/wiki.js`.
  - Source: Postgres `velt_wiki_articles`, `status='approved'`.
- `vonix_site_map` / `vonix_get_page_info`
  - Backend: `tools/site-map.js`.
  - Source: Postgres `velt_site_pages`, `is_public=TRUE`.
- `vonix_discord_channels` / `vonix_discord_rules`
  - Backend: `tools/discord.js`.
  - Source: `velt_faq_entries` categories `discord-channels` and `discord-rules`.

## `vonix-public-faq` skill caveat

`/opt/veltsupport/hermes_home/skills/vonix-public-faq/SKILL.md` can exist and docs may call it canonical, but runtime may not load it:

- `agent.disabled_toolsets` may include `skills`.
- `agent.skip_context_files` may be true.
- Request dumps can be checked for whether the skill name/content appears in the system message.
- Current SOUL.md may include an inline `<public_faq>` block independent of the skill file.

Therefore, do not assume `vonix-public-faq` is what `vonix_faq_search` queries. Verify Postgres/MCP wiring first.

## `velt_mods.db` caveat

`/opt/veltsupport/research/generated/velt_mods.db` can exist with useful inventory tables (`mods`, `embedding_chunks`, `mod_metadata`) but still not be wired into runtime.

Durable audit checks:

1. Search for `velt_mods.db`, `mod_metadata`, `embedding_chunks`, planned tool names (`vonix_mod_search`, `vonix_mod_info`, `vonix_modpack_mods`) in:
   - `/opt/veltsupport/hermes_home/plugins/`
   - `/var/www/VenaryService/server/modules/velt-mcp/`
   - `/var/www/VeltBot/` if relevant.
2. Inspect `vonix-minecraft` `TOOLS` and backend `tools/index.js` registry.
3. Inspect Postgres public tables for imported mod inventory tables; absence means the SQLite inventory is offline/prototype-only.

Known pattern: `velt_mods.db` was only referenced by offline scripts under `/opt/veltsupport/scripts/` (`mod_ingest.py`, `build_embeddings.py`, `semantic_search.py`, `generate_mod_pages.py`, `enrich_mod_metadata.py`) and not by live MCP tools. `vonix_mc_mods` uses live Pterodactyl filenames instead.

## Gaps to report when found

- Stale docs may say MCP has 13 tools and ticket tools; code may have 14 read-only tools with wiki/mods and no ticket tools.
- `velt-mcp-usage` skill may be stale if it includes `vonix_open_ticket` / `vonix_get_ticket_status` but omits wiki/mods.
- `vonix-public-faq` may be stale relative to Postgres `velt_faq_entries`.
- Public FAQ rows tagged `needs_research` should be counted and reported; these are knowledge quality gaps.
- `velt_bot_kb_embeddings` may exist but be stale/unused by the current Hermes+MCP path.

## Safe verification commands/patterns

Use commands that do not print secrets:

- `systemctl show veltsupport.service -p FragmentPath -p ActiveState -p SubState -p User -p Group -p ExecStart -p ExecStartPre -p Environment --no-pager` with redaction for env-shaped output.
- `/opt/veltsupport/bin/verify.sh` to exercise trust gate + plugin checks.
- `curl -fsS http://127.0.0.1:3199/mcp/velt/health` is safe; health should not expose secrets.
- Postgres counts only, e.g. `count(*)` grouped by source/category; avoid selecting secret-bearing columns.
