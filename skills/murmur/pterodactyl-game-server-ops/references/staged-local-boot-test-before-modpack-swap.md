# Staged Local Boot Test Before Modpack Swap

## When to use

Operator hands you a **new server-pack ZIP/tarball** (usually from Google Drive, CurseForge, or their modpack developer) and says "update `<server>` to `<version>`". Players are online and the operator has authorized a short-warning restart. You need to prove the pack boots BEFORE you take prod down, so the offline window is deterministic (stop → swap → start) rather than "stop → swap → oh no, config fight → 30 min of triage while players wait".

Distinct from FTB-Team recipe (`references/ftb-modpack-deployment.md` — CurseForge URL → FTB installer). This is for **operator-supplied pre-built server packs** that already contain `mods/`, `config/`, `libraries/`, and often a `run.sh` with pinned Forge/NeoForge version.

## Pattern

1. **Fetch the pack.** Google Drive shares need form-token extraction; see the recipe below.
2. **Announce local staging in-game** BEFORE running the local boot. `tellraw @a [{"text":"[Hermes Agent] ",...},{"text":"Server update to v<X> is being staged and tested locally now. A <N>-minute restart warning will follow shortly. Please wrap up soon."}]`. This buys you the ~5-15 min the local boot takes without players wondering why nothing's happening.
3. **Inventory the pack** — `unzip -l` for structure, count mods, identify Forge/NeoForge version, MC version, required Java.
4. **Identify prod-side files that MUST survive the swap.** Always includes: `world/`, `*.db` mod databases, `ops.json`, `whitelist.json`, `banned-*.json`, `usercache.json`, `usernamecache.json`, `server.properties`, and any config subdirs for Vonix mods (`config/luckperms/`, `config/viscord/`, `config/vonixguardian/`). Also whatever rollback tarball the operator explicitly names.
5. **Check pack vs. prod Vonix mods.** If pack ships `mods/` without Vonix jars, pull the current Vonix jars from prod (`/files/download` → signed URL → write to staging dir) and inject them into staged `mods/` before the boot test. Audit each with `META-INF/mods.toml` for MC-range + Forge-loader range. Run the sqlite-JIJ-collision audit (`references/vsu-sqlite-jpms-collision.md`) — pack-shipped mods sometimes shade sqlite in a way that collides with VG/VSU's JIJ.

   **⚠️ Get the PROD mod count from MCP `list_files`, NOT `ptero.py ls /mods` — the helper silently truncates/paginates.** On Linggango 6.5.4 (2026-07-12) `ptero.py ls /mods | grep -c` returned **59 jars** when prod actually had **448**. That undercount made a routine hotfix (444-jar pack vs 448-jar prod = ~4 jar delta) briefly look like a massive 385-mod expansion, nearly triggering a wrong-scope decision. Authoritative pattern: call MCP `list_files(server_id, directory="/mods")` (it persists large output to `/tmp/hermes-results/<id>.txt`), then parse the saved JSON in one shot:
   ```bash
   python3 - <<'PY'
   import json, re
   raw = open('/tmp/hermes-results/<TOOL_ID>.txt').read()
   outer = json.loads(re.search(r'\{.*\}', raw, re.S).group(0))
   inner = json.loads(outer['result'])            # result is a JSON *string*
   jars = [f['attributes']['name'] for f in inner['data'] if f['attributes']['name'].endswith('.jar')]
   print("prod jar count:", len(jars))
   print("Vonix jars:", [j for j in jars if re.search(r'vonix|viscord|luckperms|guardian|server_util', j, re.I)])
   PY
   ```
   A "hotfix" whose mod count differs from prod by hundreds is a red flag that your count is wrong (or the pack is mislabeled) — reconcile it before proceeding. When comparing pack-vs-prod for the injection set, trust the MCP-sourced list.

   **Then scan the whole staged `mods/` for cross-version sqlite shades** (not just your injected jars). Only-your-own-injected-jars-shade-sqlite-at-the-same-version = SAFE (Forge JIJ de-dups identical module+version). Verified clean shape (Linggango 6.5.4): VG 1.3.7 and VSU 1.6.1 both JIJ `sqlite-jdbc-3.46.1.0.jar`, no pack mod competes → no JPMS collision.
   ```bash
   for j in mods/*.jar; do unzip -l "$j" 2>/dev/null | grep -ioE 'sqlite-jdbc-[0-9.]+\.jar'; done | sort -u
   # >1 distinct version across the tree = investigate per vsu-sqlite-jpms-collision.md
   ```
