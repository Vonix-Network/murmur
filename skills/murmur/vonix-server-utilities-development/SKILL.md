---
name: vonix-server-utilities-development
description: Develop and verify Vonix Server Utilities.
license: MIT
author: Vibegon (Pargon), Hermes Agent
version: 0.1.0
category: minecraft
---

<!-- provenance: hermes-oro:minecraft/vonix-server-utilities-development sha256:a95f4a9024248a89; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Vonix Server Utilities development

Use for VSU source changes, four-cell builds, local Minecraft boot tests, dependency/shadow fixes, rank-reward integration, version-lane gap inventories, and evidence preparation for external review.

## When to Use

- VSU Architectury or loader-cell development.
- Forge/Fabric/NeoForge build or boot failures.
- Tebex-to-rank behavior verification.
- Deciding which Minecraft version/loader lanes VSU should add, or auditing the version ranges its jars declare.
- README/changelog/version reconciliation tied to real source history.

## Do not use it when

- Operating a live Pterodactyl server without loading `pterodactyl-game-server-ops`.
- Porting another mod; use `minecraft-target-porting`.
- Claiming external acceptance, publication, or production readiness.

## Contract

- Pin the exact VSU revision, version, Minecraft/loader/Java cell, dependency set, and local test root.
- Preserve unrelated dirty work and never use a live server as the first test target.
- Treat shadowed libraries with native code, mixins, module metadata, and generated resources as separate packaging risks.
- A green build is not boot proof. A clean boot is not Tebex/user-path proof.
- Test rank changes server-side with a real or explicitly simulated purchase path; do not claim live commerce from a mock alone.
- Workers produce candidates. Acceptance, deployment, messaging, and publication remain separate owner-authorized effects.

## Workflow

1. **Inventory.** Read repo instructions, Gradle settings, all templates, metadata, entrypoints, mixins, resources, tests, and Git state. Done when the four-cell matrix and current version are recorded.
2. **Build each cell.** Run the checked-in wrapper independently with the correct JDK. Done when every requested artifact has an exit code, path, and hash.
3. **Inspect artifacts.** Verify metadata, manifest/mixin references, functional classes, resources, dependency closure, and version strings. Reject bootstrap-only or stale artifacts.
4. **Boot locally.** Use a disposable test server and exact modpack/loader/Java. Confirm dependency loading, VSU initialization, `Done (` readiness, no fatal/linkage/mixin errors, and clean shutdown.
5. **Trace the rank path.** Verify join auto-apply, live rank removal, expiry removal, public rank read endpoint, and a simulated webhook. Bind each result to player/account/server identity and read back the resulting state.
6. **Freeze evidence.** Bind source, artifacts, logs, test results, and exact hashes. Any change creates a successor candidate and invalidates prior evidence.
7. **Report.** Use `PASS`, `CANDIDATE`, `BLOCKED`, or `FAIL`; state local-only limits and any missing live/Tebex evidence.

## Cross-cell feature gates

When a feature changes gameplay, commands, persistence, or loader hooks, treat the maintained version/loader matrix as one candidate with per-cell evidence—not as one implementation copied nine times.

1. **Pin the matrix and candidate before editing.** Enumerate the actual maintained cells and their source roots, Java/Gradle lanes, production JAR paths, and baseline Git identity. Preserve unrelated dirty work. After every material repair, rebuild the complete matrix, regenerate the changed-file manifest and artifact hashes, and obtain fresh candidate-bound review; never carry predecessor hashes or verdicts forward.
2. **Resolve APIs against the exact mapped runtime.** Inspect the patched/merged Minecraft artifact and the loader mappings with `javap`, `jar tf`, and bounded source searches before choosing an API. Call mapped Minecraft methods directly at compile time; do not use reflection with a named method literal because runtime remapping changes the method name while string literals remain unchanged. When an upstream property or setter disappears, identify the current gamerule/API and prove it on the real artifact rather than writing an inert compatibility key.
3. **Gate the packaged user path.** Build and inspect each exact production JAR, then boot a disposable server using that JAR and the declared Java/loader lane. Read back initialization, command registration, `Done`, fatal/linkage/Mixin errors, clean shutdown, generated config, database schema, and the feature's persisted state. A build, class presence, command-registration log, or service-active state is not a user-path proof.
4. **Separate static, runtime, and actor evidence.** If the feature requires a player, tenant, client, reconnect, or combat interaction, label static/API evidence and server boot evidence separately from actor-level behavior. Run a disposable actor fixture when available; otherwise report the missing fixture explicitly and do not call the feature end-to-end verified.
5. **Verify loader-specific hooks exactly once.** For older lanes lacking a newer platform callback, use a required Mixin or the lane's native event and verify the packaged refmap/descriptor against the mapped target. Require a nonzero injector binding (`defaultRequire: 1` or equivalent), and scan every cell for duplicate or stale hooks.

