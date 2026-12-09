---
name: neoforge-functional-port
description: Use for complete Minecraft-to-NeoForge mod ports.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: minecraft-modding
---

<!-- provenance: hermes-oro:minecraft-modding/neoforge-functional-port sha256:31d038859d429d50; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# NeoForge Functional Port

Use when porting a real Minecraft mod across Minecraft/NeoForge versions and the complete functional source must compile and package.

## Contract

- Pin candidate root, Minecraft, NeoForge, Java, ModDevGradle, Gradle, mappings, dependencies, and dirty-tree policy.
- Preserve the original lane and unrelated files; work only in the approved candidate tree.
- A scaffold or cached compile is non-evidence. Count functional source, activate the complete source set, and run a clean compile.
- Never replace behavior with stubs, disabled handlers, or comments that evade compilation.
- Keep a blocker ledger tied to exact files/compiler output. Never hash or report an earlier scaffold JAR as the functional candidate.

## Workflow

1. Inspect status, manifests, wrapper/toolchain, source counts, resources, mixin JSON, TOML, and stale build outputs.
2. Copy/activate all pending functional source in the compiled layout; preserve the pending copy until review.
3. Run `./gradlew clean compileJava --no-daemon --stacktrace`. Repair one API family at a time: components, permissions, lifecycle/events, mappings/mixins, config, networking, packaging.
4. Replace obsolete Architectury callbacks with explicit NeoForge subscribers such as `RegisterCommandsEvent`, server start/stop, player login/logout, `ServerChatEvent`, and `LivingDeathEvent`; keep platform registration in the entrypoint.
5. For 26.1 chat APIs use `ClickEvent.OpenUrl(URI)`, `ClickEvent.SuggestCommand(String)`, and `HoverEvent.ShowText(Component)`.
6. For command permissions use predicates such as `source -> source.permissions().hasPermission(new Permission.HasCommandLevel(PermissionLevel.ADMINS))`, checked against the exact patched classes.
7. Verify mixin package/path, target descriptors, injection points, side declarations, compatibility level, and JSON references; javac success is not mixin runtime proof.
8. For NeoForge-only targets, remove obsolete Architectury runtime dependencies/repositories when no compiled source requires them. Replace config-folder calls with `net.neoforged.fml.loading.FMLPaths.CONFIGDIR.get().resolve(<mod_id>)`, centralize that path helper, and route initialization, subsystem persistence, and reload through it so behavior stays on `<game dir>/config/<mod_id>`.
9. Verify TOML paths, migrations/defaults, reload/shutdown state, dedicated-server safety, and network serialization without printing credentials.
10. Run the full build and inspect the JAR, `neoforge.mods.toml`, mixins, resources, functional classes, Jar-in-Jar metadata, and shaded dependencies.
11. Scan `src/main`, compiled classes, processed resources, the main JAR, and sources JAR for `dev.architectury`/`architectury`; separately report any references left only in non-compiled pending/source trees and confirm dependency declarations match intentional runtime requirements.
10. Prove source activation and packaging independently: count `src/main/java` and retained pending functional sources, compare their relative paths, then map every main `.java` path to its expected `.class` path inside the final JAR. Do not treat a successful compile or a total class count as proof that every functional source shipped.
11. Report exact commands/cwd/exit codes, changed paths, blockers, final artifact path, and SHA-256 only for the final candidate.

## Pitfalls

- `compileJava` may be up-to-date while only the entrypoint compiled; use `clean` after source activation.
- Existing build/libs output may be stale.
- Common-side no-op registration loses behavior; move registration to NeoForge and invoke real common handlers.
- Broad replacements can damage duplicate expressions; use unique context and compile immediately.
- A mixin package mismatch may compile but fail when JSON loads.
- Fewer compiler errors is not completion.

## Verification

- Original lane unchanged.
- Complete source is compiled.
- Clean compile and full build pass.
- JAR contains expected functional classes/resources and intentional dependencies.
- No unresolved blockers or fabricated hashes.

## References

- `references/neoforge-26-functional-port.md` contains compact migration/evidence notes.
- `references/residual-scaffold-and-bridge-gates.md` covers duplicate-entrypoint removal, parallel source-tree synchronization, reflective accessory-menu implementation, and final JAR absence/presence checks.
- `references/26.1.2-runtime-packaging-and-verifier-findings.md` covers aggregator dependency traps, transitive runtime closure, wrapper reproducibility, stale platform identity, successor pins, and independent verification.
