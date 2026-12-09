---
name: minecraft-modpack-server
description: Host modded Minecraft servers (CurseForge, Modrinth).
license: MIT
author: Oro / Vonix
version: 1.0.0
category: gaming
tags:
  - minecraft
  - gaming
  - server
  - neoforge
  - forge
  - modpack
---

<!-- provenance: hermes-oro:gaming/minecraft-modpack-server sha256:44040ced3683efa6; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Minecraft Modpack Server Setup

## When to use
- User wants to set up a modded Minecraft server from a server pack zip
- User needs help with NeoForge/Forge server configuration
- User asks about Minecraft server performance tuning or backups

## Gather User Preferences First
Before starting setup, ask the user for:
- **Server name / MOTD** — what should it say in the server list?
- **Seed** — specific seed or random?
- **Difficulty** — peaceful / easy / normal / hard?
- **Gamemode** — survival / creative / adventure?
- **Online mode** — true (Mojang auth, legit accounts) or false (LAN/cracked friendly)?
- **Player count** — how many players expected? (affects RAM & view distance tuning)
- **RAM allocation** — or let agent decide based on mod count & available RAM?
- **View distance / simulation distance** — or let agent pick based on player count & hardware?
- **PvP** — on or off?
- **Whitelist** — open server or whitelist only?
- **Backups** — want automated backups? How often?

Use sensible defaults if the user doesn't care, but always ask before generating the config.

## Steps

### 0. Check the upstream baseline before writing a compatibility patch

For an update, crash fix, or companion mod, resolve the newest upstream file for the exact Minecraft/loader cell before changing code. Query the live platform metadata or official release page, obtain the authoritative filename and file ID, download that exact JAR, and record `sha256sum`; never infer a CDN path from a display name.

Read the upstream changelog for the affected behavior. If the issue is class-level or bytecode-sensitive, extract the relevant classes from the current and candidate JARs and compare them with `javap -p -c` plus `diff -u`. A changelog claim plus a code-path change is enough to prefer an upgrade test over a redundant compatibility patch; it is not symptom closure until the exact candidate runs on the real server path. Report separately: upstream fix verified, upgrade test result, and any remaining reproduction gap.

### 1. Download & Inspect the Pack
```bash
mkdir -p ~/minecraft-server
cd ~/minecraft-server
wget -O serverpack.zip "<URL>"
unzip -o serverpack.zip -d server
ls server/
```
Look for: `startserver.sh`, installer jar (neoforge/forge), `user_jvm_args.txt`, `mods/` folder.
Check the script to determine: mod loader type, version, and required Java version.

**Derive the CDN URL, never build it from the listing's display name.** CurseForge shows
`Integrated Boogaloo-1.1.4.zip` but the CDN path drops spaces for hyphens
(`mediafilez.forgecdn.net/files/<id/1000>/<id%1000>/Integrated-Boogaloo-1.1.4.zip`). A
space or `+` in place of the hyphen returns a 111-byte XML `AccessDenied` with HTTP 403,
which reads exactly like a deleted file. Get the authoritative name first:

```bash
curl -sS -A "Mozilla/5.0" "https://www.curseforge.com/api/v1/mods/<projectId>/files/<fileId>" \
  | python3 -c "import json,sys; d=json.load(sys.stdin)['data']; print(d['fileName'], d['fileLength'])"
```

That website endpoint answers unauthenticated and also states `hasServerPack` /
`serverPackFileId`. Then `curl -r 0-200` the candidate URL and require **206** before
starting the full download — a whole-pack download is 800 MB+, so fail on the first byte
rather than at the end.

### 2. Install Java
- Minecraft 1.21+ → Java 21: `sudo apt install openjdk-21-jre-headless`
- Minecraft 1.18-1.20 → Java 17: `sudo apt install openjdk-17-jre-headless`
- Minecraft 1.16 and below → Java 8: `sudo apt install openjdk-8-jre-headless`
- Verify: `java -version`

### 3. Install the Mod Loader
Most server packs include an install script. Use the INSTALL_ONLY env var to install without launching:
```bash
cd ~/minecraft-server/server
ATM10_INSTALL_ONLY=true bash startserver.sh
# Or for generic Forge packs:
# java -jar forge-*-installer.jar --installServer
```
This downloads libraries, patches the server jar, etc.

