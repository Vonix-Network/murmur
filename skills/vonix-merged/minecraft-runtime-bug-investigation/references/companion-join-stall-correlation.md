# Companion join-stall correlation reference

Use this reference when a performance or compatibility companion is blamed for players hanging on `Joining World`, `Loading terrain`, or appearing in the void.

## Evidence boundary

Temporal correlation—especially two players failing after installation—prioritizes the companion but does not prove causality. Pin the exact loaded JAR filename, version, size, SHA-256, Minecraft/Forge/Java lane, original-mod version, dependency stack, player, world, and incident timestamp.

## Source/artifact inventory

Inspect the packaged JAR, not only source. Read `META-INF/mods.toml` and the mixin JSON. Classify every mixin as common or client-side and record its target. Search transformed code for `ClientLevel`, connection/login listeners, packet handlers, chunk/terrain handlers, and level initialization. A companion containing only common AI/egg/effect transforms plus client renderer/model transforms, with no login/level/chunk/network surfaces, has no direct login hook on source inspection; indirect server-tick or client-render effects remain hypotheses requiring runtime evidence.

## Runtime acceptance boundary

- Mixin application proves only that class transformation reached the observed classes.
- Server `Done` proves server readiness, not a healthy player path.
- A port-bind failure, partial startup, or cleanup exception invalidates the player-runtime gate.
- A client failure from another version, loader stack, or adjacent mod must not be transferred to the affected pin.
- A client log is not proof that the player joined; require the server's exact player join/leave/disconnect lines.

## Differential A/B

Use the same disposable world, player, loader, dependencies, configs, and fresh logs:

1. Exact pack with the suspect companion absent on both client and server.
2. Same stack with the exact pinned companion present on both sides.

Compare exact mod lists and hashes before interpreting the result. Do not remove unrelated mods or delete configs as a first response.

## Incident classification

- Server never records login/join: inspect network, authentication, handshake, registry, and server-side load/stall evidence.
- Server records login but not `joined the game`: inspect server handshake, player data, world/level creation, chunk preparation, and server-thread stalls.
- Server records `joined the game` while client remains on the loading screen: inspect client packet/level/render paths and obtain a client thread dump while frozen.
- Player is joined but sees void/empty terrain: inspect chunk delivery, client level state, spawn coordinates, registry parity, and renderer errors; do not infer a render cause from the screenshot alone.

Prioritize patch-specific `MixinApplyError`, `InvalidInjection`, linkage failure, disconnect, watchdog, or server-thread stall at the incident timestamp. Keep update-check timeouts, optional missing textures, absent-target optional mixins, and generic resource warnings separate unless a reproduced user-path trace connects them.

## Reporting rule

If the actual client/server pair from the incident is unavailable, report `blocked` or `not reproduced`. Do not invent a render, packet, worldgen, or void cause from source absence alone. Record the exact next owner request: client `latest.log`/`debug.log`, crash or `hs_err` files, server `latest.log`/`debug.log`, console window, timestamps, player name, and exact mod versions/hashes.