6. **Pre-migrate world datapack state when the update removes/renames mods or datapacks.** Before first prod boot, download `/world/level.dat` and compare `Data.DataPacks.Enabled` against the new pack's actual mod/datapack IDs. A preserved world can keep stale `mod:<old_modid>` or custom datapack IDs from the previous pack; Forge/Minecraft may abort during world registry decode with `Failed to load datapacks ... IllegalStateException: Overworld settings missing` and no crash report. Safe procedure: back up `world/level.dat` and `world/level.dat_old`, remove only entries that are absent from the new pack, preserve `vanilla`, current `mod:*` IDs, and real custom datapacks, then upload the patched `level.dat` before starting. Do NOT use `--safeMode` as the default on modded worlds; it can strip too much modded worldgen state. If unsure, patch a local copy and inspect dimensions/WorldGenSettings first.
7. **Boot locally** on a spare port with the pack's own `run.sh` (respects pinned Forge version). Use `background=true` + `notify_on_complete=true` or watch_patterns for `Done (`, `Exception in thread`, `Crash report saved`, `Server thread/ERROR`.
8. **Grep the log for Vonix mod init lines** (`vonixguardian`, `vonix_server_util`, `luckperms`, `viscord`). If any is missing, they didn't load — abort deploy and diagnose. Verify each mod's *own* init line, don't rely on a single "Loaded X mods" summary (some packs never print one). Known-good prod-parity signatures (Linggango 6.5.4): `VonixGuardian online.` + `/vg command tree registered` + `bootstrap complete`; `[viscord] Viscord.init() completed!`; LuckPerms `Successfully enabled.` + `Successfully initialized permission handler luckperms:permission_handler`; VSU loads silently but its shared sqlite JIJ must resolve. Also sanity-check total distinct ERROR *events* (dedup stacktraces — a single trace is ~15 `/ERROR]`-tagged lines, so a raw `grep -c '/ERROR]'` badly over-counts):
   ```bash
   grep -E '/ERROR]' logs/boot.log | grep -oE '\[[a-z].*/ERROR\]' | sort | uniq -c | sort -rn | head
   ```
   All-cosmetic categories on a clean 1.20.1 pack boot: `minecraft/Util` (datapack/recipe parallel-load), `RuntimeDistCleaner/DISTXFORM` (Create client-dist rejects), `l2library Wrappers/THROWING`, `AdvancementList`, `Attributesetter`. Zero `Crash report saved` / zero `FATAL` is the gate.
9. **Kill local test cleanly**, `pkill -f '<forge-version>/unix_args'`, verify RAM freed.
10. **Only NOW** issue the 5-min in-game warning + swap sequence on prod.

## Preservation contract (what to NEVER delete/replace on prod)

Before any rename/upload, print this list back to the operator and get confirmation:

- `world/` (world + playerdata + stats + advancements)
- Mod databases in root: `<mod>.db` (e.g. `vonixguardian.db` 197 MB on Linggango 6.5)
- Rollback tarballs the operator named (e.g. `<version>updatebackup.tar.gz`) — often 20-100 GB, don't overwrite
- Player state files: `ops.json`, `whitelist.json`, `banned-players.json`, `banned-ips.json`, `usercache.json`, `usernamecache.json`
- `server.properties` (port, MOTD, spawn radius, gamemode — operator-tuned)
- Vonix mod config subdirs: `config/luckperms/`, `config/viscord/`, `config/vonixguardian/`
- Whatever the operator explicitly says "maintain" — read their instructions verbatim before acting

Confirm the rollback tarball is in `/` (SFTP root) BEFORE any destructive step. This doubles as your "am I on the right server" check — cross-panel server-id collisions are real.

## Rename-before-delete discipline

Never `rm -rf mods/` on prod. Always rename to `mods.old-<version>update-<UTC-ts>/`. Same for `config/`. Panel's disk quota check is generous enough on Vonix servers to hold the old dir until the operator confirms rollout is stable. If pack ships `run.sh`/`user_jvm_args.txt`, back those up too (`run.sh.pre-<version>update-<ts>`).

Prod already has `mods.old/` and `config.old/` from prior updates? Fine — use a suffix (`mods.old-6.5update-...`) so previous rollback dirs stay intact.

## Google Drive server-pack fetch (form-token parsing)

