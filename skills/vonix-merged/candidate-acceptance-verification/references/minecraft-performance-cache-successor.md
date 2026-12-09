# Minecraft performance cache successor pattern

Use this reference when a Forge Minecraft performance companion targets a suspected cache-retention or cache-churn issue and a full disposable production-equivalent A/B is unavailable.

## Evidence boundary

A heap histogram showing many `StructureBlockInfo`, `BlockPos`, or backing-array objects is prioritization evidence, not a complete dominator/root proof. A high panel RSS value is an operational symptom, not proof of reachable Java-heap retention. A Spark profile showing `CachingStructureManager.readStructure` activity is CPU/workload evidence, not by itself proof of ownership or leak resolution.

Keep these claims separate:

- retention owner: requires current dominator and GC-root evidence;
- cache churn: requires hit/miss/eviction/reparse telemetry or a matched workload comparison;
- MSPT improvement: requires matched distributions and repeated runs;
- production readiness: requires exact-artifact/runtime/rollback/effect gates.

## Minimal candidate shape

For a hard-coded structure-cache bound, the least-invasive candidate pattern is:

1. Keep the existing low-priority `StructureManager` constructor-return hook.
2. Preserve `softValues()` and the existing repository field; do not overwrite the full lifecycle.
3. Add a Forge COMMON config value such as `structure_cache_max_entries` with an explicit default and inclusive range.
4. Copy the config value into a reload-safe primitive snapshot, clamp it to the same range, and read the snapshot once when constructing the cache.
5. Make the first experiment change only the bound (for example, 64 → 512); do not combine it with Lootr cleanup, worldgen changes, chunk-stack changes, or third-party JAR edits.
6. Document that a larger bound may reduce reparsing while retaining more keys/templates, and that no RAM/MSPT improvement is established without runtime evidence.

## Deterministic gates

The source/build contract should prove all of the following:

- exact Minecraft/Forge/Java cell and companion-only package scope;
- config default, lower bound, upper bound, and clamping below/above range;
- `softValues()` retained;
- constructor hook and Mixin priority unchanged;
- no `@Overwrite` or unrelated mixin inventory changes;
- final JAR metadata, refmap, mixin declaration, ZIP integrity, duplicate-entry absence, and exact SHA-256;
- existing unrelated fixtures still pass.

A test that checks only the default is incomplete. Add executable assertions for values below the minimum, above the maximum, and restoration to the default.

## Target-contract and metadata gates

Before editing a Forge Mixin that shadows a cache or repository field, inspect the exact mapped target class and method descriptors for the pinned Minecraft/Forge cell. Preserve generic value semantics as well as erased JVM descriptors: for Forge 1.18.2 `StructureManager`, the repository is `Map<ResourceLocation, Optional<StructureTemplate>>`, not merely a map of templates. A shadow that passes erasure-level compilation can still misstate the target contract and make later maintenance or verification unsafe.

When replacing an existing cache, preserve the target lifecycle rather than overwriting it. Keep the cache handle in a unique field, replace the repository only after the target constructor has established its state, and attach cleanup after the target reload method has cleared the live repository. Verify the actual target-side `clear()` ordering and the remapped method name in the packaged refmap. If another mod owns an equivalent cache, run the experiment with one owner only; do not infer correctness from priority ordering while both caches remain active.

Treat packaged metadata as an acceptance property, not documentation polish. Check the artifact's version, description, changelog/README status, dependency ranges, and Mixin resources together. Any stale predecessor label inside `META-INF/mods.toml` invalidates that exact JAR even when bytecode and tests pass. Create a successor, rebuild, rehash, and obtain fresh review; never repair a reviewed artifact in place or carry its verdict forward.

Hash the final evidence files after all bookkeeping edits and verify that each recorded digest refers to the exact file named by the record. Keep artifact, pin, manifest, parent-gate, and verifier hashes distinct; a bookkeeping mismatch fails closed even when the artifact bytes are unchanged.

## Evidence packet closure

Before independent review, create:

- an immutable candidate pin with an existing base-pin path, exact source root, artifact path/size/hash, target cell, allowed/forbidden effects, and supersession identity;
- a source-manifest file outside generated build output, containing its own SHA-256, the changed-path hashes, and a reproducible hashing method;
- parent-gate evidence with exact command, JDK, wrapper, build result, fixture results, artifact hash, and explicit unavailable runtime gates;
- a compact verifier brief that stops on the first identity/manifest mismatch and returns machine-readable recommendation-only output.

If review discovers a bad pin path or absent manifest, preserve the blocked verdict and create a metadata successor with a fresh review. Do not silently alter the original reviewed packet.

## Live test boundary

A static/package verifier may clear a candidate for an owner-authorized live test, but it cannot authorize deployment, restart, publication, or world mutation. Before applying the exact JAR, separately verify the pre-change artifact/config backup, remote byte hash, target server mapping, rollback artifact, and owner effect authority. After application, read back exact mod discovery, Mixin activation, server readiness, memory/CPU/MSPT trend, and any abort condition. Report the result as an experiment until matched retention and performance evidence exists.

Never cap, TTL, evict, or arbitrarily clean persistent UUID/score/loot records to make a heap graph smaller. Investigate persistent-data growth in a separate candidate with gameplay-integrity proof.