# Full cross-host server migration and swap

Use this reference when two existing Minecraft/Pterodactyl installations must exchange hosts or when a local VPS is the destination. This is a full-install migration, not a `/mods` update.

## Required identity model

Record the mapping before copying:

- source server ID, panel/node/host, display name, live pack identity
- destination host/node and destination server record/UUID
- intended swap, written explicitly as `source pack -> former host of other pack`

Do not infer identity from an 8-character ID, a directory name, or a matching mod count. On a same-host Pterodactyl install, a raw UUID directory is not a destination server until the panel DB, node, allocation, egg/docker image, startup variables, and volume all agree.

## Capacity gate

Before starting a full mirror or copy, calculate all simultaneous storage commitments:

- staged source trees
- partial destination trees
- rollback/world archives
- existing server volumes and safety headroom

Require enough free space for the complete destination trees plus retry overhead. If the destination host cannot hold both packs and staging, stop before more writes. Do not solve capacity by deleting staging, source files, backups, or partial copies without explicit cleanup authority. Prefer direct source-to-destination transfer or a temporary external staging host when available.

## Safe sequence

1. Freshly check players and state on both sources.
2. `save-all flush`, stop cleanly, and poll until both are confirmed `offline`.
3. Create and verify origin world archives. Preserve them in place.
4. Build complete source manifests, including relative path, file type, size, and checksum where practical. Include `world`, `mods`, `config`, `kubejs`, `defaultconfigs`, `datapacks`, `libraries`, root launcher files, player/account files, mod databases, and operator backups.
5. Transfer to the opposite host, never back to a directory named after the source by accident. Use resumable transfer, but log every failed or skipped path.
6. Retry known missing critical files before declaring a tree complete. Root launcher files such as `unix_args.txt`, databases such as `vonixguardian.db`, and world files are acceptance blockers.
7. Register/configure destination server records before booting. Set RAM, Java/docker image, Forge/MC version, startup variables, allocations, and volume UUID deliberately. Do not repurpose an unrelated registered server.
8. Read back destination manifests and compare source/destination counts, sizes, and checksums. Aggregate bytes and `/mods` counts are preliminary evidence only.
9. Boot each destination and require a real readiness gate: `running`, `Done (` in the correct latest log, successful console `list`, expected mod initialization, no crash report or datapack/worldgen fatal. Verify the expected world identity and important player/mod database state.
10. Keep source copies and rollback archives until both destinations pass. Cleanup is a separate, explicitly authorized effect.

## Concrete session evidence

For the FTB Architects ↔ Sunlit Cobblemon swap, see `references/full-cross-host-migration-20260719.md` for the observed mapping, transfer recovery, preserved archive sizes, SHA-256 read-back, and the FTB runtime failure transcript.


A completed mirror job is not a completed migration. `DONE` from a downloader only means the loop ended; inspect `SKIP`, HTTP failures, permission errors, and manifest deltas. File presence is not runtime acceptance, and panel `running` alone is not boot acceptance.

If a copy job is filling the host, stop it safely, record the partial paths and disk state, and report the blocker. Do not continue blindly into a 95%+ full filesystem. A partial raw volume is evidence of work, not a usable destination.

## Signed URL and retry pattern

Never paste or persist JWT-bearing upload/download URLs in agent-visible command text. Fetch a fresh signed URL inside a short script, use it immediately, and discard it. For transient HTTP 4xx/5xx or HTTP/2 failures, retry the individual path with a fresh URL and verify its resulting size/checksum. Do not accept a failed critical file because a later aggregate total looks plausible.

## Cross-host swap checklist

- [ ] exact source-to-former-host mapping recorded
- [ ] both sources offline after flush
- [ ] origin world archives present and preserved
- [ ] complete manifests produced; skipped paths resolved
- [ ] destination host has capacity with headroom
- [ ] destination panel records/volumes/allocations configured
- [ ] source/destination checksums or deterministic metadata comparison passed
- [ ] both destinations booted and logs reached readiness
- [ ] worlds/player state/mod databases verified
- [ ] source cleanup separately authorized
