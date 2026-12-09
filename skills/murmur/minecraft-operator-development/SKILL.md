---
name: minecraft-operator-development
description: Use when managing or developing Minecraft servers.
license: MIT
author: Hermes
version: 0.1.0
category: gaming
---

<!-- provenance: hermes-oro:gaming/minecraft-operator-development sha256:5c305e30d52abd7d; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Minecraft Server Management and Mod Development

Token-optimized operating skill for Minecraft Java server management, modding, development, modpack lifecycle, and incident response. It routes the active lane to the right evidence and acceptance gate; it does not assume a loader, version, panel, privilege, or effector. Use the `terminal`, `read_file`, `write_file`, `patch`, `search_files`, `web_search`, and `web_extract` tools for evidence, and load only the matching reference section when a branch needs detail.

## When to Use

- Developing or repairing a mod, plugin, integration, or crash-fix patch.
- Installing, updating, or troubleshooting CurseForge, Modrinth, Forge, NeoForge, Fabric, or Quilt packs.
- Operating a Minecraft server through Pterodactyl-like panels, systemd, Docker, or a local host.
- Investigating crashes, Mixin failures, dependency conflicts, lag, OOM, world-load failures, or disconnects.
- Planning loader/version/Java migrations, multiloader builds, utilities, backups, rollbacks, archives, transfers, or fleet waves.
- Reviewing artifacts for provenance, compatibility, licensing, security, or dedicated-server safety.
- Writing a repeatable operator guide or generalized lesson for shared learning.

## Prerequisites

- Pin edition, Minecraft version, loader, mappings, Java, Gradle/toolchain, host/panel, target server, and player-impact window.
- Confirm authority: read-only, propose, or explicitly approved act. Production effects, credentials, external writes, billing, destructive cleanup, and irreversible migration remain separately gated.
- Identify live server identity, log source, file inventory, backup mechanism, rollback path, and current effector capability. Do not invent APIs, paths, SFTP, signed URLs, or success.
- For development, inspect repository `AGENTS.md`/`CLAUDE.md`, Gradle wrapper, `gradle.properties`, source sets, metadata, and test tasks.
- For packs, pin exact source URL/release/file ID and version; reject `latest`, unknown JARs, snapshots, and unreviewed substitutions.
- Keep credential values in approved secret stores or environment variables; never read, print, echo, persist, or transmit them.

## How to Run

Invoke through Hermes tools:

1. `read_file` + `search_files`: inspect instructions, manifests, Gradle config, runtime contracts, logs, and relevant runbooks.
2. `web_search` + `web_extract`: verify current primary loader, Minecraft, mod, dependency, license, and release facts.
3. `terminal`: run bounded builds, tests, diagnostics, log checks, and verification. Use `write_file`/`patch` for scoped reversible edits.
4. Load the matching Pterodactyl/server-manager or modding reference before that branch. Use `delegate_task` only for disjoint candidate work; use independent read-only verification when risk triggers it.
5. After mutations, read back changed state. Hermes accepts only real evidence, not worker self-report.

## Quick Reference

| Lane | First evidence | Acceptance anchor |
|---|---|---|
| Mod development | MC/loader/JDK/mappings/Gradle pins | build + artifact metadata + exact runtime boot |
| NeoForge / Forge | `META-INF/neoforge.mods.toml` / `META-INF/mods.toml` | dedicated-server dependency log |
| Fabric / Quilt | `fabric.mod.json` / `quilt.mod.json` | remapped JAR + dedicated boot |
| Architectury | `common/`, `fabric/`, `neoforge/`, `@ExpectPlatform` | both artifacts + parity review |
| Modpack install/update | exact release + old/new inventory | parity boot + stable logs |
| Panel operation | signed tools + exact server identity | fresh pre/post-state + rollback evidence |
| World operation | verified backup + sacred-path inventory | retained world/playerdata acceptance |
| Fleet | disjoint selectors + wave plan | fresh repolls; stop on failed gate |

Canonical commands:

```text
./gradlew build
./gradlew :fabric:runClient
./gradlew :neoforge:runClient
./gradlew :neoforge:runServer
./gradlew :neoforge:runData
./scripts/check-version-sanity.sh --root <project>
```

## Procedure

