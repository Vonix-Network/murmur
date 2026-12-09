# All-Server Safe Update AIO Runbook

Use this for **any Vonix Pterodactyl server update**, not only FTBAE / StoneBlock / FTB packs. It is the umbrella workflow for full server-pack swaps, FTB installer packs, single-mod waves, loader/version bumps, and mixed mod+config updates.

## Scope

Applies to every Vonix game server unless the operator explicitly gives a narrower runbook:

- Servercheap panel (`mcp_pterodactyl_*`, Client API env, `/root/.hermes/scripts/ptero.py`)
- Kinetic panel (`mcp_pterodactyl2_*`) where applicable
- Forge / NeoForge / Fabric-derived packs, including Sinytra Connector packs
- FTB installer packs, CurseForge/Modrinth server packs, Google Drive serverpack zips, and hand-built server directories

Completion gate: the target server is verified `running`, latest log contains `Done (` / equivalent readiness marker, player `list` responds, critical custom mods loaded if applicable, and the operator/community has a concise status update.

## Non-negotiable safety rules

1. **Confirm identity and panel.** Server IDs are not globally unique. Verify name, panel prefix, current state, docker image/Java, and root file list before touching files.
2. **Fresh player safety check before any stop/restart/kill.** Use console `list` via the helper/fleet script; do not trust stale join/leave log inference.
3. **Never mutate live player accounts for diagnostics.** No op/deop/LP parent changes/ban/give/tp tests unless the user explicitly asked for that operation.
4. **Preserve state first.** Never delete/replace these unless the user explicitly authorizes a wipe:
   - `world/`, `DIM*`, playerdata/stats/advancements
   - root mod databases (`*.db`, e.g. `vonixguardian.db`)
   - `server.properties`, `eula.txt` when tuned
   - `ops.json`, `whitelist.json`, `banned-*.json`, `usercache.json`, `usernamecache.json`
   - Vonix configs: `config/luckperms/`, `config/viscord/`, `config/vonixguardian/`
   - operator-named rollback tarballs/backups
5. **Rename-before-delete.** Move old dirs/files to timestamped `.pre-<version>-<UTC>` or `.old-<version>-<UTC>` names. Do not `rm -rf mods/` / `config/` during the active window.
6. **Announce planned maintenance.** For player-present changes, use `references/announced-restart-workflow.md`; post community-facing embeds via Venary `/api/admin/discord/send`, not `send_message`.

## Decision tree: choose the update path

### A. Single jar / small delta

Use `scripts/multi_jar_deploy.py` or MCP file tools. Pre-flight each jar's `META-INF/mods.toml`, upload while running, delete old jar(s), verify `/mods`, then restart with player-aware warnings.

### B. FTB-Team installer pack

Use `references/ftb-modpack-deployment.md`, then return here for the cross-server safety gates: preserve list, datapack migration, version switcher/egg startup check, Discord announcement, post-boot verification.

### C. Operator-supplied serverpack zip/tarball

Use `references/staged-local-boot-test-before-modpack-swap.md`, then return here for datapack migration and prod post-boot checks.

### D. Loader / MC / Java / panel version switch

File uploads alone may not update the Pterodactyl egg's version-switcher metadata. Verify:

- Docker image / Java yolk matches pack requirement
- root startup contract (`/unix_args.txt` vs `server.jar`) matches the egg
- if the panel has a UI version switcher, the operator may need to apply it manually unless Application API access exists for that panel

## Universal pre-flight checklist

1. **Server identity snapshot**
   - `stats` / resources (`current_state`, RAM, uptime)
   - server metadata (`name`, docker image, limits)
   - root listing and `/mods` count
   - current loader/MC/pack version from logs or launcher files
2. **Rollback inventory**
   - existing panel backups if available
   - operator-named rollback tarball(s)
   - timestamped pre-update dir names to create
3. **New pack inventory**
   - MC version, loader + exact loader version
   - Java requirement
   - mod count and added/removed mod IDs
   - required libraries/startup files (`libraries/`, `run.sh`, `user_jvm_args.txt`, `unix_args.txt`, `server.jar` if egg expects it)
4. **Dependency audit**
   - read `META-INF/mods.toml` for custom/Vonix jars and newly added jars
   - confirm required deps exist in target pack
   - confirm LuckPerms bytecode is compatible with Java yolk
   - run sqlite JIJ/shade collision audit when VSU/VG/other sqlite mods are present
5. **Local or parity boot**
   - full packs must boot locally before prod swap
   - verify `Done (` and custom mod init lines
   - treat local boot as necessary but not sufficient: prod world/datapack migration still required

## Safe datapack/world migration (mandatory when mods/datapacks changed)

This is the failure mode from Linggango 6.5: the server launched, but prod `world/level.dat` still had `DataPacks.Enabled` entries for 153 old/removed datapacks. Minecraft aborted with:

```text
Failed to load datapacks, can't proceed with server load
java.lang.IllegalStateException: Overworld settings missing
```

Run this before first prod boot whenever the update removes/renames mods or datapacks.

### What to compare

- Old/prod world: `/world/level.dat` → `Data.DataPacks.Enabled`
- New pack actual providers:
  - `vanilla`
  - `mod:<modid>` for every jar that loads as a mod in the new pack
  - custom datapacks under `config/openloader/data`, `kubejs/data`, `world/datapacks`, or pack-specific datapack folders that will exist after deploy

