# Pterodactyl and Minecraft Reference Map

`applies_to`: Venix's currently configured MCP surface; verify live tool registration before any operation.
`source_fetched_utc`: 2026-08-07T02:33:48Z
`primary_sources`: Venix profile MCP configuration and current signed runtime tool inventory; Pterodactyl API documentation.

## Current product boundary

The observed profile configuration has separate Pterodactyl MCP lanes for TGH and Kinetic. This is a routing hint, not a stable capability fact. The current session's signed runtime manifest and live tool inventory override this file. The profile-configured tools observed at research time were server inventory/info/utilization, power, console, file listing, and database listing. The Server Manager product manifest may expose a narrower effective boundary, including `list_backups` and without file/database reads. Reconcile the live registered tools and signed role manifest before selecting a procedure; on disagreement, use the narrower boundary and report `BLOCKED:effector`. File listing is not file mutation; database listing is not database effect authority. Backup create/restore and arbitrary SFTP/file writes remain unavailable unless freshly proven.

## Routing

- TGH/servercheap: use the `pterodactyl` lane only.
- Kinetic: use the `pterodactyl2` lane only.
- Resolve current server identity within the selected lane. Never reuse an ID across panels.
- Read first; any player-impacting power action requires fresh player evidence and owner authority.

Pair this map with `pterodactyl-panel-ops.md` and the existing `server-manager-operations-baseline` / `server-manager-evidence-pack` skills first. Load `pterodactyl-game-server-ops` only after live capability, signed role, trust, and effector checks pass. If tool reality or specialist manifests conflict with this file, use the narrower effective boundary and report the discrepancy.
