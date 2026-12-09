# NeoForge test server standup (1.21.1, Java 21)

Companion to the Forge "Pre-deployment test server" section in the main SKILL.md.
NeoForge ≠ Forge: different installer Maven, different unix args path, different mod
dependency landscape (Balm/FTB Ranks/FTB Library/Architectury for many 1.21.1 packs).

Verified end-to-end on 2026-06-24 against `LuckPerms-NeoForge-5.5.41+vonix.1.jar`
running on NeoForge 21.1.215 + Java 21 — both LP-alone and LP+Balm+FTB Ranks+FTB
Library+Architectury hit `Done (` cleanly with no `Capability has not been
initialised` race (the bug we were validating the fix for).

## Installer

NeoForge's Maven is `https://maven.neoforged.net/releases`, not Forge's.

```bash
mkdir -p /root/test-<name> && cd /root/test-<name>
VER=21.1.215   # Protocol Zero parity. Stone Block 4 = 21.1.233. Either works for 1.21.1.
curl -fsSLO https://maven.neoforged.net/releases/net/neoforged/neoforge/${VER}/neoforge-${VER}-installer.jar
java -jar neoforge-${VER}-installer.jar --installServer 2>&1 | tail -5
# → "The server installed successfully"
```

Layout produced (different from Forge):
- `run.sh` → `java @user_jvm_args.txt @libraries/net/neoforged/neoforge/<VER>/unix_args.txt "$@"`
- `user_jvm_args.txt` → memory + GC flags
- `libraries/` → all the patched server jars

## Boot files

```bash
echo eula=true > eula.txt
echo "-Xmx3G -Xms1G -XX:+UseG1GC" > user_jvm_args.txt
cat > server.properties <<'EOF'
server-port=25600
max-players=1
online-mode=false
motd=test
level-type=minecraft\:flat
spawn-protection=0
view-distance=4
simulation-distance=4
EOF
mkdir -p mods
chmod +x run.sh
```

`online-mode=false` so no auth is needed. `level-type=flat` so first-boot world gen is fast.
Pick a port that isn't in use on the host (25600 is a good default for `servercheap`).

## Boot + verify

```bash
export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
export PATH=$JAVA_HOME/bin:$PATH
./run.sh nogui 2>&1 | tee boot.log
```

Run in background with watch patterns `["Done (", "MODS HAVE FAILED", "Capability has not been", "Mixin apply failed"]`.

PASS criteria (greppable):
- `Done (` reached (server up)
- `[luckperms/]: Successfully enabled` (LP init OK)
- `[ne.ne.ne.se.pe.PermissionAPI/]: Successfully initialized permission handler luckperms:permission_handler` (PermissionAPI registration)
- No `class file version` errors (Java mismatch — see `luckperms-java-compat.md`)
- No `IllegalStateException: Capability has not been initialised` (the prod race)
- No `Mixin apply failed`, no `MODS HAVE FAILED TO LOAD`

## Stopping the test server

In this env the background-process stdin is not writable (`process.submit` returns
"stdin not available"), so the polite `stop` console command isn't reachable.
**For local boot tests this is fine**: once `Done (` is in the log, `process.kill`
the PID. You're not preserving state — the world dir gets nuked next boot anyway.
Do NOT extrapolate this to prod: prod still requires the safe-restart sequence
through the Pterodactyl `/command` API.

## Mod sourcing for NeoForge 1.21.1 dep stacks

### Balm — Modrinth ✅

```bash
curl -s 'https://api.modrinth.com/v2/project/balm/version?loaders=%5B%22neoforge%22%5D&game_versions=%5B%221.21.1%22%5D' \
  | python3 -c "import sys,json; v=json.load(sys.stdin)[0]; print(v['version_number']); print(v['files'][0]['url'])"
```

### FTB Ranks / FTB Library / FTB Teams / FTB Quests / etc — NOT on Modrinth ❌