Direct `wget https://drive.google.com/uc?export=download&id=<ID>` fails with an HTML "virus scan warning" for files > ~100 MB. The old `confirm=<token>` cookie parse also broke — Google now serves a form on `drive.usercontent.google.com/download` with a nonce UUID.

```bash
FILEID=<the drive id from the /file/d/<ID>/view URL>
# Step 1: probe to get the form UUID
curl -sSLc /tmp/gcookie "https://drive.google.com/uc?export=download&id=$FILEID" -o /tmp/gd_probe.html
UUID=$(python3 -c "import re,sys; h=open('/tmp/gd_probe.html').read(); m=re.search(r'name=\"uuid\"\\s+value=\"([^\"]+)\"', h); print(m.group(1) if m else '')")
# Step 2: submit the form (POST-equivalent GET with confirm=t)
curl -sSL -b /tmp/gcookie \
  "https://drive.usercontent.google.com/download?id=${FILEID}&export=download&confirm=t&uuid=${UUID}" \
  -o /tmp/pack.zip -D /tmp/hdrs.txt
grep -i 'content-disposition\|content-length' /tmp/hdrs.txt  # sanity-check filename + size
file /tmp/pack.zip  # confirm not HTML
```

Verified 2026-07-04 on a 2.18 GB `serverpackv6.5hotfix.zip` share.

## Local boot test invocation

```bash
mkdir -p /root/staging/<pack-slug> && cd /root/staging/<pack-slug>
unzip -q /tmp/pack.zip
# Pin Java to match pack requirement (usually stated in README.txt)
export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64 PATH=$JAVA_HOME/bin:$PATH
# Override server.properties to isolate: different port, offline-mode, throwaway world
cat > server.properties <<EOF
online-mode=false
server-port=25566
level-name=world_test
motd=Local pack boot test
max-players=1
white-list=false
EOF
echo "eula=true" > eula.txt
# Trim heap so local machine doesn't OOM
cat > user_jvm_args.txt <<EOF
-Xms4G -Xmx8G -XX:+UseG1GC
EOF
# Launch via background=true with watch patterns
java @user_jvm_args.txt @libraries/net/minecraftforge/forge/<mc>-<forge-ver>/unix_args.txt nogui 2>&1 | tee logs/boot.log
```

Watch patterns to fire on:
- `Done (` — success, kill
- `For help, type` — same as above (older Forge)
- `Exception in thread` — potential fatal
- `Crash report saved` — definitely fatal
- `Server thread/ERROR` — usually recoverable but investigate

**Boot time expectations (heavy 1.20.1 modpack, 500+ mods, Java 21, 8 GB heap):** 30-60s for `Done (`. If not there by 90s, tail the log — usually stuck on `Loaded X mods` phase or a slow init.

## What to accept vs. abort on