### 4. Accept EULA
```bash
echo "eula=true" > ~/minecraft-server/server/eula.txt
```

### 5. Configure server.properties
Key settings for modded/LAN:
```properties
motd=\u00a7b\u00a7lServer Name \u00a7r\u00a78| \u00a7aModpack Name
server-port=25565
online-mode=true          # false for LAN without Mojang auth
enforce-secure-profile=true  # match online-mode
difficulty=hard            # most modpacks balance around hard
allow-flight=true          # REQUIRED for modded (flying mounts/items)
spawn-protection=0         # let everyone build at spawn
max-tick-time=180000       # modded needs longer tick timeout
enable-command-block=true
```

Performance settings (scale to hardware):
```properties
# 2 players, beefy machine:
view-distance=16
simulation-distance=10

# 4-6 players, moderate machine:
view-distance=10
simulation-distance=6

# 8+ players or weaker hardware:
view-distance=8
simulation-distance=4
```

### 6. Tune JVM Args (user_jvm_args.txt)
Scale RAM to player count and mod count. Rule of thumb for modded:
- 100-200 mods: 6-12GB
- 200-350+ mods: 12-24GB
- Leave at least 8GB free for the OS/other tasks

```
-Xms12G
-Xmx24G
-XX:+UseG1GC
-XX:+ParallelRefProcEnabled
-XX:MaxGCPauseMillis=200
-XX:+UnlockExperimentalVMOptions
-XX:+DisableExplicitGC
-XX:+AlwaysPreTouch
-XX:G1NewSizePercent=30
-XX:G1MaxNewSizePercent=40
-XX:G1HeapRegionSize=8M
-XX:G1ReservePercent=20
-XX:G1HeapWastePercent=5
-XX:G1MixedGCCountTarget=4
-XX:InitiatingHeapOccupancyPercent=15
-XX:G1MixedGCLiveThresholdPercent=90
-XX:G1RSetUpdatingPauseTimePercent=5
-XX:SurvivorRatio=32
-XX:+PerfDisableSharedMem
-XX:MaxTenuringThreshold=1
```

### 7. Open Firewall
```bash
sudo ufw allow 25565/tcp comment "Minecraft Server"
```
Check with: `sudo ufw status | grep 25565`

### 8. Create Launch Script
```bash
cat > ~/start-minecraft.sh << 'EOF'
#!/bin/bash
cd ~/minecraft-server/server
java @user_jvm_args.txt @libraries/net/neoforged/neoforge/<VERSION>/unix_args.txt nogui
EOF
chmod +x ~/start-minecraft.sh
```
Note: For Forge (not NeoForge), the args file path differs. Check `startserver.sh` for the exact path.

### 9. Set Up Automated Backups
Create backup script:
```bash
cat > ~/minecraft-server/backup.sh << 'SCRIPT'
#!/bin/bash
SERVER_DIR="$HOME/minecraft-server/server"
BACKUP_DIR="$HOME/minecraft-server/backups"
WORLD_DIR="$SERVER_DIR/world"
MAX_BACKUPS=24
mkdir -p "$BACKUP_DIR"
[ ! -d "$WORLD_DIR" ] && echo "[BACKUP] No world folder" && exit 0
TIMESTAMP=$(date +%Y-%m-%d_%H-%M-%S)
BACKUP_FILE="$BACKUP_DIR/world_${TIMESTAMP}.tar.gz"
echo "[BACKUP] Starting at $(date)"
tar -czf "$BACKUP_FILE" -C "$SERVER_DIR" world
SIZE=$(du -h "$BACKUP_FILE" | cut -f1)
echo "[BACKUP] Saved: $BACKUP_FILE ($SIZE)"
BACKUP_COUNT=$(ls -1t "$BACKUP_DIR"/world_*.tar.gz 2>/dev/null | wc -l)
if [ "$BACKUP_COUNT" -gt "$MAX_BACKUPS" ]; then
    REMOVE=$((BACKUP_COUNT - MAX_BACKUPS))
    ls -1t "$BACKUP_DIR"/world_*.tar.gz | tail -n "$REMOVE" | xargs rm -f
    echo "[BACKUP] Pruned $REMOVE old backup(s)"
fi
echo "[BACKUP] Done at $(date)"
SCRIPT
chmod +x ~/minecraft-server/backup.sh
```

