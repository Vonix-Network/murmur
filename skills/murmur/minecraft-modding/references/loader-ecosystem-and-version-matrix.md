# Minecraft Loader Ecosystem And Version Matrix

Use this reference when choosing or porting a Java Edition mod target. It complements the quick patterns in `SKILL.md`; verify live versions from the project before copying examples.

## Loader/Tooling Matrix

| Target | Metadata | Build tooling | Mapping/runtime notes | Best use |
|---|---|---|---|---|
| Forge legacy/modern | `META-INF/mods.toml` | ForgeGradle/MDK | MCP/SRG historically; modern ForgeGradle supports Mojang official mappings. Legacy metadata uses `mandatory=true`. | Existing Forge modpacks, especially 1.12.2, 1.16.5, 1.18.2, 1.20.1. |
| NeoForge | `META-INF/neoforge.mods.toml` | ModDevGradle/NeoGradle | Mojang mappings; post-Forge-split API and metadata drift. Dependencies use `type="required"` style. | New Forge-line work on modern MC unless server/modpack requires Forge. |
| Fabric | `fabric.mod.json` at jar root | Fabric Loom + Fabric Loader/API | Intermediary runtime, Yarn or official mappings in dev; `remapJar` is the distributable path. | Fast-moving modern mods, lightweight loader, mixin-heavy hooks. |
| Quilt | `quilt.mod.json` | Quilt Loader/QSL/QFAPI tooling | Fabric-adjacent but distinct. Verify current docs/support and do not assume Fabric compatibility. | Existing Quilt targets or explicit user requirement. |
| Architectury multiloader | per-loader metadata + shared `common/` | Architectury plugin/Loom + platform subprojects | Shared common code plus `@ExpectPlatform`/platform adapters; runtime Architectury API often required. | Client/rendering-heavy or truly shared NeoForge+Fabric mods. |
| Mixin-only/access tools | loader metadata still required | Mixin, access wideners/transformers | Names/descriptors are mapping-sensitive. | Surgical patches where no public event/API exists. |

## Historical Version Bands

| MC band | Typical Java | Ecosystem reality |
|---|---:|---|
| 1.7.10 / 1.12.2 | 8 | Deep legacy Forge/modpack era; MCP/SRG names, old Gradle, old Java assumptions. |
| 1.16.5 | 8 | Major Forge modpack band; many APIs differ from 1.18+. |
| 1.17.x | 16 | Transitional Java cliff. |
| 1.18.2 / 1.19.2 / 1.20.1 | 17 | Common long-tail Forge/Fabric support band. |
| 1.20.5+ / 1.21.x | 21 | Newer data-component/runtime changes; NeoForge and modern Fabric docs are primary. |
| 26.1+ docs era | verify target JDK/docs | Current docs may present new versioning/toolchain assumptions; do not project them backward. |

## Mapping Rules

- Do not mix Yarn class names into Mojmap code or Mojmap snippets into Yarn code without translating.
- Use generated sources, Parchment overlays, Loom mapping migration/Ravel/Enigma, or actual mapped jars for symbols.
- Fabric runtime remapping and Forge/NeoForge reobf/remap paths are different; inspect final artifacts.
- A successful compile against a dev namespace does not prove the shipped jar will load.

## Source Set Boundaries

- `common/` in a multiloader project may use vanilla Minecraft classes and deliberately chosen shared APIs only.
- Loader-specific packages own event buses, lifecycle, registries, datagen hooks, network registration, client renderers, and platform metadata.
- Client-only code must be physically isolated or side-gated so dedicated servers can boot.
- Mixins/access wideners/transformers are version- and mapping-sensitive; each target needs explicit verification.

## Default Routing

- New modern single-loader mod: NeoForge unless user asks Fabric/Forge/Quilt or the target ecosystem dictates otherwise.
- Existing modpack lane: match the modpack loader/version exactly; do not “upgrade” loader family to simplify development.
- Multi-version server-side utility: pure Java core + thin loader glue per version often beats Architectury.
- Multi-loader client/content mod: Architectury can be worth the abstraction cost.
- Bukkit/Paper/Purpur/Sponge/Velocity tasks are plugin/proxy tasks; switch to `minecraft-plugin-development`.

## Validation

- Build with the target JDK and Gradle wrapper.
- Run `runClient`/`runServer`/`runData`/GameTest where the project supports them.
- Inspect the distributable jar metadata and remap/reobf output.
- Boot a dedicated server for any claimed server compatibility, including client-only mods to prove they no-op safely.
- Grep logs for mod id, dependency errors, metadata schema errors, Mixin failures, side-classloading crashes, JPMS/split-package errors, and missing registries.
