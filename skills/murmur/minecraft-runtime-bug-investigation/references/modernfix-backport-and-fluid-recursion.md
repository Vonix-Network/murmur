# ModernFix backport and fluid-neighbour recursion triage

Use this reference when a modded Minecraft server crashes during profiling/heap testing or when a newer ModernFix branch is proposed as a fix for an older Forge lane.

## Core separation

Keep these mechanisms separate until evidence joins them:

- **Fluid-neighbour recursion:** typically presents as `StackOverflowError` with a repeating cycle through `LiquidBlock.shouldSpreadLiquid`/`neighborChanged`, `Level` neighbour propagation, and blockstate/fluid access. This is a correctness failure in update flow.
- **Watchdog timeout:** usually a follow-on symptom. A watchdog report one minute later does not become a second root cause merely because it has a separate crash file.
- **Heap pressure:** `/spark heapdump`, MAT, high RSS, or a retained dominator can increase pause/GC/container pressure, but none proves it created a recursive update loop. Timing is correlation until the stack and process evidence connect them.
- **Structure/chunk retention:** `StructureManager`, `ChunkMap`, `DimensionDataStorage`, and proto-chunk futures are distinct ownership families. Do not use a memory candidate to explain an unrelated fluid recursion.

A no-OOM report does not prove that profiling was harmless; it only rules out that specific primary signature. Conversely, a valid HPROF does not prove that the heap dump caused a later crash.

## Evidence sequence

1. Pin exact server ID, Minecraft/Forge/Java lane, loaded JARs and hashes, config files, and UTC timestamps.
2. Read crash reports and the pre-restart log before assigning causality. Record report header, primary exception, exact repeating stack, watchdog timing, restart marker, and whether an OOM/JVM-fatal signature exists.
3. Treat transformed-class annotations as participant evidence, not ownership proof. Inspect the exact active JAR bytecode and each named Mixin target/injection.
4. Identify the initiating block/fluid and position. Do not declare an attribution gap before opening the full report: a Forge 1.18.2 `StackOverflowError` report still carries `-- Block being updated --` (`Source block type`, `Block`, `Block location`, `Section`, `Region`) plus `-- Affected level --` (players and their coordinates) before the 1024-frame truncation. Example: a 100-iteration `LiquidBlock.shouldSpreadLiquid` cycle captured `ID #minecraft:lava`, `Block{minecraft:lava}[level=0]`, `World (-8165,-55,16410)` — a reusable reproduction coordinate that makes a one-variable isolation matrix possible. Only when those sections are genuinely absent is attribution unresolved.
5. Resolve production SRG frames to readable names before theorising. Forge production logs print `m_63533_`-style names; decompile-free resolution: download `de.oceanlabs.mcp:mcp_config:1.18.2` (`config/joined.tsrg`: obf class/member -> srg) and the version's Mojang `server_mappings` (`official -> obf`), then join on (obf class, obf member, obf descriptor). Line numbers in the report do **not** match Mojang source lines because Forge patches shift them — trust the member name, not the number. This turns `ChunkStorage.m_63512_ -> IOWorker.m_63533_` into `ChunkStorage.read -> IOWorker.load`.
5. Reproduce in a disposable copy with a one-variable isolation matrix for the named fluid/blockstate/chunk mixins. Preserve exact Mixin application reports and artifact hashes for every cell.
6. Keep heap-retention work on a matched A/B track with identical runtime artifact, config, workload, and uptime. A single retained-size report is prioritization evidence, not a fix justification.

When a remote file reader returns truncated data or unstable repeated hashes, do not use those values as immutable artifact identity. Preserve the observed path/size/timestamp and obtain one stable local copy before hashing or pinning; if that is unavailable, mark the hash gate unresolved.

## ModernFix classification rules

### `dynamic_structure_manager`

A newer source branch that still constructs a Guava cache with only `softValues()` has not supplied a production lifecycle fix. A downstream bounded/expiring cache may be a memory experiment, but it is not a fluid-crash repair.

### `release_protochunks`

This is a separate chunk-generation retention optimization. It tracks generation references, waits for safe save/unload conditions, invokes version-specific unload logic, and clears proto-chunk futures. It is relevant only if matched heap evidence proves proto-chunk retention. It is not a StructureManager fix and not a fluid-neighbour recursion fix.

### Recursive `getFluidState()` guard

A guard around lazy blockstate-cache generation can prevent a mod whose `getFluidState()` calls `state.getFluidState()` from recursing. That is not equivalent to a `LiquidBlock.shouldSpreadLiquid` → `neighborChanged` → `Level.updateNeighbors` loop. Do not port it solely because both reports mention fluid state or `BlockStateBase`.

### `bugfix.chunk_deadlock`

A Mixin that changes the getter passed to `BlockStateBase.getOffset` does not own fluid spreading or neighbour propagation. Similar package names and nearby blockstate code are not causal evidence.

## Production-grade backport gate

A newer ModernFix Mixin is a **candidate only** until all of these are true:

- exact target class/method/field signatures are verified in Forge 1.18.2 mappings and bytecode;
- the newer hook's lifecycle and thread-safety invariants are re-established on 1.18.2 rather than copied by symbol name;
- the initiating failure is reproduced before the change;
- the candidate prevents that reproduction while preserving ordinary fluid updates, chunk loading, saving, unload, reload, and shutdown;
- Mixin priority, optional-target behavior, classloader side, and interactions with ServerCore/Architectury/SnowRealMagic are tested;
- the original third-party JAR remains unchanged and the candidate is a separate source-controlled companion, source fork, or explicit overlay;
- exact packaged-artifact, dedicated-server, regression, and independent read-only review gates pass.

Never use a generic recursion-depth limit, dropped neighbour updates, disabled watchdog, cache-size change, or blanket fluid suppression as a production fix. Those may be diagnostic controls only and can silently corrupt world behavior.

## Reporting pattern

Lead with:

```text
PRIMARY_FAILURE=<exact exception and mechanism>
FOLLOW_ON=<watchdog/restart/etc.>
CAUSALITY=<proven|correlated|unresolved>
MODERNFIX_FIX=<proven|candidate-only|unrelated|unsupported>
CODE_CHANGE=<none|candidate path and pin>
EFFECTS=<not performed or exact authorized effect>
```

Do not call a source build, transformed class, accepted candidate, or upstream change a live fix. Keep deployment, restart, rollback, and publication as separate owner-authorized effects.