Add hourly cron:
```bash
(crontab -l 2>/dev/null | grep -v "minecraft/backup.sh"; echo "0 * * * * $HOME/minecraft-server/backup.sh >> $HOME/minecraft-server/backups/backup.log 2>&1") | crontab -
```

## Studying a pack you are not hosting (corpus / wiki / knowledge work)

When the task is "learn this pack and build content from it" rather than "run it",
the pack is a data corpus. Work from the artifacts, never from the listing page.

### Get both halves — the server pack does NOT contain the prose

A server pack carries `mods/`, `config/` and the KubeJS datapack, and **zero player-facing
text**. Every quest title, guide article and UI string lives in the **client** pack's
`overrides/kubejs/assets/<namespace>/lang/en_us.json`, which the server zip omits. Reading
only the server pack yields thousands of unresolved translation keys and the conclusion
that the content is missing.

- Fetch the client zip from the same file id, and expect the CDN filename to differ from
the server pack's (hyphenated vs underscored).
- Merge the language tables from **both** jars and the client overrides before resolving a
  single string: `{**jar_lang, **override_lang}`.
- Then assert **every referenced key resolves**. "N of N" with zero missing is the gate;
  "mostly resolves" means you are rendering raw keys into a page.

### Resolve text through a key table, and assert zero unresolved

An unresolved key renders as `task.integrated_boogaloo.gauntlet.title` in the output, which
reads as a broken page rather than a data gap. After building any content from pack data,
scan the output for key-shaped strings and require zero:

```python
unresolved = [t for t in titles if re.match(r'^[a-z_]+\.[a-z0-9_]+\.', t)]
assert not unresolved, unresolved[:5]
```

### Not everything in `computer/task/` is a quest

A quest-mod datapack directory holds several record types side by side. Count the actual
entities before quoting a total, or the number is inflated:

- `category/*.json` — category DEFINITIONS (title + icon), not quests
- `group/*.json` — grouping records
- `reward_pool/*.json` — weighted loot tables consumed by an `item_pool` reward

Filtering these out changed the real count from 617 to 587. State what you excluded.

### Parse mod metadata as TOML, never with a `modId` regex

A `mods.toml` contains one `modId` per `[[mods]]` block **and** one per entry under
`[[dependencies.*]]`. A first-match regex therefore publishes the wrong identity — measured,
Pastel was labelled `modid: neoforge` because the regex matched its dependency block, so a
player asking about NeoForge would have been told it was a pastel flower mod.

- Use `tomllib`, and read identity ONLY from `[[mods]]`.
- Keep every mod in a multi-mod jar (`morph` also ships `ichunutil`).
- Recurse into `META-INF/jarjar/` — KotlinForForge and some config libs ship their real
  modid only inside a nested jar.
- Report jars with no resolvable identity separately; never invent one.
- The distinct-modid count is usually HIGHER than the jar count (141 modids across 140
  jars here), because of multi-mod and nested jars. Re-derive it, do not assume 1:1.

### Attribute an item to a mod by NAMESPACE BOUNDARY, not substring

`"Cooked Corndog:"` ends with the characters `dog:`, so a naive `f"{modid}:" in blob` test
credits every corndog quest to the mod `dog`. Require a left boundary:

```python
re.search(r'(?<![A-Za-z0-9_])' + re.escape(modid) + r':', blob)
```

Also detect a mod that a quest *teaches* without naming it in an objective: match the task's
own id path (`infinity_gauntlet/gauntlet`) and the mod's display name as a whole word in the
task title. Without those, mods with a real tutorial quest report "no quests reference this".

### The pack's own quest text is the ground truth for player guidance

Dimension access, portal construction, boss requirements and reward contents are all stated
verbatim in the task descriptions. Read them instead of inferring from mod names:

- Elythia / Thoraxis / Cavaryn are reached by right-clicking a **Brown Ant / Red Ant /
  Termite** respectively — *not* one generic "ant" — and each also has a permanent portal
  frame (Mossy Ouranwood / Nyxite / Myrmite) built by sacrificing the same mob inside it.
