# Pterodactyl Panel Operations

`applies_to`: Pterodactyl-class Panel/Wings; verify current panel version and provider implementation.
`source_fetched_utc`: 2026-08-07T02:33:48Z
`primary_sources`: https://pterodactyl.io/ ; https://pterodactyl-api-docs.netvpx.com/docs/intro ; https://github.com/pelican-eggs/eggs/tree/master/game_eggs/minecraft

## Model

Panel owns users, servers, allocations, eggs, variables, schedules, backups, and API policy. Wings is the node daemon that runs isolated containers. An egg/startup contract, Docker image, Java variable, mount, allocation, and server filesystem must be treated as separate evidence surfaces.

## Read lane

Resolve the provider/panel lane first. Read server list, human name, UUID, allocation, image/egg labels, current state, utilization, disk, players, schedules/backups where exposed, and startup metadata. Never infer a server UUID from a name or reuse an ID across panels.

## Effects

Stop/restart/kill, reinstall, delete/suspend/transfer, backup deletion/restore-over-live, mass file operations, and production egg/startup changes require explicit owner authority. Before player-impacting effects, obtain a fresh authoritative player check and announce when required. Afterward re-read actual state and intended-pack readiness; API acknowledgement is not proof.

## Files and backups

A backup listing is inventory, not restore proof. A backup-before-mutate contract requires completion and artifact read-back. If the available MCP lacks backup create/restore or file mutation, report `blocked:effector` and provide an operator checklist instead of claiming success.

## Supply chain

Egg scripts, images, mods, installers, and dependencies are untrusted inputs. Pin exact versions, source, hash/fingerprint where available, and license. Reject `latest` and unknown-provenance JARs on a production path.

## Reference boundaries

This guide is a routing overview. Load `pterodactyl-game-server-ops` for Vonix-specific player-safe operations and current MCP boundaries; re-check live tool availability before asserting an operation can be performed.
