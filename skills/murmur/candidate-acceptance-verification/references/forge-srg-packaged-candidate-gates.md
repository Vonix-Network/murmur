# Forge SRG packaged-candidate gates

Use this reference for Forge 1.18.x Mixin candidates where a dev userdev run could mask production reobfuscation failures.

## Why two runtime domains are required

ForgeGradle userdev commonly runs with `build/classes/java/main`, `build/resources/main`, and official-mapped dependencies. A JAR placed in `run/mods` can appear present while source-set classes remain the effective implementation. This proves development activation, not production artifact closure.

A production Forge launch uses the reobfuscated/SRG namespace. An official accessor such as `getGoal()` may map to an SRG selector such as `m_26015_()`. A shadow explicitly marked `remap = false` remains official-name bytecode and can fail in production even when the official userdev run succeeds.

## Gate sequence

1. Freeze a candidate pin containing repository/HEAD, complete dirty path set, artifact path, byte size, SHA-256, and the immutable predecessor artifact identity.
2. Run the normal Java/toolchain build with clean outputs and deterministic fixtures.
3. For every cross-namespace selector or shadow, inspect generated mapping data and the compile/reobf output. Assert that the primary reobfuscated artifact contains the production symbol and that the packaged refmap contains the expected SRG selector rather than an unmapped official name.
4. Create a fresh disposable production runtime. Put the exact candidate JAR in `mods/`; include only the pinned original dependency and required libraries. Record the runtime classpath/naming domain, artifact copy hash, and selected mod path.
5. Start the actual Forge server launcher in the SRG domain with the pinned Java version. Require common mixin application, `Done`, and clean bounded shutdown. Scan the full logs for `MixinApplyError`, `InvalidInjection`, `InvalidInjectionException`, and linkage errors including `AbstractMethodError`.
6. Recompute the candidate and runtime-copy hashes after the run. Any source/artifact change creates a successor pin and invalidates prior verification.
7. Dispatch independent Sol against the unchanged successor artifact. A worker report, build exit code, or official-mapped boot cannot substitute for Sol.

## Accessor/shadow checklist

- `@Shadow` uses the default remapping boundary unless the target is intentionally non-Minecraft/third-party and the production selector is deliberately pinned.
- The official-to-SRG mapping is present in generated mapping data with the exact descriptor.
- The reobfuscated class contains the SRG symbol and does not retain the unmapped official accessor.
- The packaged refmap has the expected production selector for injected target methods.
- A deterministic fixture rejects an unmapped official selector and fragile private field shadow where an official public accessor is the intended contract.

## Known failure pattern

A candidate with `@Shadow(remap = false) public abstract Goal getGoal()` can pass official userdev boot, then fail or remain unverifiable in production because the SRG runtime exposes only `m_26015_()`. The repair is a default remapped shadow plus mapping/refmap assertions, followed by a fresh SRG packaged runtime and independent Sol review.

## Reporting fields

Report separately:

- official userdev result (diagnostic only);
- production/SRG exact-JAR result;
- candidate/runtime-copy hash match;
- runtime source roots and selected artifact path;
- mixin classes applied;
- error scan counts;
- clean shutdown evidence;
- immutable published-artifact identity;
- independent Sol verdict;
- acceptance/effect authority status.

Never report a candidate as release-ready from the official userdev run alone, and never claim a performance improvement without matched profiling.