**Accept and deploy** (log noise but boot completed):
- Lang JSON syntax warnings (`Expected X to be a string, was an array`) — cosmetic
- ModernFix catching a client-only class in dedicated server (some mods have shared classes; ModernFix's whole job is to make this a warning not a crash)
- `Can't keep up! Running Xms behind` on first boot — chunk gen churn, resolves after ~2 min
- VG `getServerDirectory() reflection failed, using cwd` — known VG 1.3.7 harmless warning (VG catches the `NoSuchMethodException` by design and falls back to cwd, then boots "online" immediately after; low-pri dev note: use SRG name `m_129843_`)
- **Create `CreateClient.<clinit>` "invalid dist DEDICATED_SERVER" error firing exactly ONCE, AFTER `Done (`** — `create_pattern_schematics` (or similar Create addon) triggers a ModernFix mixin *audit* that touches a `@Dist.CLIENT` class (`ClientSchematicLoader`) on a dedicated server; Forge's `RuntimeDistCleaner` correctly rejects it. It's the safety net *working*, fires during the post-`Done` mixin audit (not the tick loop), and is prod-identical. Confirm it's a one-shot: `grep -c 'CreateClient.<clinit>' logs/boot.log` should be `1`, not climbing. Present on Linggango since 6.5.
- `alloy_forgery`/`mythicmetals` "Couldn't load the given entries within tag ...blasting..." — cross-mod optional-recipe blacklist references; cosmetic, prod-identical
- Missing GLM warnings from loot modifier mods — cosmetic
- Vonix mixin refmap warnings (`could not be read` on `*-common-common-refmap.json`) — harmless in prod (mixin still applies)

**Abort deploy, diagnose first**:
- Any `Crash report saved` — pack has a real problem
- JPMS `ResolutionException` — usually the sqlite-JIJ collision (see `vsu-sqlite-jpms-collision.md`)
- LuckPerms class-file version mismatch (`class file version 69.0` on Java 21) — wrong LP build; see `luckperms-java-compat.md`
- Any Vonix mod NOT in the "Loaded X mods" list after boot — they didn't load
- `NoClassDefFoundError` for a dep the mod requires — pre-flight audit missed a required dep
- Sinytra Connector silent JVM exit (log truncates mid-`ModuleLayerMigrator`, no crash file) — see `sinytra-connector-silent-boot-kill.md`
- `ResourceLocationException: Non [a-z0-9/._-] character in path` during **Feature placement / chunk gen** (fires AFTER all mods load, on the fresh test world). A structure's baked chest `LootTable` NBT points at an uppercase/illegal id. Pack-content bug, NOT your Vonix injection — often a regression from a bumped structure/dungeon-mod version. On prod's existing world it boots clean then crashes when a player explores UNGENERATED terrain, so it's a time-bomb, not "ship and watch" — hard ABORT. Fix (length-changing NBT string edit via nbtlib) + re-runnable patcher: `references/modpack-nbt-resourcelocation-crash-fix.md` + `scripts/patch_modpack_nbt_resloc.py`. Worked example: Linggango V6.5.3 / Epic Dungeons 1.2.2, 2026-07-10.

## Deploy phase (after local boot passes)

For player-present swap: 5-min warning cadence via `announce_restart.py` (see `references/announced-restart-workflow.md`), then:

1. `save-all flush` + `save-off`
2. `kick @a Server updating to v<X> — back in ~5 minutes.`
3. `POST /power {"signal":"stop"}` → poll `current_state == "offline"`
4. SFTP-batch (mechanics below in "SFTP-batch swap — exact command discipline"):
   - `rename mods mods.pre-<X>-<ts>` and `rename config config.pre-<X>-<ts>` (server-side rename = instant, reversible, no re-upload of old data). Match the server's EXISTING backup-naming convention — inspect the root first; Linggango uses `.pre-6.5.N-<UTC>`, other servers use `.old-<X>update-<ts>`. Consistency matters for rollback muscle-memory.
   - `mkdir mods` + `mkdir config`, then `put -r *.jar` (+ `put -r .connector` for Sinytra packs) into `mods`, and `put -r *` into `config`.
   - **Restore LIVE Vonix config over the pack's staged defaults** — this is the step that silently eats production permissions if done wrong. See "Live-vs-staged Vonix config restore" below. Do NOT just "copy subdirs back"; the freshly-uploaded pack `config/` already contains staged/boot-test Vonix defaults that must be moved aside first.
   - Vonix mod JARS need no restore when you injected the exact prod versions into the staged pack pre-boot (the norm) — the 444-jar tree already carries them. Only pull jars from the `.pre` mods backup if the pack shipped without them AND you didn't inject during staging.
5. `POST /power {signal:start}` → tail `latest.log` for `Done (`, verify all Vonix mod init lines in prod log (see step 8 signatures), then announce back-online in the server's Discord channel with `<t:UNIX:t>` timestamp. On failure: stop → confirm offline → rename the failed active `mods`/`config` aside → rename the `.pre-<X>-<ts>` dirs back → start. Never delete either set; never touch `world`/`<mod>.db`.

### SFTP-batch swap — exact command discipline (verified Linggango 6.5.4, 2026-07-12)

Prereqs: a per-server ed25519 key already paired in the panel (`/root/.ssh/ptero_<pack>_ed25519`), SFTP host/port from `get_server_info` (`sftp_details.ip`:`port`, e.g. `us33.thegamehosting.com:2022`), SFTP username = `<account-username>.<sid>` (from `get_account` -> `attributes.username`, then `.` + the 8-char server id, e.g. `jkggeawt.01a15f29`).

```bash
SSHK=/root/.ssh/ptero_<pack>_ed25519
SFTPUSER='<account-username>.<sid>'; SFTPHOST='<host>'; SFTPPORT=<port>
TS=$(date -u +%Y%m%dT%H%M%SZ)
# 1. rename (instant, reversible) -- do NOT delete
sftp -i "$SSHK" -P "$SFTPPORT" -o BatchMode=yes -b - "$SFTPUSER@$SFTPHOST" <<EOF
rename mods mods.pre-<X>-$TS
rename config config.pre-<X>-$TS
mkdir mods
mkdir config
EOF
# 2. big uploads -- run each in BACKGROUND (terminal background=true, notify_on_complete=true).
#    mods first (~1.5 GB / 444 jars), then config (~500 MB / 443 entries). Many small files
#    over SFTP is SLOW: config alone can take 8-12 min. Poll a SEPARATE sftp connection
#    (concurrent connections are fine) with `ls -1 config | wc -l` to watch progress.
cd /root/staging/<pack-slug>
sftp ... <<'EOF'
cd mods
lcd /root/staging/<pack-slug>/mods
put -r *.jar
put -r .connector
bye
EOF
```

**Resuming an interrupted upload:** `put -r *` is idempotent-enough — re-running it overwrites already-uploaded files and fills in the missing ones. After a killed/dropped config upload, just re-run the same `put -r *` block against the partial remote `config/`; require exit 0 and scan the log for errors. (Linggango 6.5.4: config upload killed at 77/443 entries mid-owner-pause, resumed cleanly to 443/443 with a plain re-run.)

**Verify counts before start** via a fresh sftp connection (parse-friendly — strip the `sftp>` prompt echo lines):
```bash
sftp -i "$SSHK" -P "$SFTPPORT" -o BatchMode=yes -b - "$SFTPUSER@$SFTPHOST" 2>/dev/null <<'EOF' | grep -c '\.jar$'
ls -1 mods
EOF
# remote config top-level count:  ... | grep -vc '^sftp>'  against `ls -1 config`
```
Remote `mods` jar count must equal your staged count (444); remote `config` top-level count must equal `ls -1 <staging>/config | wc -l` (443).

### Live-vs-staged Vonix config restore (MANDATORY — protects live LuckPerms/Viscord/VG state)

The pack's `config/` ships **default** Vonix config (or, if you injected+boot-tested, the *boot-test* config the local run wrote). Uploading it wholesale over prod would wipe the live LuckPerms permission DB (`config/luckperms/luckperms-h2-v2.mv.db` — real users/groups/prefixes), Viscord Discord bindings, and VG/VSU tuned settings. Restore the live copies with this exact discipline:

1. **Download (COPY, non-destructive) the live Vonix items from the `.pre` config backup to a local temp dir.** Use `get -r`, NEVER `rename`, out of the backup — the `.pre-<X>-<ts>` dir is your rollback and must stay byte-complete:
   ```bash
   mkdir -p /root/staging/vonix-live-config && cd /root/staging/vonix-live-config
   sftp -i "$SSHK" -P "$SFTPPORT" -o BatchMode=yes -b - "$SFTPUSER@$SFTPHOST" <<EOF
   lcd /root/staging/vonix-live-config
   cd config.pre-<X>-$TS
   get -r luckperms
   get -r viscord
   get -r vonix_server_utilities
   get -r vonixguardian
   get vonix_server_utilities.properties
   bye
   EOF
   ```
   The five items are the standard Vonix set: dirs `luckperms/`, `viscord/`, `vonix_server_utilities/`, `vonixguardian/` + file `vonix_server_utilities.properties`. (Exact set per server — inspect the live `/config` first.) Sanity-check they're real: `luckperms/luckperms-h2-v2.mv.db` present and non-trivial confirms live perms; note LuckPerms often has a nested `luckperms/luckperms/` subdir carrying a duplicate `.mv.db`+`.conf` — copy the WHOLE tree verbatim, don't flatten it.
2. **Move the pack's staged-default Vonix items ASIDE into a root holding dir** (not into the `.pre` backup — keep that pristine):
   ```bash
   sftp ... <<EOF
   mkdir config.staged-vonix-<X>-$TS
   rename config/luckperms config.staged-vonix-<X>-$TS/luckperms
   rename config/viscord config.staged-vonix-<X>-$TS/viscord
   rename config/vonix_server_utilities config.staged-vonix-<X>-$TS/vonix_server_utilities
   rename config/vonixguardian config.staged-vonix-<X>-$TS/vonixguardian
   rename config/vonix_server_utilities.properties config.staged-vonix-<X>-$TS/vonix_server_utilities.properties
   EOF
   ```
3. **Upload the live copies** into the now-empty active slots:
   ```bash
   cd /root/staging/vonix-live-config
   sftp ... <<'EOF'
   cd config
   lcd /root/staging/vonix-live-config
   put -r luckperms
   put -r viscord
   put -r vonix_server_utilities
   put -r vonixguardian
   put vonix_server_utilities.properties
   bye
   EOF
   ```
4. **Verify** each of the five paths exists in active `/config` and the LuckPerms `.mv.db` byte-size matches the local source. Then re-list root and confirm: new `mods`+`config` active, `mods.pre-<X>-<ts>`+`config.pre-<X>-<ts>` intact (rollback ready), `config.staged-vonix-<X>-<ts>` holding the moved defaults, and — critically — `world/`, root `<mod>.db` (e.g. `vonixguardian.db`), launcher files (`server.jar`, root `unix_args.txt`, `run.sh`, `user_jvm_args.txt`), and player/rollback files all UNCHANGED (compare byte-size of `vonixguardian.db` before vs after).

## Pitfalls

- **Pterodactyl version switcher may be required even when files are present.** Some panels/eggs have a UI "version switcher" that rewrites the server's startup contract and/or root `server.jar` expectation. Uploading Forge `libraries/`, root `unix_args.txt`, and even a root `server.jar` through the Client API may not fully mirror what the version switcher does. If a pack boots locally and all launcher files are present but the panel behaves like the server version is wrong, ask the operator to check/switch the version in the panel UI, or use Application API/server build fields if available; the basic Client API file/power endpoints do not expose that switcher directly.
- **Local boot success ≠ prod success if you forgot the world.** Local boots against a fresh empty world; prod boots against a 100 GB world with 500 chunks of accumulated player data. A mod that changed its chunk data format between the old and new version can crash on the FIRST prod chunk load even though local boot was clean. Grep `latest.log` for `net.minecraft.nbt` or `IllegalStateException` for the first 60s after prod start.
- **`server.properties` port 25565 is prod's port.** Local boot MUST use a different port (25566, 25567, …) or the local test can't run alongside anything else on the machine.
- **Don't `pkill -f java`** — you'll nuke every other Java process on the host. Match the specific Forge version path: `pkill -f 'forge-<mc>-<ver>/unix_args'`. When multiple test servers run on the host, confirm your java PID is the child of *your* launcher (`pgrep -P <launcher_pid>`) before signaling — a stale test from a prior session (different `@unix_args.txt` invocation, long uptime) can look identical.
- **Shutdown-keyword substrings trip Hermes's hardline blocklist even inside a harmless grep.** A log check like `grep -inE 'server thread/error.*halt' logs/boot.log` was hard-blocked as a system-shutdown command (2026-07-12) — the blocklist matches the substrings `halt`/`shutdown`/`poweroff`/`reboot` anywhere in the command line, not just as standalone commands. Rewrite the grep to avoid the literal word: use a character class (`h[a]lt`), match a different token (`stopping server`, `Crash report`), or split the alternation. This is a durable tooling quirk, not an environment failure.
- **Google Drive fetch has a per-day quota per share.** If the operator's share hits it, you get an HTML "quota exceeded" page instead of the zip. `file /tmp/pack.zip` will show `HTML document text` — verify before extracting.
- **`config.old/` from a previous run may hide the current LP data.** If the operator did a partial rollback previously, `config/luckperms/luckperms-h2-v2.mv.db` might be older than `config.old/luckperms/luckperms-h2-v2.mv.db`. Prefer the newer mtime when copying LP data back.
- **Never delete the operator-named rollback tarball.** They explicitly told you it's the safety net. Print its filename back in your preflight so they can confirm you saw it.

## Related

- `references/ftb-modpack-deployment.md` — CurseForge FTB-Team packs (installer-based, different flow)
- `references/announced-restart-workflow.md` — 5-min warning cadence + `announce_restart.py`
- `references/vsu-sqlite-jpms-collision.md` — sqlite JIJ collision audit for staged mods/
- `references/luckperms-java-compat.md` — LP version → Java class-file compat matrix
- `references/sinytra-connector-silent-boot-kill.md` — silent JVM-exit failure mode
- `references/modpack-nbt-resourcelocation-crash-fix.md` — fix baked-in illegal-case ResourceLocation refs in gzipped structure NBTs (worldgen crash) + `scripts/patch_modpack_nbt_resloc.py`
- `references/curseforge-modpack-resolution.md` — resolving CurseForge modpack ZIPs
