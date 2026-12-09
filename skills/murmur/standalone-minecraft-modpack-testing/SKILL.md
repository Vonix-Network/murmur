---
name: standalone-minecraft-modpack-testing
description: Use for temporary direct Minecraft modpack tests.
license: MIT
author: Oro / Vonix
version: 1.1.0
category: minecraft
---

<!-- provenance: hermes-oro:minecraft/standalone-minecraft-modpack-testing sha256:8e638e076f6bb2ec; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Standalone Minecraft modpack testing

Use for a disposable host-local Minecraft server test when Docker and Pterodactyl are explicitly out of scope. This is a test workflow, not a production deployment workflow.

## Always-on rules

- Pin the exact modpack source/file ID, downloaded archive size and SHA-256, Minecraft version, loader, Java lane, and tested VonixGuardian JAR hash before launch.
- Treat a nearby artifact as a mismatch: `Fabric 1.21.1` is not `Fabric 1.20.1`, and `3.0.0-m1` is not `3.0.0`. Do not rename, substitute, or infer compatibility from a filename.
- Use a fresh isolated root under `/tmp` or another explicitly disposable path. Never test in a repository checkout, a live server directory, or an existing staging root.
- Use a distinct local port, throwaway world name, `eula=true`, and test-only JVM settings. Do not expose the instance publicly or reuse production credentials/configuration.
- Preserve the original pack archive and exact artifact until evidence is recorded. Do not delete unrelated staging data to recover space.
- **Keep the pinned pack outside the disposable run root.** Store the verified archive in a durable, gitignored input directory (e.g. `libs/pack-input/`) and extract into the throwaway root, so cleaning up a run never destroys the only copy of a multi-hundred-megabyte input. When a large input has gone missing, re-acquire it from the recorded source and re-verify byte size plus SHA-256 and archive integrity (`zipfile.testzip()` / `unzip -t`) before continuing; an older same-shaped mirror or a filename scan is not the pinned pack. A gate that aborted because the archive was absent produced no evidence about the candidate — record `BLOCKED:input` and never fold it into an artifact verdict.
- **Mirror the live `/mods` by byte, then prove the mirror.** Copying a pack directory can miss operator-added jars; downloading the live file list and hashing every entry proves it. Compare the local name set against the panel listing and require the delta to be empty in both directions, plus a matching total byte count. A test root that is *almost* the production mod set tests a stack that exists nowhere, and its results cannot be attributed to either the pack or the candidate.
- **Booting a pack directory writes into it.** A copied config tree is re-read and rewritten (bot prefs, generated datapacks, lock files), so treat the test root as mutated after first boot and never re-copy a supposedly pristine tree into it. This is also why the credential toggle must be set before the first launch rather than after one.
- A process starting, a clean JVM exit, or a `Done` line alone is insufficient. Verify the intended Minecraft/loader/Java identity, VonixGuardian initialization, absence of fatal boot termination, and a stable post-readiness interval.
- **Isolate egress, not just the world.** Run every test JVM inside `unshare --user --map-root-user --net` with `lo` up: prove outbound is blocked, a loopback probe answers, and the child's netns differs from the host's before the loader starts. `versionCheck = false` in the run's `config/fml.toml` is a courtesy setting, not an egress barrier — Forge's VersionChecker makes real outbound HTTP requests when version checks are enabled, and a test that reached the internet has broken its containment regardless of what it proves about the mod.
- **A copied pack `/config` is a live-credential surface, not inert data.** Building a full-stack test root by copying production `config/` loads chat-bridge and notification mods (Viscord, Discord/Fluxer bridges) that connect to the **real** bot account and post to **real** channels the moment the server reaches `Done` — an irreversible public broadcast from what was meant to be a read-only investigation. Before booting any copied config: grep the config tree for bridge/bot mods and their master toggle (a `[general] enabled = true` is enough to fire), set the toggle to `false` in the **copy** (never the live tree), and still run under a network namespace. Treat a chat-bridge jar in a test pack as an external-effect surface, not as a mod like any other. If one fires anyway: kill the JVM, prove the ports and child processes are gone, disable the toggle in the copy so a re-run cannot repeat it, and disclose the exact channel and message count to the owner in the same report — do not bury it under the technical findings.
- **A pack boot reaching `Done` proves the rig, not the bug.** A full live-mod mirror booting cleanly says the disposable copy is faithful; it says nothing about whether the target defect reproduced. A forced chunk region that loads without the exception is a negative result — report it as `UNPROVEN`, keep the deterministic unit-level control as the actual evidence, and do not let a successful-boot narrative absorb the missing reproduction. A defect that needs a rare world state (a specific biome, dimension, or generation condition) will often not appear in one bounded region; either sweep a much larger area with a stated budget, or say plainly that the reproduction is unproven and stop.
- **A launcher invoked under `unshare` starts a fresh shell — export the runtime, do not rely on inherited function or aliases.** `unshare ... -- bash script.sh` passes only exported variables and the inherited `PATH`. Export `JAVA_HOME`/`PATH` before the call, or use an absolute `java` path; otherwise the script fails `exec: java: not found` *after* containment has already passed and the log looks like a containment-controlled run that never reached Minecraft. Assert containment inside the script and echo one `CONTAINMENT_OK` line so the claim is greppable.
- **A boot or a clean exit is not a persistence result.** Persistence claims require paired reads across a restart of the same world: write distinguishable NBT, read it back before stop, remove the force-load tickets, `save-all flush`, clean `stop` (exit 0), restart to a fresh readiness line, then re-read the same positions and compare exact values. Keep unproven cells — player GUI paths, forced disk-failure, a chunk-unload log line — explicitly UNRUN instead of folding them into the pass.
- Cleanup is ownership-scoped: stop the test process, verify no child process or listener remains, remove only the exact temporary root created for this run, and read back reclaimed storage. If root ownership or process identity is ambiguous, stop and leave it intact.
- Report `CANDIDATE_COMPLETE_FOR_TESTING`, `CANDIDATE_COMPLETE`, `BLOCKED`, or `FAILED`; never call an untested artifact or an inaccessible full pack successful. A narrower testing approval may be recorded only by a separate acceptance record whose scoped candidate gates and independent review pass.

