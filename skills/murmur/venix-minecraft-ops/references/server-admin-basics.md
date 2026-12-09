# Server Administration Basics

`applies_to`: Java Edition dedicated servers; exact keys vary by Minecraft version.
`source_fetched_utc`: 2026-08-07T02:33:48Z
`primary_sources`: https://minecraft.wiki/w/Server.properties ; exact target-version server documentation

## Basics

Identify edition, exact version, jar/loader, Java, working directory, process supervisor/panel, allocation, and intended player count. Inspect `server.properties`, EULA state, allowlist/ops/ban lists, world name, logs, and startup command without exposing secrets.

Core surfaces: bind/allocation and `server-port`; authentication (`online-mode`, secure profile); access control (allowlist, ops, bans); gameplay (`difficulty`, `gamemode`, spawn protection); resource behavior (`view-distance`, `simulation-distance`, entity/chunk pressure); RCON/query only when required and protected.

## Health

Panel/process `running` is not readiness. Require a fresh boot marker, no new fatal errors, intended mod/pack load, status/join evidence when claimed, and a bounded MSPT/TPS observation for performance claims. Classify failures as JVM, loader, dependency, config, world, network/auth, or resource pressure before changing anything.

## Network

Keep the game port private to the intended edge. For domain-based Java Edition access, a DNS-only A/AAAA target may use the default port; a non-default port needs an `_minecraft._tcp` SRV record pointing at the hostname and port. DNS cutovers are owner-authorized effects and require both A and SRV validation when applicable.

## Safe change order

Read → pin → stage → backup → one scoped change → boot/readiness → join or representative feature → report. Never mix a loader bump, world upgrade, and broad mod update in one unexplained change.

## Do not infer

Exact property support, restart requirements, Java line, loader compatibility, player impact, and mod side from memory or filenames. Re-check current primary docs and target evidence.
