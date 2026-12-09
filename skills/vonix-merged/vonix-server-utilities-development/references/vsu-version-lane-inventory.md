# VSU version-lane inventory

How to answer "which Minecraft versions/loaders can VSU cover that it doesn't have" with evidence, and how to audit the ranges the published jars declare.

## 1. Pin the shipped matrix from release artifacts

Source lanes and published lanes drift. Enumerate the releases first:

```bash
# public repo: anonymous read works, no gh needed
curl -s "https://api.github.com/repos/Vonix-Network/Vonix-Server-Utilities/releases?per_page=100" \
  | grep -E '"tag_name"|"name": "vsu-'
```

Release asset names are `vsu-<mc>-<loader>-<version>.jar`. That list, plus the current version in root `gradle.properties`, is the shipped matrix. Cross-check the repo-root `AGENTS.md` lane table for lanes that exist in source but were never released.

Do not inventory by listing lane directories alone: an unreleased directory is a lane in progress, not a lane that ships.

## 2. Audit declared ranges in each published jar

```bash
# NeoForge lane
unzip -p vsu-<mc>-neoforge-<ver>.jar META-INF/neoforge.mods.toml | grep -iE 'modId|versionRange'
# Forge lane
unzip -p vsu-<mc>-forge-<ver>.jar META-INF/mods.toml | grep -iE 'modId|versionRange'
# Fabric lane
unzip -p vsu-<mc>-fabric-<ver>.jar fabric.mod.json
```

Checks:

- **Upper bound must be closed.** `minecraft = "[1.21.1,)"` (and `neoforge = "[21.1,)"`) claims every future version. Correct: `[1.21.1,1.21.2)` / `[21.1,21.2)`. Exact-pin (`[26.1.2]`) and Fabric's `~1.21.1` style are both fine.
- **Loader range must match the lane.** A NeoForge `[21.1,)` range is wrong for a 1.21.1-only build even though the loader technically accepts it.
- **Version string must equal the repo release version** — no MC/loader suffix in the embedded version.

An open range is not cosmetic: it makes the build attempt to load on incompatible versions, and it makes the project's file listing claim every newer game version. Fix the metadata and re-point the distribution listing; do not paper over it with a description note.

## 3. Distribution listing audit (CurseForge)

```bash
curl -s -A "Mozilla/5.0" "https://api.cfwidget.com/minecraft/mc-mods/vonix-server-utilities" \
  | python -c "import json,sys; d=json.load(sys.stdin); [print(f['name'], f['versions']) for f in d['files'][:20]]"
```

The `versions` array per file is what the site advertises. A jar whose MC range is open appears under later game versions even though only its own version is tested. Compare those tags against the jar manifest before claiming a lane is published for a version.

## 4. Upstream availability probes

Minecraft release list (authoritative, no auth):

```bash
curl -s https://launchermeta.mojang.com/mc/game/version_manifest_v2.json \
  | python -c "import json,sys; d=json.load(sys.stdin); print(d['latest']); [print(v['id'], v['releaseTime'][:10]) for v in d['versions'] if v['type']=='release'][:15]"
```

NeoForge builds per MC line (artifactId `net.neoforged:neoforge`; version `26.3.0.95` = MC 26.3):

```bash
curl -s https://maven.neoforged.net/releases/net/neoforged/neoforge/maven-metadata.xml
```

ModDevGradle latest: `.../net/neoforged/moddev-gradle/maven-metadata.xml`.

Forge builds per MC line (version `26.3-66.1.0` = MC 26.3):

```bash
curl -s -A "Mozilla/5.0" https://maven.minecraftforge.net/net/minecraftforge/forge/maven-metadata.xml
```

Send a User-Agent and allow a long timeout — this metadata is ~200 KB and the host 403s bare clients. Parse by grouping `version.split('-')[0]`.

Fabric API + Architectury API coverage per game version (the gate on a Fabric or Architectury lane), via Modrinth:

```bash
curl -s "https://api.modrinth.com/v2/project/fabric-api" | python -c "import json,sys; print(json.load(sys.stdin)['game_versions'])"
curl -s "https://api.modrinth.com/v2/project/architectury-api/version" | python -c "import json,sys,collections; vs=json.load(sys.stdin); s=collections.defaultdict(set); [s[g].add((v['version_number'], ','.join(sorted(v['loaders'])))) for v in vs for g in v['game_versions']]; [print(g, sorted(s.get(g, []))[-2:]) for g in sorted(s)]"
```

## 5. Cost model per candidate lane

| Source lane | How the next cell is produced |
|---|---|
| Newest-MC standalone NeoForge/ModDevGradle lane | copy the lane directory, bump `minecraft_version`, `<loader>_version`, `moddevgradle_version`, then compile and fix API drift. Java 25 + Gradle 9.x. |
| Architectury lane (fabric+forge/neoforge) | clone the closest Architectury lane, set `minecraft_version`, loader versions, and `architectury_api_version`; the shared `common/` tree carries over with the known port substitutions. |
| Same MC, second loader missing (e.g. standalone Fabric beside NeoForge) | new standalone Loom cell — Architectury is not required for a single loader. |
| Legacy MC (1.16.5 and older) | separate contract: Java 8 target, pre-DataComponents APIs, old Loom/ForgeGradle. Treat as a port, not a bump. |

## 6. Decline list mechanics

Name the reason for each rejected combo rather than omitting it, because the owner will otherwise re-ask:

- Forge lane for MC 1.21+ under Architectury — Architectury dropped Forge there; a Forge cell needs a non-Architectury build.
- NeoForge for 1.20.1 — only the abandoned `net.neoforged:forge` 47.x fork exists.
- 1.12.2 — no Architectury and a different Gradle plugin generation; the codebase is a rewrite, not a port.
- Loader with no live audience — skip regardless of technical feasibility.