## Procedure

1. **Resolve and pin inputs.** Identify the exact modpack archive and release file, inspect its manifest/server-pack layout, and identify its Minecraft version, loader, launcher contract, and required Java. Inspect the VonixGuardian JAR metadata (`fabric.mod.json`, `mods.toml`, or equivalent) and hash it. **Done when:** all identities match the requested target or the run is `BLOCKED:identity`.
2. **Prepare an isolated root.** Create one run-specific disposable directory, extract/copy only the pinned server-pack contents, and record the initial byte count. Add the exact VonixGuardian artifact without modifying third-party JARs. **Done when:** the root is isolated, reproducible, and its manifest is recorded.
3. **Configure test-only runtime.** Set a non-production port and throwaway level name, accept the EULA, disable public exposure, and select the Java version required by the pack. Keep heap within host capacity and leave headroom for the OS. **Done when:** configuration read-back proves no production port, world, credential, or persistent config is in use.
4. **Launch once and capture evidence.** Run the pack's pinned launcher from the isolated root with bounded output redirected to a log. Wait for the loader's readiness marker, then inspect the log for the exact Minecraft/loader identity, VonixGuardian's own load/online/bootstrap lines, fatal exceptions, crash reports, and immediate shutdown. **Done when:** readiness and a stable post-readiness observation pass, or the first actionable failure is recorded.
5. **Exercise only safe smoke checks.** Use read-only or disposable-world checks appropriate to the test: command registration, mod list identity, database initialization, and a minimal event path. Do not connect real players or mutate any live world. **Done when:** requested smoke checks have fresh log or command evidence.
6. **Stop and clean up.** Stop the exact launcher/PID lineage gracefully, verify the port is released and no matching Java child remains, then remove only the run root. Recalculate free space and confirm the root is absent. **Done when:** cleanup read-back proves the owned temporary state is gone and unrelated paths remain untouched.
6a. **Fold baseline and patched runs into one scenario, not two experiments.** When testing a candidate fix, run the same fixture scenario twice — once without the candidate, once with — against identical pack contents, port and world type, and keep the real target item resolved from the pack rather than a synthetic stand-in. Record the baseline's *specific* failure (diverging bytes, a leaked key, differing concurrent encodes); an error from imports or a missing class is not a valid RED. A patched pass must show identical bytes across many concurrent operations, unchanged decoded values, and an unmodified source object. Boot alone proves the container started, never the code path.
7. **Report plainly.** Lead with the result, then the exact artifact/pack identities, boot evidence, warnings, cleanup path, and any owner action. Distinguish build failure, pack-resolution failure, runtime failure, and missing-artifact failure.

## Stop conditions

STOP before launch when the pack cannot be fetched or verified, the requested artifact is missing or mismatched, the loader/Minecraft/Java identity is unknown, the root is not clearly disposable, the selected port is occupied, or the launcher would use persistent/live state. STOP full-pack acceptance when pack readiness fails, VonixGuardian does not load, fatal termination occurs, or cleanup ownership cannot be proven. If readiness fails only because of an unrelated third-party loader/mod error, preserve it as an external blocker; a separate, narrower testing acceptance may proceed only when the candidate-specific path is positively verified and its independent acceptance contract passes. Never relabel the blocked full-pack gate as successful.

## Reference

Load `references/direct-instance-recipe.md` for the concrete host-local layout, manifest commands, launch isolation, readiness checks, PID/port checks, and cleanup read-back.

Load `references/persistence-readback-and-network-isolation.md` for the block-entity/container readback sequence, exact Forge 1.18.2 console response strings, and the network-namespace isolation recipe.

Load `references/modpack-handoff-and-bisect.md` when the deliverable is a pack the **owner** will test: bundling first-party jars that have no CDN, patching their launcher instance in place vs re-importing, the numbered `TESTING.md` checklist, A/B/C bisect packs for a creative/cheats-only defect, and where the launcher keeps its logs.

`scripts/console-readback-driver.py` is the re-runnable two-phase driver for that sequence (phase 1 write + pre-stop read + ticket removal + flush + clean stop, phase 2 restart + reopen read); pass the pack root phase as arguments rather than rewriting it per test.

## Verification checklist

- [ ] exact pack source/file ID, size, and SHA-256 pinned;
- [ ] exact Minecraft/loader/Java identity verified;
- [ ] exact VonixGuardian artifact metadata and SHA-256 verified;
- [ ] isolated root, port, world, and test JVM settings read back;
- [ ] loader readiness and VonixGuardian initialization observed;
- [ ] fatal/crash termination checks passed;
- [ ] smoke checks recorded;
- [ ] every JVM proved egress-blocked in a network namespace before start;
- [ ] persistence claims backed by paired pre-stop and post-restart readbacks;
- [ ] exact test process stopped and port released;
- [ ] only the owned temporary root removed and storage read back.
