# Isle of Berk companion-threading review

Use this reference when deciding whether to build a third Forge/Mixin companion that claims to add multithreading, async AI, or parallel preparation to Isle of Berk. It is a feasibility and evidence procedure, not permission to alter or publish a mod.

## Decision rule

Do not equate idle worker cores with a threading defect. First classify the workload as:

1. normal Minecraft main-thread simulation;
2. excessive but safely reducible main-thread work;
3. client-render or network pressure; or
4. actual cross-thread world/chunk/entity misuse.

Only a large, isolated, pure computation is an async candidate. Live world/entity reads, entity searches, targeting, navigation mutation, RNG, synced entity data, packets, NBT/capabilities, registries, renderer state, and world/projectile mutation stay on their owning thread. A worker may receive only immutable primitive DTOs or copied arrays and must return bounded primitive data. The game thread must validate generation, dimension, entity/target state, chunk state, and deadline before applying a result; stale results are discarded. Use an owned fixed executor, bounded queue, per-tick submission budget, rejection policy, cancellation, and shutdown cleanup—never the common pool.

If snapshotting and handoff cost are comparable to the computation, reject the async design and prefer cadence reduction, caching, dirty updates, batching, or allocation removal on the game thread.

## Isle of Berk 1.2.0 evidence pattern

For the pinned Forge 1.18.2 / Java 17 / Isle of Berk 1.2.0 cell, inspect the exact loaded JAR with `jar`/`javap`; a derived fork is only a source lead.

- `DragonFlyingPathNavigation.moveTo(...)` mainly sets `MoveControl` wanted coordinates. Repeated flying `moveTo` calls are steering updates, not proof of repeated A* pathfinding.
- `DragonFollowPlayerFlying` has five four-coordinate navigation call sites, and `DragonFlyAndAttackAirbourneTargetGoal` has one entity navigation call site. Existing performance patches already redirect these exact sites; a second redirect is a collision, not a safe additive optimization.
- `DragonMeleeAttackGoal` has real `createPath(...)` calls, but path construction depends on live navigation/world state. Do not move it off-thread without a complete immutable navigation snapshot and a compatible path engine; that is not a minimal patch.
- `ADragonBase.airSpaceMechanics()` performs a 3x3 scan with up to 36 block reads per dragon per invocation. `ADragonBaseFlyingRideable.onGroundMechanics()` performs a 7x7 scan with up to 196 reads. These are main-thread world reads; first test cadence, position-aware caching, or behavior-preserving scan reduction. Both loops write synced state repeatedly, so collapsing writes requires observational-equivalence tests.
- `circleEntity` is small arithmetic plus trigonometry and a steering request; executor overhead is likely larger than the work.
- `ADragonBase.isWaterBelow()` can be reached from world-generation workers. A worker-thread short-circuit is a deadlock/safety repair, not evidence that normal entity AI should become asynchronous.
- Renderer resource lookup/allocation and flap-packet traffic are separate client/network findings; never combine them with server MSPT or claim that one fix addresses all three.

## Coexistence matrix for a third companion

Before writing a new Mixin, inventory the packaged configs and exact descriptors of every installed companion:

| Existing surface | Existing owner | Third-mod rule |
|---|---|---|
| `WrappedGoal.start/stop` lifecycle | performance patches | do not duplicate lifecycle injection without a transform test |
| flight-goal `tick` navigation redirects | performance patches | never add a competing redirect at the same invocation |
| circle-flight movement redirect | performance patches | use a different method/surface or stop |
| egg/shock cadence and client renderer/model hooks | performance patches | do not assume namespace isolation prevents overlap |
| `ADragonBase.isWaterBelow` on `Worker-Main*` | deadlock fix | preserve the guard; never broaden async world access |

A unique mod ID, Mixin package, and refmap prevent naming collisions but do not prove transformer compatibility. Mixin priority/order is not a substitute for non-overlapping targets. Require a three-JAR transformed-class audit and packaged boot test with the exact original artifact and companion versions. Test companion-absent combinations too.

## Honest first candidate

Prefer the name `Isle of Berk Workload Optimizer` (`isleofberkworkload`) over `Multi-Threaded`, `Threaded Prep`, or `Parallel Prep` until a measured worker-executed kernel exists. The first phase is profiling only, with no behavior-changing Mixin. Require matched runs with the same entity population, world/view/simulation distance, player actions, hardware, JVM, warm-up, duration, and profiler. Attribute p95 MSPT, worst ticks, allocations, packet volume, and client frame time separately.

If the scans are material, build a main-thread-only candidate targeting only the exact scan methods and prove cadence, cache invalidation, block changes, chunk unloads, landing/flight transitions, synced-state behavior, and subclass observability. If profiling does not show a material hotspot, do not create the third mod.

If profiling later proves a large pure kernel, add the executor/DTO design only after a purity audit, deterministic result tests, stale-result tests, queue saturation/rejection tests, shutdown/thread-leak tests, three-mod Mixin collision tests, and dedicated-server plus client boot tests. Never claim a numeric improvement from source inspection, compilation, Mixin application, or `Done` alone.

## Reporting

State `FEASIBLE_WITH_LIMITS` only when a specific safe kernel and compatibility path are identified. Otherwise use `NOT_RECOMMENDED` or `BLOCKED`. Separate diagnosis, candidate design, package/runtime correctness, behavioral equivalence, and measured performance. Preserve owner effect authority: acceptance does not authorize installation, release, publication, or live server changes.