The reusable matrix, mapping, and runtime recipes live in `references/vsu-cross-cell-feature-gates.md`.

## Version-lane inventory (deciding which MC/loader ranges to add)

Use when asked which Minecraft versions, ranges, or loaders VSU could cover that it does not already.

1. **Enumerate what ships, from the released artifacts — not the source tree.** Read the lane table in the repo root `AGENTS.md`, then confirm it against the latest release assets: a lint-level inventory is the jar manifests, and a lane can exist in source with no published jar. Done when every published `<mc>-<loader>` cell and its embedded version is listed.
2. **Audit the declared ranges in each published jar.** `unzip -p <jar> META-INF/neoforge.mods.toml`, `META-INF/mods.toml`, and `fabric.mod.json` → `depends`. An open-ended range (`[1.21.1,)`, `[21.1,)`) is a defect: it lets the jar load on unsupported versions and auto-files it under every newer MC version on the distribution site. Tight ranges are the norm per lane — `~1.21.1` for Fabric, `[1.21.1,1.21.2)` for NeoForge.
3. **Probe upstream availability before proposing a lane.** A lane is only buildable if the loader, Architectury, and loader API all exist for that MC version. Commands and the exact endpoints are in `references/vsu-version-lane-inventory.md`.
4. **Rank by cost, not only by audience.** Reuse the nearest existing lane: a standalone ModDevGradle lane (newest MC) ports to the next MC release by copying the directory and bumping `minecraft_version` / `<loader>_version`; an Architectury lane ports to a new loader or a nearby MC by cloning the closest Architectury lane. State first probe results as unproven until a real compile of the cloned lane passes.
5. **Report the gap matrix with the dead ends named.** List shipped cells, candidate cells with the upstream version that proves them, and the combos to decline with the reason (architectury dropped Forge at 1.21; a loader's fork lineage was abandoned for a version; the loader has no audience). Owner expects the recommendation, not a menu.
6. **Keep fleet need separate from public reach.** Check which MC/loader the live servers actually run before implying a new lane fixes anything internal; new lanes usually buy distribution reach only.

## Stop conditions

STOP on a JDK/loader mismatch, unresolved dependency or module collision, native-library relocation uncertainty, stale mixin reference, untested cell, missing user-path read-back, or a request to touch a live server before local evidence exists.

## On-demand references

| Need | Load |
|---|---|
| Four-cell build, artifact, shadow, and local boot procedure | `skill_view(name='vonix-server-utilities-development', file_path='references/vsu-four-cell-build-and-boot.md')` |
| Rank/Tebex end-to-end evidence matrix | `skill_view(name='vonix-server-utilities-development', file_path='references/vsu-rank-reward-verification.md')` |
| Lane matrix, upstream availability commands, jar-range audit, decline list | `skill_view(name='vonix-server-utilities-development', file_path='references/vsu-version-lane-inventory.md')` |

## Verification checklist

- [ ] Exact source revision and four-cell matrix are pinned.
- [ ] Each requested cell built independently with the correct JDK.
- [ ] Primary artifacts and metadata were inspected.
- [ ] Local disposable boot passed or its blocker is recorded.
- [ ] Rank behavior was tested through the exact available path.
- [ ] Source/artifact/log hashes match the candidate.
- [ ] Live deployment/publication/commerce claims remain separate.