- Reward records carry `item` + `count`, or `amount` for coins/XP. Rendering only `type`
  emits `**Rewards:** item`, which tells a player nothing.

Grep the resolved task text for `right-click`, `ride`, `portal`, `frame`, `sacrifice` before
writing any "how do I get to X" sentence.

### Verify a pack's content is registered in the tool backend, not just on disk

Publishing wiki pages is half the job. A support bot's item/recipe endpoints read their own
inventory and pack-allowlist tables, so a pack whose pages exist but whose registry rows are
absent answers `results: []` for every item question while the wiki endpoint returns correct
pages. Probe both endpoints directly and quote both answers before concluding the engine
cannot retrieve.

## Pitfalls
- First boot of a 130+ mod pack on a fresh world can take 20-30 min; the readiness proof is `Done (Xs)!` in `logs/latest.log`, never process liveness or an open port. Watchdog is often disabled (`max-tick-time=-1`) so a stall never self-kills.
- ServerPackCreator's `start.sh` may pick a too-new system `java` (e.g. Java 25). Pin explicitly: `JAVA=/usr/lib/jvm/java-21-openjdk-amd64/bin/java` in `variables.txt`, plus `WAIT_FOR_USER_INPUT=false` and `RESTART=false` for unattended tests.
- 20+ min of `Can't keep up!` and thousands of `Can't Find Class` mixin warnings during startup are normal mixin probing, not errors. Grep for `[ERROR]` and the `KubeJS ... 0 errors` line instead.
- **C2ME suppresses the `Preparing spawn area: N%` progress lines.** With C2ME installed there is no percentage to watch, so a long boot looks frozen. Use elapsed time plus `Done (Xs)!` as the only readiness signal and do not poll for progress text that will never appear.
- **DIAGNOSING a boot that burns 100% CPU for 20+ min without finishing:** take two or three thread dumps (`kill -3 <pid>`, output lands in the console log) and read the *runnable* threads, not the main one. The main thread parks in `ServerChunkCache.getChunkBlocking → setInitialSpawn` (it is waiting, that is normal); the answer is in whichever worker holds the CPU, and its stack names the exact mod structure doing the work. Measured on such a pack: `bda` `HooliganVillageStructure` site selection plus an `antarchy` `profileStructures` hook under the `c2me-worker` threads — slow worldgen, not a hang. A single dump is not enough: sample repeatedly and confirm the same frame recurs before blaming a mod.
- **Stage a test copy with hard links**, not a recursive copy: `cp -al server_pack run_test` (then `chmod -R u+w run_test`) costs no extra disk for a 900 MB pack. Keep the pristine extract separate so the boot test never dirties the artifact you are documenting.
- ALWAYS set `allow-flight=true` for modded — mods with jetpacks/flight will kick players otherwise
- `max-tick-time=180000` or higher — modded servers often have long ticks during worldgen
- First startup is SLOW (several minutes for big packs) — don't panic
- "Can't keep up!" warnings on first launch are normal, settles after initial chunk gen
- If online-mode=false, set enforce-secure-profile=false too or clients get rejected
- The pack's startserver.sh often has an auto-restart loop — make a clean launch script without it
- Delete the world/ folder to regenerate with a new seed
- Some packs have env vars to control behavior (e.g., ATM10 uses ATM10_JAVA, ATM10_RESTART, ATM10_INSTALL_ONLY)

## Verification
- `pgrep -fa neoforge` or `pgrep -fa minecraft` to check if running
- Check logs: `tail -f ~/minecraft-server/server/logs/latest.log`
- Look for "Done (Xs)!" in the log = server is ready
- Read the heap, not just RSS, when sizing RAM: a first-boot RSS peak (e.g. 4.1 GB under `-Xmx5G`) is startup + worldgen, most of it metaspace and native libs. The shutdown thread dump (`kill -<pid>` or Ctrl-C) prints `garbage-first heap total N used M` — an idle modded server using ~1.5 GB of a 5 GB heap does not need more RAM, it needs the 6 GB floor for the worldgen spike.
- Test connection: player adds server IP in Multiplayer
