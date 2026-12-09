# Kinetic Minecraft deployment gates

Session-derived reusable detail for Pterodactyl/Kinetic mod deployments.

## Required preflight

Pin the exact panel lane and full server UUID. Use the live MCP manifest, not skill prose, to verify available operations. Read target identity, current utilization/state, player impact, `/mods`, `/logs`, and any backup/rollback evidence before mutation.

## Artifact packet

Record the final local path, Minecraft/loader/Java target, metadata, size, and SHA-256 for every JAR. If a repair or rebuild occurred, recompute the hash from the final `build/libs` artifact and discard earlier evidence tied to the old digest. Never deploy a stale or guessed path.

## Effector gate

A complete file deployment needs all of: upload/write, remote file read-back, backup or rollback path, power control, and readable logs/console. `list_server_files` proves inventory only; it does not read file contents or upload files. If upload/write or read-back is missing, return `BLOCKED:effector` and leave the server untouched. Do not substitute console commands or guessed HTTP endpoints.

## Activation and announcement

`Running` is not readiness. After upload, require remote read-back of each intended JAR, start/restart under owner authority, readable fresh logs showing the intended mod IDs initialized, stable readiness (`Done (` where applicable), and related-error checks. Only then may an owner-authorized public announcement be sent; verify the Discord message response and channel read-back.

## Known LuckPerms packet

For the Minecraft `26.1.2` NeoForge lane used in the referenced deployment, the selected artifact was `LuckPerms-NeoForge-5.5.57.jar`. Treat the version as a candidate to revalidate against current upstream metadata; always record the final downloaded JAR hash and metadata before upload.
