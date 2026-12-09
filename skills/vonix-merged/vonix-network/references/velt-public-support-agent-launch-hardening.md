# Velt public support agent — launch hardening notes

Use for VeltSupport / public Discord AI support bot work. The stable architecture remains: separate Hermes process with isolated `HERMES_HOME=/root/DEV/VeltSupport/hermes_home`, not the root/admin agent. This is a public trust boundary; process isolation beats prompt filtering.

## User preference for this task class

When WeedMeister asks for Velt status or architecture answers, answer **short and precise** first. Example:

- `This Hermes: gpt-5.5; Velt: claude-opus-4-7. Separate HERMES_HOME. Not running yet.`

Avoid long architecture essays unless asked.

## Current public-bot hardening pattern

- Runtime identity is `hermes_home/SOUL.md`; keep `persona.md` as a synced review copy only. Hermes loads `SOUL.md` from `HERMES_HOME` as the identity slot.
- Set `agent.skip_context_files: true` and `agent.load_soul_identity: true` in Velt's config so the public bot gets its Velt identity but does not ingest project `AGENTS.md`/workspace context.
- Keep `toolsets: [web]` and disable dangerous toolsets (`terminal`, `file`, `code_execution`, `memory`, `skills`, `delegation`, `cronjob`, `discord_admin`, etc.).
- `trust-gate-public` should whitelist only `web_search`, `web_extract`, and curated `vonix_*` public-support tools. Block `clarify` and `vision_analyze` unless explicitly re-scoped.
- `_env.sh` must source `hermes_home/.env` before verification/start so the same env (`VONIX_MCP_HMAC_KEY`, Discord token, model key) is present in scripts and gateway. Never print values; presence-only checks.

## Public knowledge / cheap-model strategy

This is not ML pretraining. Use **public-only KB/RAG seeding**:

1. Long approved modpack articles live in `velt_wiki_articles` with `status='approved'`.
2. Add many short, question-shaped public `velt_faq_entries` for common support asks so cheaper Sonnet-class models can retrieve one small answer instead of reasoning over a long article.
3. Good FAQ categories: `minecraft-pack-troubleshooting`, `modpack-better-minecraft-5`, `modpack-stone-block-4`, `modpack-isle-of-berk`, `modpack-otherworld-dnd`, `modpack-linggango`, `modpack-protocol-zero`.
4. FAQ entries should include exact version pins, install/join steps, Java/RAM, mismatch fixes, crash/FPS triage, and known public issues. Never include IPs, ports, configs, internal paths, panel IDs, hostnames, or ops details.
5. `vonix_open_ticket` should stay disabled until ticket routes have real panel IDs and the operator explicitly wants AI-created tickets.

## Backend fixes/pitfalls discovered

- `server/modules/velt-mcp/tools/wiki.js` should read approved rows from `velt_wiki_articles`, not require a Wiki.js API token/file. Public bot should not depend on a Wiki token.
- `server/modules/velt-mcp/rate-limit.js` custom key generator must use `express-rate-limit`'s `ipKeyGenerator(req.ip)` for IP fallback; otherwise `ERR_ERL_KEY_GEN_IPV6` warnings appear. Prefer per-user key when `discord_user_id` exists: `discord:<id>`, fallback `ip:${ipKeyGenerator(req.ip)}`.
- Velt MCP smoke tests must cover both no-arg and arg-bearing tools. Required checks: `vonix_faq_search({query:'login'})`, `vonix_site_map({})`, `vonix_mc_server`, `vonix_mc_status`, `vonix_mc_mods`, `vonix_wiki_search`, `vonix_wiki_get`, and `vonix_open_ticket` returning disabled when intentionally off.
- Public tool output must come from safe projections/tables (`velt_mc_servers_public`, public FAQ/site rows, approved wiki rows). Do not expose raw secret-bearing tables.

## Verification ladder

1. `cd /root/DEV/VeltSupport && bin/verify.sh` → require `Total failures: 0`.
2. Venary syntax: `node -c server/modules/velt-mcp/rate-limit.js` and `node -c server/modules/velt-mcp/tools/wiki.js` after edits.
3. Restart Venary after backend edits: `systemctl restart venary`, then `systemctl is-active venary` and fresh journal grep since `ActiveEnterTimestamp` for `ERR_ERL`, `ValidationError`, `velt-mcp`, errors/warnings.
4. Backend HMAC smoke: run `_smoke-test.js` with the HMAC key loaded in shell only; expected `5 passed, 0 failed` when MCP enabled.
5. Arg-bearing tool smoke through `/mcp/velt/tool/*` and confirm `ok=true` for read tools; `vonix_open_ticket` should be `403 tool_disabled` while intentionally off.
6. Only after green checks start `bin/start.sh`, then `bin/status.sh` and gateway log for Discord connection.

## Launch status language

Use direct state labels:

- `READY except Discord start` — tests green, gateway not running.
- `RUNNING` — gateway process alive and connected in logs.
- `NOT READY` — name the one blocker, not a broad todo list.
