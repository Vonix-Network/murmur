# FTB Architects Exodus update runbook

Session-specific detail for updating **FTB Presents Architect's Exodus** on Vonix while preserving world/player data. This complements `references/ftb-modpack-deployment.md` and should be consulted when the target is server `9d78d4e1` / FTBAE.

## Known target facts

- Pack slug: `ftb-presents-architects-exodus`
- Server id: `9d78d4e1`
- SFTP user pattern: `jkggeawt.9d78d4e1@<node>.thegamehosting.com:2022`
- Known previous node: `us24.thegamehosting.com`
- Loader/runtime: Forge 1.20.1, Java 21
- LuckPerms policy: reuse prior known-good `LuckPerms-Forge-5.4.102.jar` unless WeedMeister explicitly asks to change it; newer LP builds often introduce Java/yolk compatibility problems.

## User corrections captured

1. Do **not** frame updates as replacing/deleting the whole production directory. Determine exact paths to replace, merge, and preserve.
2. Be storage-aware on the VPS. A clean staged tree is mandatory, but infinite historical full staging trees are not. Save small manifests from old staging, then clean/reuse/delete disposable staging as needed.
3. Update custom Vonix-installed mods during modpack updates: VSU, Viscord, and VonixGuardian should be current compatible builds. LuckPerms is the exception and should be reused from the previous known-good deployment.
4. Return to WeedMeister with “what needs to be replaced” before staging the production update.

## FTBAE 1.3.0 staging facts from 2026-07-02

- CurseForge server file id: `8352264`
- File: `ftb-presents-architects-exodus-1.3.0-server.zip`
- FTB IDs from `install.sh`: `pack_id=127`, `version_id=100400`
- Forge dir: `1.20.1-47.4.20`
- Vanilla staged mods: 326
- Prior full staged mods with Vonix additions: 330
- Staging path used: `/root/staging/ftb-architects-exodus-update-8352264/server`

Pack mod replacements vs previous staging:

```text
ConstructionSticks-1.20.1-1.2.5.jar -> ConstructionSticks-1.20.1-1.2.6.jar
animus-1.20.1-3.0.26.jar -> animus-1.20.1-3.0.27.jar
collective-1.20.1-8.37.jar -> collective-1.20.1-8.39.jar
ftb-exodus-companion-20.1.2.jar -> ftb-exodus-companion-20.1.3.jar
sophisticatedstorage-1.20.1-1.4.62.1899.jar -> sophisticatedstorage-1.20.1-1.4.62.1908.jar
```

Custom mod policy applied in staging:

```text
LuckPerms-Forge-5.4.102.jar                  reuse previous known-good
viscord-forge-4.2.2.jar                      keep/current unless clean newer build exists
vonix_server_utilities-forge-1.6.0.jar       update from 1.5.1
vonixguardian-forge-1.20.1-1.2.0.jar         update from 1.0.3
```

SQLite/JIJ audit passed for VSU 1.6.0 and VG 1.2.0: both carried `META-INF/jarjar/sqlite-jdbc-3.46.1.0.jar`, no flat `org/sqlite/jdbc4` provider at jar root.

`defaultconfigs` was unchanged vs previous staging. New staged tree had no `server.properties`; production should preserve/merge live `server.properties` rather than blindly using installer output.

## FTBAE 1.5.0 staging + deploy facts from 2026-07-15 (1.4.0 → 1.5.0)