1. **Classify.** Choose one active lane: code/build, crash, mod deployment, modpack change, world/archive, panel, performance, or fleet. Unknown risk is at least R3.
2. **Pin compatibility.** Record MC, loader, mappings, Java, Gradle/plugin, mod/plugin/dependency versions, side, and host constraints. Never mix Yarn/Mojmap or loader APIs without translation/adapters.
3. **Inspect live state.** Read source/config/logs and verify identity before edits. For mods inspect source sets, entrypoints, registries, event buses, networking, mixins, metadata, and generated data. For servers inspect players, pack, inventory, backups, process, and readiness.
4. **Reproduce narrowly.** Isolate one failing mod, dependency, mixin, command, registry, world operation, or performance signal. Do not change loader, Java, world, and the whole pack together.
5. **Develop with boundaries.** Keep `common/` to vanilla/shared APIs. Put loader lifecycle, registries, datagen, network, renderers, metadata, and implementations in platform sets. `@ExpectPlatform` requires matching same-package `*Impl` classes.
6. **Complete lifecycle.** Handle validation, startup, shutdown, idempotency, errors, serialization, permissions, dedicated-server behavior, generated resources, packaging, and rollback. No TODO holes, swallowed exceptions, fake success, or stubs presented as done.
7. **Audit artifacts.** Check final JAR metadata, mod ID/version, declared MC/loader ranges, dependencies, side, provenance/license, hashes where available, and absence of credentials/private paths.
8. **Build and boot-test.** Run exact project tasks through `terminal`; build both platforms where applicable; run supported client/server/data tasks; inspect fresh logs for dependency, metadata, Mixin, side-classloading, registry, JPMS, and readiness failures. `Done (` alone is not full acceptance.
9. **Stage reversibly.** Pin pack source/version, verify archive and inventory, create/verify a real backup, drain/stop safely, stage candidate, compare inventory, parity-boot when possible, then read back target state. Preserve `world/`, `playerdata/`, `level.dat`, `serverconfig/`, datapacks, databases, and rollback data.
10. **Classify custom content.** Mark each JAR PACK-OWNED, MODIFIED, CUSTOM, or UNKNOWN. Never silently drop custom/modified JARs. Re-overlay only after compatibility/provenance checks. Missing inventory, backup, file-write, or log-fetch effectors means `BLOCKED:effector`.
11. **Accept retained worlds.** A fresh-world boot is not proof. Verify old world mount, playerdata/inventory, sacred-path integrity, stable readiness, and a permitted join/world smoke test. Roll back binaries/mods/config candidates only; never overwrite player data without explicit authority and tested recovery.
12. **Operate panels/fleets.** Require fresh pre-state, exact identity, player-impact handling, backup/read-back, bounded action, post-state, stable logs, and rollback status. `running` or service-active is not user-path health. Use disjoint fleet waves and stop on failed gates.
13. **Tune from telemetry.** Check TPS/tick timings, entities/chunks, view/simulation distance, heap/GC, storage, network, player count, and mod telemetry before changing RAM or settings. Separate warm-up from persistent fault.
14. **Share safely.** Keep pack names, players, addresses, panel IDs, custom inventories, and local facts in tenant-private memory. Submit only generalized verified lessons through `learning/outbound/*.json` or the approved queue. Tenant agents never write global KB tables.
15. **Close.** Read back every changed path, artifact, service, log, and status; run targeted plus relevant full tests; account for warnings, blockers, authority gates, and exact evidence.

## Pitfalls

- Java and Bedrock advice is not interchangeable.
- Current docs/mappings may not apply to the pinned version.
- Do not “upgrade” Forge to NeoForge or infer Fabric compatibility from JAR presence.
- A successful compile does not prove remapped artifact, metadata, dependencies, or runtime boot.
- Client-only or loader-specific classes in `common/` can crash dedicated servers.
- Replacing a server directory can destroy worlds, playerdata, configs, databases, or custom mods.
- A fresh world boot says nothing about retained-world integrity.
- Crash binary search isolates failures; it is not a safe pack-update procedure.
- `running`, source-present, process exit, or worker report is not deployment or user-path health.
- Acceptance does not authorize deploy, publish, message, credentials, billing, or destructive cleanup.
- Private server data, secrets, raw sessions, and protected production state must not use an eligible model route.
- A server pinger that reports OFFLINE for a server you can join is a bug in the pinger, not the server. The two common causes are a handshake string length written as a fixed-width integer instead of a VarInt, and a packet size cap too small for a modded status response (favicons alone are ~6 KB of base64; one real modded pack returned 18,375 bytes). Verify the probe against a live server before trusting any fixture-only suite.
- A status/health readout must never be seeded. An unreachable server has an unknown player count; show OFFLINE with no number rather than a cached or example value.
- A scripted spawn/removal gate is only real if the backing NeoForge event is `ICancellableEvent` **and** the script wrapper forwards the fields the rule needs. Read the handler that posts the script event and the wrapper's getters before designing around a hook; `EntityEvents.checkSpawn` does not fire for `addFreshEntity`, and KubeJS's spawned event does not expose `loadedFromDisk` even though the NeoForge event carries it. A hook that cannot refuse, or cannot see the discriminator, produces a fix that tests green and changes nothing.
- A density or rate check that scans the whole level per event is O(n^2) and degrades exactly when the population is large. Query a bounded AABB instead (`Level.getEntities(EntityTypeTest, AABB, predicate)`).
- Do not present a population cap as having fixed a cause. When the producer is unproven, say the throughput is unidentified, bound the symptom, and treat re-accumulation after the gate as the evidence that names the source.

## Verification

Run the project’s actual build/test gate through `terminal`, then fresh-read the artifact or server path. For a multiloader mod, the minimum build command is:

```text
./gradlew build
```

PASS requires command success, expected artifact metadata, and exact target runtime or dedicated-server compatibility evidence. Build-only is incomplete.

## Reference Map

Load the smallest matching reference only; do not preload the whole map.

- Server status probing from code or CLI (Java SLP wire format, VarInt pitfalls, SRV fallback, Bedrock boundary): `references/server-list-ping-protocol.md`.
- Spawn/duplicate attribution from shipped jars, and bounding an entity population when the producer is unknown: load the `minecraft-runtime-bug-investigation` skill and read its `jar-bytecode-attribution` and `entity-population-containment` reference files.
- Edition/world basics: use the current `minecraft` skill when this branch is selected.
- Mod API and loader matrix: use the current `minecraft-modding` skill when this branch is selected.
- Architectury: load the current reference pair through the owning `minecraft-multiloader` skill. If either branch is unavailable, **STOP**; do not substitute a local or historical file.
Load exact Pterodactyl operation references through the owning skill. Use only references that exist in its live catalog; if a requested branch is unavailable, **STOP** and do not substitute a local or historical file.
- Build-language support: `java-development`.

These references are progressively disclosed: detailed guides belong behind the branch trigger, while this file keeps the invariant and acceptance spine visible.
