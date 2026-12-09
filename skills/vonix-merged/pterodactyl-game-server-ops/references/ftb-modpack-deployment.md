# FTB Modpack Deployment (Architect's Exodus, Skies, Inferno, Stone Block, etc.)

Canonical recipe for provisioning an FTB-Team modpack on a Pterodactyl game server: download the bootstrap, run the FTB Server Installer, inject the Vonix 4-mod set, parity-boot, SFTP-deploy to prod, and update on each new pack version.

**Replaces:** the old `vonix/ftb-modpack-deployment` skill (absorbed 2026-06-30) and the older `ftb-modpack-server-installer.md` reference (merged here).

## When this fires

- User says "download and install the FTB <pack-name> server pack for server id <8-hex>".
- A CurseForge URL for an FTB pack server-files release: `https://www.curseforge.com/minecraft/modpacks/ftb-<slug>/files/<file_id>`.
- "Update the FTB pack on <server>" — pack just bumped from x.y to x.y+1.
- Any modpack where the CurseForge server-files ZIP contains only `install.sh` + `install.bat` + `README.md` (i.e. ~2-4 KB — that's the FTB installer-bootstrap shape, not a real server zip).

## Architecture overview

FTB's distribution is a two-stage chain:

```
CurseForge server-files ZIP (2-4 KB)
  └─ install.sh / install.bat
      └─ curls the FTB Server Installer binary from
         github.com/FTBTeam/FTB-Server-Installer/releases/latest
          └─ binary takes -pack <ID> -version <VERSION_ID> -auto -accept-eula
              └─ downloads the actual ~1-2 GB of mods + Forge installer + configs
                  └─ runs the Forge installer
                      └─ result: a self-contained Forge server directory ready to boot
```

**Critical:** the CurseForge file IDs (e.g. 8342859) and the FTB pack/version IDs (e.g. pack 127, version 100396) are unrelated. The `install.sh` hardcodes the FTB IDs; you must read them from the script after extracting the bootstrap ZIP, or pull them out programmatically.

## Step 1 — Resolve the CurseForge URL → bootstrap

```bash
# Given a CurseForge URL like
#   https://www.curseforge.com/minecraft/modpacks/ftb-presents-architects-exodus/files/8342859
CF_FILE_ID=8342859
SLUG=ftb-presents-architects-exodus

# 1. Find the modpack (mod) id from the slug
curl -fsSL -A 'Mozilla/5.0' \
  "https://api.curse.tools/v1/cf/mods/search?gameId=432&slug=${SLUG}" \
  -o /tmp/srch.json
CF_MOD_ID=$(python3 -c "import json; print(json.load(open('/tmp/srch.json'))['data'][0]['id'])")

# 2. Get the file metadata + downloadUrl
curl -fsSL -A 'Mozilla/5.0' \
  "https://api.curse.tools/v1/cf/mods/${CF_MOD_ID}/files/${CF_FILE_ID}" \
  -o /tmp/file.json
python3 -c "import json; d=json.load(open('/tmp/file.json'))['data']; print(d['fileName'], d['downloadUrl'], d['gameVersions'])"
```

`api.curse.tools` is the no-API-key CurseForge mirror — same response shape as the official CF API. See `references/curseforge-modpack-resolution.md`.

Download + unpack the bootstrap (will be 2-4 KB):

```bash
mkdir -p /root/staging/<pack-slug> && cd /root/staging/<pack-slug>
curl -fsSL -A 'Mozilla/5.0' -o pack.zip "<downloadUrl>"
unzip -o pack.zip   # extracts install.sh, install.bat, README.md
```

## Step 2 — Run the FTB Server Installer (non-interactive)

Don't run `install.sh` directly — it picks the local OS/arch interactively. Just construct the Linux URL:

```bash
curl -fsSL -A 'Mozilla/5.0' -o ftb-installer \
  "https://github.com/FTBTeam/FTB-Server-Installer/releases/latest/download/ftb-server-linux-amd64"
chmod +x ftb-installer
```

Read the FTB IDs from `install.sh`:

```bash
grep -E '^(pack_id|version_id)=' install.sh
# pack_id="127"
# version_id="100396"
```

Run the installer:

```bash
./ftb-installer \
  -auto \
  -force \
  -accept-eula \
  -no-java \
  -pack <PACK_ID> \
  -version <VERSION_ID> \
  -dir server \
  -threads 8
```

Flag semantics:
- `-auto -force` — no prompts, just install.
- `-accept-eula` — pre-accepts Mojang EULA (writes `eula.txt`).
- `-no-java` — **critical on servercheap.** Skip the bundled JRE; we use the Pterodactyl yolk's JDK in prod and system Java for parity testing. Without it the installer drops a JRE into `server/.jdk/` that won't match the prod yolk.
- `-pack` / `-version` — FTB-side IDs from `install.sh`.
- `-dir server` — installs into `./server/`. Keeps the bootstrap separate from the install tree.
- `-threads 8` — parallel mod downloads. 8 is fine on TGH-like links.

Expect 3-8 minutes on a cold install (300+ mod jars + Forge install + asset patching). Watch for `Modpack installed successfully` at the end.

Result tree in `server/`:
```
server/
├── config/             # mod configs
├── defaultconfigs/     # config seeds
├── kubejs/             # KubeJS scripts
├── libraries/          # Forge + JIJ libs
├── mods/               # 200-400 jar files
├── eula.txt
├── run.sh              # Forge launch script
├── server.properties
├── user_jvm_args.txt   # default heap config (edit before prod)
└── .manifest.json      # FTB pack manifest (delete before tar-up — can be 1-3 MB)
```

## Step 3 — Inject the Vonix 4-mod set

Standing Vonix bundle for Forge 1.18.2–1.20.1 servers:

| Mod | Version | Source |
|---|---|---|
| **VonixGuardian** | latest from `Vonix-Network/VonixGuardian` release | `/root/staging/vg-smoketest/<loader>-<mc>/mods/` cached or GH release |
| **Vonix Server Utilities (VSU)** | git HEAD (NOT `RELEASE-X.Y.Z/`) | `/root/DEV/Vonix-Server-Utilities-Architechtury/` build from HEAD |
| **Viscord** | git HEAD (NOT `RELEASE-X.Y.Z/`) | `/root/DEV/Viscord-Architectury/<template>/forge/build/libs/` |
| **LuckPerms (Forge)** | Java-yolk-compat build | `/root/staging/luckperms/` — see `references/luckperms-java-compat.md` |

**Vonix mod source-of-truth rule:** for VSU + Viscord, the `RELEASE-1.2.0/` directories under each repo are STALE snapshots. The actual current version lives at git HEAD + `gradle.properties`. Build fresh before deploy unless a `build/libs/*-<HEAD_VERSION>.jar` already exists. See main SKILL.md → "Sourcing the latest Vonix mod jar" + `forge-mod-maintenance-fork` skill.

Verified Forge 1.20.1 / Java 21 bundle for Architect's Exodus 1.2.0:
- `LuckPerms-Forge-5.4.102.jar` (5.5.x is Java 25 bytecode, won't load on java_21 yolk)
- `vonix_server_utilities-forge-1.5.1.jar` (built from HEAD; JIJ's sqlite-jdbc)
- `viscord-forge-4.2.2.jar` (from `viscord-1.20.1-fabric-forge-template/forge/build/libs/`)
- `vonixguardian-forge-1.20.1-1.0.3.jar` (from GH release)

Build command pattern (Architectury template):

```bash
cd /root/DEV/Vonix-Server-Utilities-Architechtury/vonix_server_utils-<MCVER>-fabric-forge-template
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64 PATH=$JAVA_HOME/bin:$PATH
git log --oneline -3   # confirm HEAD includes any expected fixes
./gradlew --no-daemon :forge:build
# Output: forge/build/libs/vonix_server_utilities-forge-<HEAD_VERSION>.jar
```

## Step 4 — Pre-injection audit (MANDATORY)

```bash
cd /root/staging/<pack-slug>/server/mods

# Confirm architectury is present (VSU + Viscord both require it)
ls architectury-*.jar
# If missing AND the pack doesn't ship it, abort — don't add it manually
# (risks duplicate-mod conflicts with what the pack expects).

# mods.toml MC version + loader range audit for each Vonix jar
for j in LuckPerms-Forge-*.jar viscord-forge-*.jar vonix_server_utilities-*.jar vonixguardian-*.jar; do
  echo "=== $j ==="
  unzip -p "$j" META-INF/mods.toml 2>/dev/null | grep -E 'modId|^version|minecraft|loaderVersion'
done
# All four should declare `minecraft = [<pack-mc>,...)` and `loaderVersion = [<forge>,)`

# sqlite-jdbc collision check — see main SKILL.md "JIJ-vs-shaded sqlite-jdbc collision"
# and references/vsu-sqlite-jpms-collision.md for full diagnosis
for j in *.jar; do
  if unzip -l "$j" 2>/dev/null | grep -qE 'sqlite-jdbc.*\.jar|org/sqlite/jdbc4/'; then
    echo "=== $j brings sqlite ==="
    unzip -l "$j" 2>/dev/null | grep -E 'META-INF/jarjar/sqlite-jdbc|org/sqlite/jdbc4/' | head -2
  fi
done
# WANT: all sqlite providers show "META-INF/jarjar/sqlite-jdbc-X.Y.Z.jar" (JIJ).
# REJECT: any provider shows raw "org/sqlite/jdbc4/..." in the jar root (shaded).
```

## Step 5 — Local parity boot test (MANDATORY)

```bash
cd /root/staging/<pack-slug>/server

cat > user_jvm_args.txt <<'EOF'
-Xmx10G -Xms2G -XX:+UseG1GC -XX:+ParallelRefProcEnabled -XX:MaxGCPauseMillis=200
EOF
cat > server.properties <<'EOF'
server-port=25573
online-mode=false
max-players=2
motd=PARITY-TEST
enable-rcon=false
spawn-protection=0
EOF
echo eula=true > eula.txt

# Java 21 wrapper (FTB's run.sh hardcodes `java`; explicit JAVA_HOME avoids picking up java 17):
cat > run-java21.sh <<'EOF'
#!/usr/bin/env bash
export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
export PATH=$JAVA_HOME/bin:$PATH
cd "$(dirname "$0")"
exec java @user_jvm_args.txt @libraries/net/minecraftforge/forge/<MCVER>-<FORGEVER>/unix_args.txt nogui "$@"
EOF
chmod +x run-java21.sh

# Boot with watch_patterns for fail-fast detection:
# terminal(background=true, watch_patterns=["Done (", "Crash report", "FAILED TO LOAD",
#                                          "Exception in thread \"main\"", "ResolutionException"])
./run-java21.sh 2>&1 | tee boot.log
```

Pass criteria:
- `Done (Ns)! For help, type "help"` reached.
- All 4 Vonix mod IDs appear in mod loading (`luckperms`, `vonix_server_utilities`, `viscord`, `vonixguardian`).
- No `Crash report saved to` or `FAILED TO LOAD`.
- Non-fatal stack traces from VG (e.g. `getServerDirectory() reflection failed, using cwd`) are OK as long as VG reports `VonixGuardian online.` before `Done (`.

Architect's Exodus 1.2.0 + the Vonix-4 boots in ~80 seconds on a cold cache.

## Step 6 — Build the deploy tarball

Wipe local-only runtime artifacts before tar-up:

```bash
cd server
rm -f boot.log forge-*-installer.jar.log .manifest.json
rm -rf logs world DIM-1 DIM1
rm -f vonixguardian.db usercache.json   # SQLite DB + UUID cache from parity boot
cp default-server.properties server.properties   # reset to upstream defaults
```

**Build the tarball as the FIRST step of a discrete shell call** — never chain `rm -rf <runtime> && tar -czf ...` in one command. Hermes' approval gate on `rm` can kill in-progress pipelines (`[CRITICAL] Mass file deletion in a short window`), leaving the tarball half-built or missing.

```bash
cd ..
tar --warning=no-file-changed \
    --exclude='server/shaderpacks' \
    --exclude='server/resourcepacks' \
    --exclude='server/local/cache' \
    -czf <pack-slug>-deploy.tar.gz -C server .
ls -la <pack-slug>-deploy.tar.gz   # typically 1-2 GB
```

## Step 7 — Deploy to Pterodactyl

Pre-flight on the target server:
1. `mcp_pterodactyl_get_server_info <sid>` — confirm `docker_image` is `yolks:java_21` (1.20.1) or `yolks:java_17` (1.18.2-era).
2. `mcp_pterodactyl_get_server_utilization <sid>` — confirm `current_state == "offline"`.
3. `mcp_pterodactyl_list_files <sid> /` — note what's already there. Wipe everything EXCEPT user-specified preserves (e.g. backup tarballs).

Wipe old state:

```python
mcp_pterodactyl_delete_files(server_id=SID, root="/", files=["server.properties", "mods"])
```

### 7a. Upload via SFTP (REQUIRED for modpacks — signed-URL upload caps at 1024MB)

Modpack tarballs are 1-2GB. The panel `/files/upload` signed-URL pattern **rejects anything over 1024MB** with HTTP 400 `"larger than the maximum file upload size of 1024 MB"`. For modpack deploys, skip signed-URL upload entirely and go straight to SFTP — same destination, no size cap.

**Per-server SSH key setup (one-time per server, reusable for every future update):**

```bash
# scripts/generate_sftp_key.sh handles this — invocation:
/root/.hermes/skills/devops/pterodactyl-game-server-ops/scripts/generate_sftp_key.sh \
  <pack-shortname> <sid>
# Outputs:
#   /root/.ssh/ptero_<pack-shortname>_ed25519       (private, mode 600)
#   /root/.ssh/ptero_<pack-shortname>_ed25519.pub   (public, mode 644)
```

Ask the user to paste the `.pub` line into the TGH panel:
- Panel → top-right account icon → SSH Keys → "Add SSH Key" → paste the line.
- Then ask for their **panel username** (the part before `.<sid>` in the SFTP user format).

**The pub key is safe to post in chat** — it's a public key. Only the matching private key (which never leaves the box, mode 600) proves identity. If the user worries about a "leak", reassure: GitHub literally publishes every user's pubkeys at `https://github.com/<user>.keys` by design.

SFTP target shape:
- Host: `<node>.thegamehosting.com` (e.g. `us24.thegamehosting.com`)
- Port: `2022`
- User: `<panel-username>.<sid>` (e.g. `jkggeawt.9d78d4e1`)

Use the deploy script:

```bash
/root/.hermes/skills/devops/pterodactyl-game-server-ops/scripts/sftp_deploy.sh \
  /root/.ssh/ptero_<pack>_ed25519 \
  <panel-user>.<sid> <node>.thegamehosting.com \
  /root/staging/<pack>/deploy.tar.gz /deploy.tar.gz
```

Run via `terminal(background=True, notify_on_complete=True)` — single-stream SFTP for 1-2GB at TGH ingress takes 30s-3min.

**Pitfall:** `ssh -i KEY user@host 'cmd'` fails on Pterodactyl SFTP ("exec request failed on channel 0"). Wings only allows the `sftp` subsystem. Use `sftp` only; for one-off commands, drive them via `echo -e "ls /\nbye" | sftp ...`.

Decompress server-side via panel API (no size cap on this side):

```python
mcp_pterodactyl_decompress_file(server_id=SID, root="/", file="deploy.tar.gz")
mcp_pterodactyl_delete_files(server_id=SID, root="/", files=["deploy.tar.gz"])
```

### 7b. Fallback: signed-URL upload (ONLY for sub-1GB deltas)

For delta uploads under 1024MB (e.g. swapping a single mod jar), the signed-URL pattern still works. See `references/signed-url-upload-pattern.md`. For full-pack deploys it WILL fail and waste a 30s upload finding out — go SFTP.

### 7c. Egg-template `unix_args.txt` placement fix

The `Minecraft Version Changer Forge` egg (`egg_id 51`, used by most TGH Forge servers) invocation template is:

```
java -Xms128M -XX:MaxRAMPercentage=95.0 -Dterminal.jline=false -Dterminal.ansi=true \
  $( [ ! -f unix_args.txt ] && printf %s "-jar server.jar" || printf %s "@unix_args.txt" )
```

The egg looks for `unix_args.txt` **at the server root**. FTB installs put it under the loader library tree:

- Forge packs: `/libraries/net/minecraftforge/forge/<FORGE_VERSION>/unix_args.txt`
- NeoForge packs: `/libraries/net/neoforged/neoforge/<NEOFORGE_VERSION>/unix_args.txt`

**Verified fix (Architect's Exodus 2026-06-30; StoneBlock 4 1.16.0 2026-07-03):** copy the nested file's **full contents** to `/unix_args.txt` — the modulepath inside is already relative to server root, so a flat copy works without rewriting. Do **not** make root `/unix_args.txt` contain only `@libraries/.../unix_args.txt`: Java launcher argfiles are not recursively expanded, so Pterodactyl will exit before Minecraft logging with a pre-launch error.

```python
content = mcp_pterodactyl_read_file(
    server_id=SID,
    file="/libraries/net/neoforged/neoforge/<NEOFORGE_VERSION>/unix_args.txt"  # or minecraftforge/forge/<FORGE_VERSION>
)
# If the egg invocation does not pass nogui separately, append it once.
if "\nnogui" not in content:
    content = content.rstrip("\n") + "\nnogui\n"
mcp_pterodactyl_write_file(server_id=SID, file="/unix_args.txt", content=content)
```

`user_jvm_args.txt` carries heap/GC. For a 16GB Pterodactyl allocation, this is the verified-working Vonix config (Architects 2026-06-30):

```
-Xmx14G -Xms2G -XX:+UseG1GC -XX:+ParallelRefProcEnabled -XX:MaxGCPauseMillis=200 \
-XX:+UnlockExperimentalVMOptions -XX:+AlwaysPreTouch -XX:G1HeapRegionSize=32M \
-Dfml.queryResult=confirm
```

The egg prepends `-Xms128M -XX:MaxRAMPercentage=95.0` ahead of these — explicit `-Xmx` wins.

### 7d. Final verification before `start`

```python
mcp_pterodactyl_list_files(server_id=SID, directory="/mods")
# Confirm 4 Vonix jars present + architectury + ~330 total jars

mcp_pterodactyl_list_files(server_id=SID, directory="/")
# Confirm: config/, defaultconfigs/, kubejs/, libraries/, mods/, eula.txt, run.sh, server.properties, unix_args.txt
```

Then `mcp_pterodactyl_send_power_action(server_id=SID, action="start")` and watch via console websocket for `Done (`.

## Step 8 — Pack update workflow (recurring)

FTB pushes new pack versions periodically (Architects went 1.0 → 1.1 → 1.2 etc.). The update procedure:

1. **Get the new file ID** from the new CurseForge URL. Resolve via `api.curse.tools` same way as Step 1.
2. **Read the new pack/version IDs** from the new `install.sh` (FTB increments `version_id`; `pack_id` stays constant for the pack's lifetime).
3. **Manage VPS staging storage before install.** Full FTB staging trees + tarballs are multi-GB. Before making another full copy, run `df -h / /root` and `du -sh /root/staging/* 2>/dev/null | sort -h`. Preferred approaches:
   - If the previous staging tree is only a disposable parity/deploy artifact and production has a panel backup/rollback path, **delete or archive the old staging tree first** to reclaim space.
   - If you need old-vs-new mod diff, preserve a tiny manifest instead of the whole old tree: `find old/server/mods -maxdepth 1 -type f -printf '%f\n' | sort > old-mods.txt`, plus any relevant `manifest.json`/Forge version notes, then remove the old tree.
   - If disk is tight, stage into a single reusable work dir by clearing pack-managed subdirs (`server/mods`, `server/libraries`, `server/config`, `server/defaultconfigs`, `server/kubejs`) before running the installer, while keeping saved manifests/logs outside the tree. Do **not** carry old pack files into the new staged server.
4. **Stage the new pack into a clean tree or cleaned reusable tree** (e.g. `/root/staging/<pack-slug>-<new-version>/` or `/root/staging/<pack-slug>-work/`). The invariant is clean contents, not infinite historical copies.
5. **Diff the mod sets** using saved manifests when available:
   ```bash
   find /root/staging/<pack-slug>-new/server/mods -maxdepth 1 -type f -printf '%f\n' | sort > new-mods.txt
   diff old-mods.txt new-mods.txt
   ```
   Note removed mods (`<`) and added mods (`>`). Audit each added mod's `mods.toml` for new required deps.
5. **Re-inject the custom Vonix set with update policy.** Update custom Vonix-installed mods (VSU, Viscord, VonixGuardian) to the latest compatible 1.20.1 Forge builds before parity boot. **LuckPerms is the exception:** reuse the prior known-good LuckPerms jar for this server unless the user explicitly asks to change it, because newer LP builds have repeatedly introduced Java/yolk compatibility issues.
6. **Parity boot test the new pack** before touching prod.
7. **Announce maintenance window** via `references/announced-restart-workflow.md` — pack updates are typically 5-15 min of downtime + a player chunk re-cache.
8. **Deploy:** Pterodactyl backup the world first (`mcp_pterodactyl_create_backup` with `ignored="mods\nconfig\nkubejs\nlibraries\ndefaultconfigs"` to skip the parts you're replacing), then wipe + upload + extract the new pack tarball + start.
9. **Post-boot smoke test:** confirm the 4 Vonix mods initialize, the player count is reachable, FTB Ranks loaded, FTB Quests reloaded the existing quest progress.

**Don't `rm -rf` the world dir on a pack update.** FTB Quests stores chapter completion in `world/data/ftbquests/`; chunk claims live in `world/ftbchunks/`. Preserve the world tree unless the user explicitly authorizes a wipe.

## Pitfalls

- **The CurseForge "server zip" is NOT the actual server pack.** It's a 2-4 KB installer bootstrap. The real ~1-2 GB pack comes from FTB's own CDN via the installer binary. If you extract `pack.zip` and find a `mods/` directory, you're looking at a *client* zip — wrong file.
- **`pack_id` and `version_id` from `install.sh` are FTB-internal IDs, completely different from the CurseForge file ID.** Don't try to use the CF file ID with the FTB installer.
- **The FTB installer downloads its own JDK by default.** Always pass `-no-java` to skip it; we use the Pterodactyl yolk's JDK in prod and system Java for parity testing.
- **VSU + Viscord `architectury` dependency**: if the pack doesn't ship architectury, both fail to load. Most FTB Forge packs DO ship it, but verify with `ls server/mods/ | grep -i architectury` before declaring the Vonix set deployable.
- **Reading `RELEASE-X.Y.Z/` directories as "latest" for VSU/Viscord.** They are stale. Build from HEAD. See `forge-mod-maintenance-fork` for the JPMS-collision worked example.
- **VSU pre-1.5.1 SHADED sqlite-jdbc at jar root** (not JIJ'd) and crashes with VG's properly-JIJ'd sqlite. Fatal `Exception in thread "main" java.lang.module.ResolutionException: Modules org.xerial.sqlitejdbc and vonix_server_utilities export package org.sqlite.jdbc4 to module ftbranks` at boot. **Always build VSU from HEAD (≥1.5.1) — never deploy the `RELEASE-1.2.0/` snapshot.** See `references/vsu-sqlite-jpms-collision.md` for the failure transcript + fix verification.
- **Forge/NeoForge `unix_args.txt` path mismatch with Pterodactyl egg 51.** Egg looks for `/unix_args.txt`; FTB installs put it at `/libraries/net/minecraftforge/forge/<FORGE>/unix_args.txt` or `/libraries/net/neoforged/neoforge/<NEOFORGE>/unix_args.txt`. Copy the nested file's full contents to root before first start. Inner content uses paths relative to server root → flat copy works without rewriting. **Do not use a one-line nested `@libraries/.../unix_args.txt` pointer**; Java argfiles do not recursively expand and the server exits before writing a Minecraft crash/log.
- **Panel `/files/upload` HTTP 400 above 1024MB.** ALL modpack deploys must go via SFTP. Symptom: `{"error":"File <name>.tar.gz is larger than the maximum file upload size of 1024 MB."}`. Pivot to SFTP, do NOT try to chunk the tarball.
- **`ssh -i KEY user@host 'cmd'` fails on Pterodactyl SFTP** ("exec request failed on channel 0"). Wings only allows the `sftp` subsystem.
- **`.manifest.json` can be 1-3 MB** — full pack manifest. Doesn't break boot but bloats the deploy tar. Delete before tar-up.
- **VG 1.0.3 emits a `getServerDirectory() reflection failed, using cwd` WARN on Forge 1.20.1** — graceful fallback, NOT fatal. Don't waste cycles investigating this on every deploy.
- **Pack-internal advancement load ERRORs** (e.g. `Couldn't load advancement animus:sanguine_scroll`) are noise from the pack's own JSONs referencing functions that don't resolve at load. Same noise appears on every vanilla install of the pack. Confirm by checking the local parity boot has the same lines.
- **Don't deploy without parity test**, even when the Vonix mod set is identical to a known-good prod server. FTB packs ship Sinytra-Connector-like compat layers and KubeJS scripts that can interact with Vonix mod hooks unexpectedly. See `references/sinytra-connector-silent-boot-kill.md`.
- **Tarball survival across mid-flight approval interruptions.** Build the tarball as a discrete shell call — never chain cleanup + tar in one pipeline. Verify the tarball exists with `ls -la` before SFTP upload.
- **Bash backgrounding (`&`, `nohup`, `disown`) is rejected by Hermes' foreground guard.** For uploads use `terminal(background=True, notify_on_complete=True)`.

## Worked example: FTB Architect's Exodus 1.2.0 → server 9d78d4e1 (2026-06-30)

- CurseForge URL: `https://www.curseforge.com/minecraft/modpacks/ftb-presents-architects-exodus/files/8342859`
- Resolved: file `ftb-presents-architects-exodus-1.2.0-server.zip`, MC 1.20.1 Forge
- FTB IDs from `install.sh`: `pack_id=127`, `version_id=100396`
- Forge version: `1.20.1-47.4.20`
- Pack mods: 326 jars; with Vonix-4: 330 jars
- Java: `yolks:java_21` (16 GB RAM allocation, internal port 25605)
- Vonix-4 set: LP-Forge-5.4.102, VSU-forge-1.5.1 (built from HEAD), Viscord-forge-4.2.2, VG-forge-1.20.1-1.0.3
- First boot of the Vonix-4 set crashed on JPMS sqlite collision (VSU 1.2.0 shaded sqlite vs VG 1.0.3 JIJ'd sqlite); fix was building VSU 1.5.1 from HEAD which uses JIJ properly.
- Parity boot time: 82.6s (clean `Done (82.597s)!`).
- **Tarball (1.2GB) blew past `/files/upload` 1024MB cap → had to pivot to SFTP mid-deploy.** Generated `/root/.ssh/ptero_ftb_architects_ed25519`, user pasted `.pub` into TGH panel, user `jkggeawt.9d78d4e1@us24.thegamehosting.com:2022`. Single-stream SFTP put completed in ~80s; `decompress_file` extracted server-side cleanly.
- Prod boot time: **26.5s** (warm cache, faster I/O than local parity).
- All 4 Vonix mods confirmed: VG `online`, LP `Successfully initialized permission handler`, Viscord `init() completed!`, VSU loaded with no JPMS crash.
- Total time from CurseForge URL → live prod: ~70min including iteration on VSU build, the failed signed-URL upload, and SFTP key setup.

This is the canonical SFTP-pivot worked example.

## Related references

- `references/vsu-sqlite-jpms-collision.md` — full failure-mode writeup for VSU < 1.5.1 shaded sqlite vs VG JIJ sqlite. Reproduction transcript, fix verification, surgical strip-jar workaround, and the general "JIJ wins over shading" rule.
- `references/signed-url-upload-pattern.md` — the sub-1GB signed-URL upload script. **Not for modpack tarballs** — kept for delta uploads (e.g. swapping a single mod jar).
- `references/curseforge-modpack-resolution.md` — resolving CurseForge URLs via api.curse.tools.
- `references/announced-restart-workflow.md` — maintenance-window cadence for pack-update deploys.
- `references/luckperms-java-compat.md` — LP version → Java yolk compatibility.
- `references/sinytra-connector-silent-boot-kill.md` — silent JVM-exit boot kill on Sinytra-using packs.
- `references/ftbae-architects-exodus-update-runbook.md` — FTBAE-specific update manifest: custom-mod update policy, LuckPerms reuse exception, replace/merge/preserve paths, and 1.3.0 staging facts.
- `scripts/generate_sftp_key.sh` — per-server Ed25519 keypair + `.pub` line + test command.
- `scripts/sftp_deploy.sh` — sanity-test SFTP reachability then put the tarball.
