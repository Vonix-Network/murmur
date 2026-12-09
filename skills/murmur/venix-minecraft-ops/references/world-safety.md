# World Safety, Backup, and Restore

`applies_to`: Java Edition worlds and Pterodactyl-class hosting.
`source_fetched_utc`: 2026-08-07T02:33:48Z
`primary_sources`: https://pterodactyl.io/ ; target provider backup documentation; current Minecraft version documentation.

## Before mutation

Pin world name, MC/loader/pack/Java, server identity, and intended operation. Confirm players and obtain owner authority for disruption. Prefer a stopped or provider-consistent backup; live copies can be inconsistent. Preserve the original and record backup artifact ID, completion state, size/hash where exposed, and read-back.

## High-risk changes

World upgrade, dimension/world folder replacement, reset, rename, restore-over-live, mass extraction, and deletion are irreversible or destructive. Stage and test a copy when possible. Never delete `session.lock`/world data or overwrite a world merely because the server starts.

## Restore proof

A restore is not proven by an API response or file presence. Verify pre-state identity (world/level metadata, pack identity, expected files), boot to readiness, load the world, and perform a representative join/status check. If restore or backup creation is not exposed by the current effector, report `blocked:effector`.

## Migration

Separate world migration from loader/modpack migration. Record a rollback anchor before each. Do not combine version, loader, Java, and broad mod changes without a staged matrix and explicit owner authority.
