# LuckPerms × Java compatibility (Forge / NeoForge)

LuckPerms publishes one rolling build per platform. The *whole 5.5.x line* was bumped to Java 25 (class file version 69) when MC 1.21.5 / Hytale Update 5 work landed in 2026-05. Older 5.4.x builds remain on Java 17 (class 61) and Java 21 (class 65).

## Quick lookup — what version to use

| Pterodactyl docker image | Max class file | Use LuckPerms-Forge | Use LuckPerms-NeoForge |
|---|---|---|---|
| `yolks:java_17` | 61 (Java 17) | 5.4.102 or older | n/a (NeoForge needs 21+) |
| `yolks:java_21` | 65 (Java 21) | **5.4.102** | **5.4.139** (NOT 5.4.140 — see SKILL.md LP#4183 warning) |
| `yolks:java_25` / newer | 69 (Java 25) | 5.5.x latest | 5.5.x latest (5.5.41, 5.5.57, … all class 69) |

## Class file version → JDK version (compiler target)

| Class major | JDK |
|---|---|
| 61 | 17 |
| 65 | 21 |
| 69 | 25 |

Compute from the raw bytecode: bytes 7–8 of any `.class` file (after `cafebabe 0000`).

```bash
unzip -p <jar> path/to/SomeClass.class | xxd | head -1
# cafe babe 0000 0041 ...  → 0x0041 = 65 = Java 21
```

## Verified Java-21-compatible LuckPerms builds (2026-06-24)

These are pulled from Modrinth (no API key required). Always re-check current Modrinth listings before grabbing newer 5.4.x.

```bash
# Forge 1.20.1 → LuckPerms-Forge-5.4.102 (class 65, Java 21)
curl -sSL -o LuckPerms-Forge-5.4.102.jar \
  https://cdn.modrinth.com/data/Vebnzrzj/versions/AudvOzqV/LuckPerms-Forge-5.4.102.jar

# NeoForge 1.21.1 → LuckPerms-NeoForge-5.4.139 (class 65, Java 21)
# NOTE: 5.4.140 also class 65 but has LP#4183 capability-init race with FTB Ranks/Balm. Use 5.4.139.
curl -sSL -o LuckPerms-NeoForge-5.4.139.jar \
  https://cdn.modrinth.com/data/Vebnzrzj/versions/MwOI6EAP/LuckPerms-NeoForge-5.4.139.jar
```

## Vonix fork builds (verified Java-21-compatible)

Locally-built Vonix forks of LuckPerms targeted at Java 21 prod servers also live here. These are class file 65 (Java 21) by build config, NOT by accident — confirm with `unzip -p ... ForgeLoaderPlugin.class | xxd | head -1` if uncertain.

| Build | Loader | MC | Verified boot test |
|---|---|---|---|
| `LuckPerms-NeoForge-5.5.41+vonix.1` | NeoForge 21.1.215 | 1.21.1 | 2026-06-24: clean boot LP-alone AND LP+Balm+FTB Ranks+FTB Library+Architectury. `Successfully enabled` + `Successfully initialized permission handler luckperms:permission_handler` both fire. No `Capability has not been initialised` race. See `neoforge-test-server-standup.md` for the test recipe used. |

Modrinth project id: `Vebnzrzj`. Query API for newer 5.4.x builds:

```bash
curl -s "https://api.modrinth.com/v2/project/luckperms/version?loaders=%5B%22forge%22%5D&game_versions=%5B%221.20.1%22%5D"
curl -s "https://api.modrinth.com/v2/project/luckperms/version?loaders=%5B%22neoforge%22%5D&game_versions=%5B%221.21.1%22%5D"
```

## What the LuckPerms metadata endpoint gives you

`https://metadata.luckperms.net/data/all` always points at the **latest** build only — useful for Java-25+ servers, useless for matching an older yolk. Don't trust this URL for Java-21 servers without first checking the class-file version of what it returns.

## Symptom on Java mismatch (2026-06-24 Otherworld / Linggango / Protocol Zero)

Boot fails at mod-load with a stack like:

```
[main/FATAL] [net.minecraftforge.fml.javafmlmod.FMLJavaModLanguageProvider/LOADING]:
  Failed to build mod
   Caused by: net.minecraftforge.fml.ModLoadingException: LuckPerms has class loading errors
    me/lucko/luckperms/forge/loader/ForgeLoaderPlugin has been compiled by a more recent
    version of the Java Runtime (class file version 69.0), this version of the Java
    Runtime only recognizes class file versions up to 65.0
[main/ERROR] [net.minecraft.server.Main/FATAL]: Failed to start the minecraft server
```

The fix is always: swap to an older LuckPerms build whose class file ≤ what the yolk supports. NeoForge variant lives at the NeoForge Modrinth filter; Forge at the Forge Modrinth filter. Don't try to upgrade the yolk to chase the latest LP — the server runtime is what the user controls, LP releases are a moving target.