This is the trap. Modrinth search returns only unrelated forks (`ftb-ranks-inventoryweight`,
`tensura-compat-ftb`). `GET /v2/project/ftb-ranks` returns **404** and `GET /v2/project/ftb-library` returns 404.

The FTB Team publishes their own Reposilite at **`https://maven.ftb.dev`**. Browse via:

```bash
# All mods directories under dev/ftb/mods/
curl -s 'https://maven.ftb.dev/api/maven/details/releases/dev/ftb/mods' \
  | python3 -c "import sys,json; [print(f['name']) for f in json.load(sys.stdin)['files']]"

# All versions of one mod (ftb-ranks-neoforge in this case)
curl -s 'https://maven.ftb.dev/api/maven/details/releases/dev/ftb/mods/ftb-ranks-neoforge' \
  | python3 -c "import sys,json; [print(f['name']) for f in json.load(sys.stdin)['files']]"
# → 26.1.2.1 ... 2101.1.3 ...  (numeric like 2101 = MC 1.21 + patch 1, 1.3 = build)

# Files of a specific version
curl -s 'https://maven.ftb.dev/api/maven/details/releases/dev/ftb/mods/ftb-ranks-neoforge/2101.1.3' \
  | python3 -c "import sys,json; [print(f['name']) for f in json.load(sys.stdin)['files']]"
```

Direct download URL pattern:
```
https://maven.ftb.dev/releases/dev/ftb/mods/<slug>/<version>/<slug>-<version>.jar
```

Naming convention:
- `ftb-<name>-neoforge`, `ftb-<name>-forge`, `ftb-<name>-fabric` (loader-specific jars)
- Plain `ftb-<name>` (common module, usually a build-time dep, not what you deploy)

Verified 2026-06-24 working set for NeoForge 1.21.1:
- `ftb-ranks-neoforge` 2101.1.3
- `ftb-library-neoforge` 2101.1.32

### Architectury API — Modrinth ✅

FTB Ranks 2101.1.3 declares `architectury [13.0.6,)` as a required dep. Pull via Modrinth:

```bash
curl -s 'https://api.modrinth.com/v2/project/architectury-api/version?loaders=%5B%22neoforge%22%5D&game_versions=%5B%221.21.1%22%5D' \
  | python3 -c "import sys,json; v=json.load(sys.stdin)[0]; print(v['version_number']); print(v['files'][0]['url'])"
# → 13.0.8+neoforge
```

## Dep-audit shortcut for NeoForge jars

NeoForge uses `META-INF/neoforge.mods.toml` (NOT `mods.toml` like Forge). Same TOML
structure, different filename. The dep-audit one-liner from the main SKILL needs
this tweak:

```bash
for J in /root/test-<name>/mods/*.jar; do
  echo "=== $(basename $J) ==="
  unzip -p "$J" META-INF/neoforge.mods.toml 2>/dev/null \
    | grep -E 'modId|versionRange|type *= *"required"' | head -30
done
```

If `META-INF/neoforge.mods.toml` is empty/missing on a jar that claims NeoForge
support, try `META-INF/mods.toml` as fallback (some cross-loader jars ship both).

## Minimum dep stack for a 1.21.1 modpack parity test

For LuckPerms + a permission-consuming modpack like Protocol Zero / Stone Block 4:

| Mod | Version (verified 2026-06-24) | Source |
|---|---|---|
| LuckPerms-NeoForge | candidate jar under test | local build |
| Balm | 21.0.59+neoforge-1.21.1 | Modrinth `MBAkmtvl` |
| Architectury API | 13.0.8+neoforge | Modrinth `lhGA9TYQ` |
| FTB Library | 2101.1.32 | `maven.ftb.dev` |
| FTB Ranks | 2101.1.3 | `maven.ftb.dev` |

This is enough to reproduce the original `Capability has not been initialised`
race condition that motivated the Vonix LP fork. If a candidate LP jar boots
cleanly with this set, the PermissionAPI registration path is exercised end-to-end.
