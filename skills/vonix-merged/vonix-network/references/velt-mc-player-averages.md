# vonix_mc_player_averages (Velt MCP)

Operator rule (2026-07-09): public bot answers **average** server/network player counts from history, not a single live ping.

## Defaults when the user is vague

| Omitted | Answer with |
|---|---|
| Time window | **last 24h AND last 7d** |
| Server / network | **every server + full-network concurrent average** |
| Named one server | that server only (still 24h+7d unless range given) |
| "network" only | `scope: "network"` |

## Data

- Table: `uptime_history` (`players_online`, `checked_at` text ISO)
- Writer: Venary `minecraft` module `router._pingAll` every 60s
- Per-server avg: `AVG(players_online)` including zeros
- Network avg: per-minute `SUM(players_online)` across servers → then `AVG` those totals

## Surfaces to touch when changing the tool

1. Handler: `/var/www/VenaryService/server/modules/velt-mcp/tools/mc-servers.js`
2. Registry: `…/velt-mcp/tools/index.js`
3. Flag merge (do not replace whole object):
   `UPDATE velt_mcp_config SET tool_flags = tool_flags || '{"vonix_mc_player_averages": true}'::jsonb …`
4. Plugin: `/opt/veltsupport/hermes_home/plugins/vonix-minecraft/__init__.py`
5. Trust-gate: `config.yaml` allowlist + `plugins/trust-gate-public` defaults
6. Persona: `SOUL.md` + `skills/velt-mcp-usage`
7. Restart venary → chown hermes_home edits to `veltsupport` → `verify.sh` green → restart veltsupport

## Ownership pitfall

Agent root edits under `/opt/veltsupport/hermes_home` flip files to `root:root` → verify fails with `Permission denied` on config.yaml and topic prefilter falls back ON. Always `chown veltsupport:veltsupport` before restart.

Full checklist also under skill `veltbot-knowledge-ops` → `references/player-count-averages.md`.
