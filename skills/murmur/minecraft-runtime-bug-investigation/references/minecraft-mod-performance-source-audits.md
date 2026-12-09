# Minecraft mod performance source audits

Use this reference when a report says a mod is “unoptimized,” “single-threaded,” or causes one CPU core/MSPT/FPS trouble but a profiler trace is not yet available. It is a source/bytecode diagnosis procedure, not performance acceptance.

## Evidence boundary

Pin the exact loaded artifact before attributing behavior:

- Minecraft version, loader/version, Java major, mod/dependency versions, side, and runtime environment;
- filename, size, source URL, and SHA-256/SHA-512 of the JAR;
- whether the inspected source tree is the loaded source, a decompilation, a fork, or only a candidate patch.

Inspect the exact archive with `unzip -l`/`jar tf`. If source is absent or provenance is uncertain, use `javap -c -p` or a pinned decompiler on the exact JAR. A public source repository, local fork, build success, or patch self-report does not prove loaded bytecode.

## Threading classification

Always keep these findings separate:

- **Normal main-thread simulation:** Minecraft serializes most entity AI, world reads, physics, and server-side state changes on the game thread. Idle worker cores do not by themselves prove a threading defect.
- **Main-thread overwork:** per-tick scans, allocations, navigation updates, entity searches, path construction, synchronized-data writes, and packet enqueueing can saturate the simulation thread.
- **Client render work:** GeckoLib/model/resource lookup, animation construction, layer rendering, and particle creation can reduce FPS without being server MSPT work.
- **Network pressure:** repeated client-to-server or server-to-client messages can add queue, serialization, and handler work.
- **Threading misuse:** world/chunk/entity access from a generation/background worker can race or deadlock. Fix the unsafe access; do not “parallelize” it further.

## Hot-path inventory

Search or disassemble these families first:

1. `tick`, `aiStep`, `customServerAiStep`, and entity lifecycle methods;
2. goal `canUse`, `canContinueToUse`, `start`, `stop`, and `tick`;
3. navigation `moveTo`, `createPath`, `tick`, and move-control methods;
4. `getBlockState`, heightmap, entity searches, AABB scans, and collision checks;
5. renderer/model `getModelLocation`, `getTextureLocation`, `getAnimationFileLocation`, `getRenderType`, and animation builders;
6. network `sendToServer`, `send`, `sendTo`, packet handlers, and `enqueueWork`;
7. cross-thread world access and blocking calls such as chunk `join`.

Record loop bounds and invoke counts. Use a small script/calculator for arithmetic rather than mental counting. Label counts as worst-case when short-circuiting can reduce reads, and label entity-search costs as population/view-distance dependent.

## Isle of Berk 1.2.0 example

The verified target was the Forge 1.18.2 `isleofberk-1.2.0.jar` from Modrinth project `o14djL4t`, version `hULU5MTd` (`https://cdn.modrinth.com/data/o14djL4t/versions/hULU5MTd/isleofberk-1.2.0.jar`). The inspected artifact reported 6,700,878 bytes, SHA-512 `54e381796806264db009ace6dbe7a3d220bea54c301d131392b0ef723a4601cc33149e86d246782fc99c8cda6b1c242760df83eb52fff7eca01217fc4ad2463e`, and SHA-256 `a4b17befb1350d6d4cd07d7fdfcb2b3cec37a5c501e1f4fb811946f3e971dfc0`. Revalidate upstream metadata before relying on this example.

Bytecode inspection of the exact JAR established these candidate hot paths:

- `ADragonBase.tick()` invokes `onGroundMechanics()` and `airSpaceMechanics()` every entity tick.
- Base `airSpaceMechanics()` loops `xz=-1..1` in two dimensions: 9 iterations, four `BlockPos` constructions and up to four block-state reads per iteration, or up to 36 reads per dragon per tick before short-circuiting. It writes the air-space synced state in every iteration.
- `ADragonBaseFlyingRideable.onGroundMechanics()` loops `xz=-3..3` in two dimensions: 49 iterations, four `BlockPos` constructions and up to four block-state reads per iteration, or up to 196 reads per flying rideable per tick before short-circuiting. It writes the ground synced state on every iteration.
- `DragonFollowPlayerFlying` and `UntamedDragonCircleFlightGoal` declare `requiresUpdateEveryTick()` and issue movement/circle requests in their tick methods. This is repeated main-thread work, but it must not automatically be called repeated A* pathfinding: inspect `DragonFlyingPathNavigation`. In the inspected implementation, `moveTo` mainly sets `MoveControl` wanted coordinates.
- `ADragonBaseFlyingRideable` sends `MessageDragonFlapSounds` to the server from its client tick path every tick. This is network/handler pressure, not merely a CPU-thread classification.
- Species/model methods construct fixed `ResourceLocation` values during render lookups. This is client render/allocation work and should be analyzed separately from server MSPT.
- `ADragonEggBase` hatch checks already use a 20-tick cadence, and `ShockEffect` uses 20 ticks for damage and 8 ticks for particles in the pinned artifact. These are not automatically the dominant hot paths.
- `ADragonBase.isWaterBelow()` performs a direct world block read. When reached from a world-generation worker through the Speed Stinger spawn path, it is a deadlock/correctness candidate rather than a performance argument for async work.

The source findings justify candidate mitigations such as caching or dirty-updating spatial state, reducing scan cadence/area, throttling repeated movement requests, caching fixed render resources, and sending flap packets only on state transitions. They do not justify a numeric MSPT/FPS claim.

## Profiling and acceptance boundary

After source triage, profile the exact workload with the same mod stack and matched conditions. Keep server MSPT, client frame time, packet volume, allocation rate, and worker deadlock evidence in separate measurements. Repeat before/after runs with the same entity count, view distance, simulation distance, hardware, JVM settings, and player actions. Report the profiler tool, duration, warm-up, samples, and targeted callsites. If matched profiling was not performed, report “source-backed candidate diagnosis; quantitative improvement unproven.”

Do not move world/entity mutation off the game thread as a generic optimization. Any async design needs an explicit ownership/queue contract, safe immutable inputs, main-thread handoff for world state, and a separate runtime gate.

## Reporting shape

Return:

- exact artifact and provenance;
- server, client, network, and worker-thread findings separately;
- hot-path call/loop counts with worst-case and short-circuit qualifiers;
- evidence commands and outputs;
- candidate mitigations and behavior/timing tradeoffs;
- profiler status and unresolved blockers;
- an explicit distinction between diagnosis, candidate patch, verified effect, and acceptance.