### Safe procedure

1. Stop server cleanly if running: `save-all flush`, `save-off`, kick only if authorized, then `stop` and poll offline.
2. Download `/world/level.dat` and `/world/level.dat_old`.
3. Save local backups and upload remote backups, e.g. `/world/level.dat.pre-<version>-<ts>`.
4. Parse NBT with `nbtlib` or equivalent. Inspect:
   - `Data.DataPacks.Enabled`
   - `Data.DataPacks.Disabled`
   - `Data.WorldGenSettings.dimensions`
5. Remove only enabled datapack IDs that are absent from the new pack. Preserve current mod IDs and current custom datapacks. Do **not** use `--safeMode` by default; it can strip too much for modded worlds.
6. Upload patched `level.dat` only after backup verification.
7. Start once and watch for `Failed to load datapacks`, `Overworld settings missing`, or missing-dimension errors.
8. If removing stale `DataPacks.Enabled` entries is not enough, compare `Data.WorldGenSettings.dimensions` against a locally boot-verified fresh world from the new pack. Stale dimensions/worldgen providers from removed mods can still make the registry decode fail even when no `Missing data pack` lines remain. The safer next step is to replace `WorldGenSettings` with the new pack's locally verified structure while preserving the prod world seed/`generate_features`/`bonus_chest`, then back up and upload `level.dat` again. Do this in one orchestrator script, not by hand-editing live state.
9. If it still fails after current-pack datapacks + current-pack worldgen are present, stop and restore the backup before trying broader surgery.

### Abort conditions

Stop and ask/operator-review if:

- `minecraft:overworld` is absent from `WorldGenSettings.dimensions` in the original file
- the update removed a dimension mod that has player-built content and no migration plan
- the missing datapack is a current custom datapack the new pack should have included
- the only proposed fix is `--safeMode` on a live modded world

## Startup contract / version switcher checklist

Many TGH Forge eggs choose startup by root files:

```bash
[ ! -f unix_args.txt ] && -jar server.jar || @unix_args.txt
```

Before start, verify:

- `/unix_args.txt` exists at root and contains the nested Forge/NeoForge argfile contents, not just a nested `@libraries/.../unix_args.txt` pointer.
- `/libraries/net/minecraftforge/forge/<mc>-<forge>/unix_args.txt` or NeoForge equivalent exists.
- `/user_jvm_args.txt` exists and heap fits allocation.
- If the egg expects `server.jar`, upload the correct launcher jar too, but do not assume that replaces the panel version switcher.
- If panel UI version switcher exists, confirm it was applied or explicitly note that Client API cannot currently switch it.

## Automation discipline: write one safe orchestrator before mutating

For non-trivial server updates/fixes, do not improvise a long chain of tiny ad-hoc scripts. Prethink the safe path and write one auditable `.py`/`.sh` orchestrator that performs the whole repair with checkpoints:

1. discover state and validate server identity/panel;
2. stop/kill only when authorized and justified;
3. download local backups and upload remote backups before edits;
4. patch/move/upload with idempotent checks;
5. verify launcher/version/datapack/worldgen state;
6. start once and watch logs to `Done (` or a concrete fatal marker;
7. print every remote backup path and changed file.

Keep destructive actions gated inside functions with explicit assertions (server id, current state, expected file sizes, `minecraft:overworld` present). This saves downtime and makes rollback obvious.

## Prod swap flow

1. Announce maintenance and warning cadence.
2. Stage upload while running when safe (mods/config tarballs, `mods_new/`, `config_new/`) to minimize downtime.
3. At T-0: `save-all flush` → `save-off` → stop → poll offline.
4. Rename old managed dirs/files to timestamped backups.
5. Move/extract new managed dirs/files into place.
6. Restore preserved configs/databases/player state.
7. Run datapack migration if not already done.
8. Verify root startup contract and panel version switcher requirement.
9. Start and watch logs until success/fatal.

## Post-boot verification

- `current_state == running`
- log has `Done (` / `For help, type "help"`
- console `list` returns player capacity
- critical custom mods initialize (VG/VSU/Viscord/LuckPerms where installed)
- no fresh fatal crash report or `Failed to load datapacks`
- website/admin metadata updated if the public version changed
- Discord completion embed posted through Venary bot for community-facing channels

## Rollback criteria

Rollback immediately if:

- boot cannot reach `Done (` after a concrete, understood retry
- datapack/world migration would require destructive safeMode/reset without operator approval
- new pack corrupts or rejects the existing world/dimensions
- a custom Vonix mod hard-crashes and no compatible jar is available quickly

Rollback should restore renamed `mods/`, `config/`, launcher files, and backed-up `level.dat`; never delete the operator's rollback tarball.

## Related detailed runbooks

- `references/staged-local-boot-test-before-modpack-swap.md` — operator-provided full serverpack zips/tars
- `references/ftb-modpack-deployment.md` — FTB-Team installer packs
- `references/announced-restart-workflow.md` — player-safe warning/restart cadence
- `references/signed-url-upload-pattern.md` — sub-1GB signed upload primitive
- `references/vsu-sqlite-jpms-collision.md` — sqlite/JIJ collision audit and fix
- `references/luckperms-java-compat.md` — LuckPerms Java/yolk compatibility
- `references/sinytra-connector-silent-boot-kill.md` — Sinytra silent boot failure mode