- CurseForge server file id: `8433350` → `ftb-presents-architects-exodus-1.5.0-server.zip` (isServerPack=true, MC 1.20.1/Forge)
- FTB IDs from `install.sh`: `pack_id=127`, `version_id=100419` (1.3.0 was 100400)
- Forge dir unchanged: `1.20.1-47.4.20` (same as 1.3.0/1.4.0 → **launcher contract matches prod; keep prod's root `unix_args.txt`/`run.sh`/`user_jvm_args.txt` untouched**)
- Vanilla staged mods: 327; with 4 Vonix injections: **331**. Prod 1.4.0 was 330 (326 vanilla + 4 Vonix). Delta = 1 new pack mod (`modular-routers`).
- Prod-version detection tell: `ftb-exodus-companion-20.1.X.jar` in `/mods` (1.3.0=20.1.3, 1.4.0=20.1.4, 1.5.0=20.1.5). Boot log prints `ftbexoduscompanion (version 20.1.4 -> 20.1.5)`.
- Resolve CF file via `api.curse.tools` (no key): project id `1585530`, then `/v1/cf/mods/1585530/files/<fileid>`. The CF server .zip is only a ~2KB FTB bootstrap (`install.sh` with pack/version ids) — run the **FTB Server Installer** binary (`github.com/FTBTeam/FTB-Server-Installer/releases/latest/download/ftb-server-linux-amd64`, flags are SINGLE-dash: `-auto -force -accept-eula -no-java -pack 127 -version 100419 -dir <dir> -validate`) to fetch the real ~850MB pack.

Vonix custom-mod policy applied 2026-07-15 (build from HEAD, not RELEASE-*/ dirs):

```text
LuckPerms-Forge-5.4.102.jar            reuse (pulled the exact live jar from prod /mods; class-file major 0x3d=Java17, safe on java_21)
viscord-forge-mc1.20.1-4.2.2.jar       keep (HEAD already 4.2.2)
vonix_server_utilities-...-1.6.1.jar   keep (HEAD already 1.6.1)
vonixguardian-...-1.3.10.jar           UPDATE from 1.3.7 (HEAD = 1.3.10, built at mc-1.20.1/forge/build/libs/)
```

SQLite/JIJ audit passed: VSU 1.6.1 and VG 1.3.10 both ship `META-INF/jarjar/sqlite-jdbc-3.46.1.0.jar` (SAME version) → JIJ resolver de-dups, no JPMS `ResolutionException`. Viscord ships no sqlite.

Deploy mechanics used (all verified this session): SFTP-batch via `/root/.ssh/ptero_ftb_architects_ed25519`, user `jkggeawt.9d78d4e1@us24.thegamehosting.com:2022`. rename-aside `mods`/`config`/`kubejs`/`defaultconfigs` → `.pre-1.5.0-<TS>`; `put -r *` staged trees (331 jars + 375 config entries uploaded in ~50s same-DC); restore live Vonix config (LP h2 db 81920b, viscord.toml 7182b, VSU data.db+shm+wal, VG config.json, vonix_server_utilities.properties) from the `.pre` backup over the staged defaults; keep launcher files + `vonixguardian.db` (248MB root DB) + world + player state untouched. See `references/sftp-batch-modpack-swap.md` for the generic recipe.

## Known non-fatal boot signatures (do NOT treat as deploy regressions)

- **Viscord 4.2.2 startup-embed `ClassNotFoundException`.** On prod boot (where a real Discord token is present), Viscord connects fine (`Connected as [FTBAE]...#7533`, `Discord module enabled`) but then throws when posting its one-time startup embed:
  ```
  EventSubclassTransformer: Could not find parent .../javacord/api/entity/message/MessageBuilderBase for class .../MessageBuilder
  java.lang.ClassNotFoundException: network.vonix.viscord.shadow.javacord.api.entity.message.MessageBuilderBase
    ... EventSubclassTransformer.buildEvents ... BotClient.sendEmbed ... DiscordPlatform.sendStartupEmbed
  ```
  Forge's eventbus transformer chokes lazy-loading the shadowed Javacord `MessageBuilder` at first `sendMessage`. This is a **pre-existing Viscord 4.2.2 shadow-relocation quirk, present before this update** — it does NOT appear in an offline local boot test (no token → send path never exercised), so a clean boot-test log does not prove it absent on prod. Bot login/config/linking still work; only the startup embed fails. A real fix would be a Viscord shadow-relocation patch (see skill `vonix-network` → `references/architectury-mod-shadow-relocation.md`), separate from any pack update. Report as a known caveat, don't block the deploy or roll back for it.
- **VonixGuardian `getServerDirectory() reflection failed, using cwd` WARN** / `NoSuchMethodException: DedicatedServer.getServerDirectory()` — benign VG fallback to cwd; VG still loads config and registers `/vg`. Appears in both local test and prod.
- Advancement/tag parse errors (`darkutils:tome_runelic`, `animus:*`, `ftbexoduscompanion:beckoning_denied`) are pack-content datapack issues shipped by the 1.5.0 pack itself, not caused by the deploy.

## Local boot-test port-conflict false alarm

An empty local boot test can crash with `Failed to initialize server` at `MinecraftServer.java:635` whose ROOT cause (buried above the crash-report NPE) is `**** FAILED TO BIND TO PORT! bind(..) failed: Address already in use`. This host has other MC servers via `docker-proxy` on 25565. It means the pack loaded fully (all 331 mods + datapacks + EMC) and is a FALSE alarm, not a pack failure. Fix: set `server-ip=127.0.0.1` + a confirmed-free `server-port` (check `ss -ltnp`) in BOTH `server.properties` AND `default-server.properties` (first-boot merges the default over yours), wipe the partial `world`, and re-run to get a real `Done (`.

## Replacement manifest shape

### Replace whole paths after backup + stop

- `/mods/` — whole directory, staged pack 1.3.0 + custom Vonix jars.
- `/libraries/` — whole Forge/library set from installer.
- `/defaultconfigs/` — pack-owned; unchanged in 1.3.0 but safe to replace.
- `/kubejs/` — whole directory; 1 file removed and 19 changed vs old staging.
- `/datapacks/` — if present in staged server.
- `/resourcepacks/` — if present in staged server.
- `/shaderpacks/` — if present in staged server.
- `/ftbteambases/` — if present in staged server.
- `/run.sh`, `/run.bat` — replace from staged version.
- `/unix_args.txt` — create/copy from `/libraries/net/minecraftforge/forge/1.20.1-47.4.20/unix_args.txt` after extraction.

`/local/` exists in staged output; confirm live does not contain server-specific runtime data before replacing.

### Merge/review, not blind overwrite

- `/config/`
  - Pack configs changed: `attributefix.json`, `crash_assistant/modlist.json`, `ftbquests/quests/chapters/rise_from_hel.snbt`, `iceandfire-common.toml`, `metadata.json`, `quark-common.toml`.
  - Preserve/carry forward runtime custom config dirs/files: `config/luckperms/`, `config/viscord/`, `config/vonixguardian/`, `config/vonix_server_utilities/`, `config/vonix_server_utilities.properties`.
- `/server.properties` — preserve live server-specific settings; staged tree may not include it.
- `/world/serverconfig/` — world-specific; never replace blindly.
- `/user_jvm_args.txt` — set intentionally for prod allocation (do not accept installer default blindly).

### Preserve entirely

- `/world/`
- `/world/playerdata/`, `/world/stats/`, `/world/advancements/`
- `/world/data/ftbquests/`
- `/world/ftbchunks/`
- `/world/region/`, `/world/entities/`, `/world/poi/`, dimensions
- `/backups/`
- `/logs/` unless intentionally cleaning after backup
- `/ops.json`, `/whitelist.json`, `/banned-players.json`, `/banned-ips.json`, `/usercache.json`
- `server-icon.png` if custom
- live credential-bearing or DB runtime files for LuckPerms, VonixGuardian, VSU, Viscord unless deliberately migrated

## Production deploy pitfalls learned from the standalone FTBAE skill

- `feature_limits.backups == 0` on Architects/TGH panel1 means `create_backup` returns a backup-limit/TooManyBackups-style error even when no backup can be made. Do not block forever; rely on rename-aside plus optional SFTP world archive if the operator wants extra safety.
- Pterodactyl `/files/rename` requires HTTP `PUT`. If a script silently uses `POST`, the rename is skipped and decompressing new files in-place can create duplicate old+new mod jars. Verify every rename response before extracting.
- After any bad in-place extract, dedupe by deleting the known old versions, then re-list `/mods` and boot only after no duplicate mod IDs remain.
- Post-maintenance publishing is part of completion: update Venary modpack metadata, refresh server-list where applicable, and post green completion embeds via Venary bot to `#server-updates` plus the per-server channel.

## Pre-production checklist

- [ ] Finish/verify custom mod builds.
- [ ] Run local Java 21 parity boot.
- [ ] Confirm `Done (` reached.
- [ ] Confirm LuckPerms, VSU, Viscord, and VonixGuardian initialize.
- [ ] Reject `ResolutionException`, `Failed to boot`, crash reports, and silent exits.
- [ ] Fresh player count poll immediately before production action.
- [ ] If players online, use announced maintenance.
- [ ] `save-all flush` before stop.
- [ ] Create Pterodactyl backup preserving world/player data.
- [ ] Replace only approved paths, then boot and verify logs rather than only `running` state.
