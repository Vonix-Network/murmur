# v1.3.0 W3 — Explosion off-thread join, EventGate fast-path, RC/container P2 cleanups

Wave notes for the audit-hot-path pass that landed on `feature/v1.3.0-integration`
(base `43efe77`, commit `53b253f`). Load when doing any future work that touches
`onExplosionDetonate`, `EventGate`, container snapshot bookkeeping, or the
`FabricMixinBridge.explosion` path — the API-drift and thread-safety notes here
are more current than the older Explosion notes in `vg-1.3.0-w5-explosion-rollback-fidelity.md`.

## Findings the wave addressed

- **P0** `onExplosionDetonate` per-block work on server thread: 5,000-block TNT
  chain = 5k `ServerLevel.getBlockState(pos)` chunk reads + 5k
  `Registry.BLOCK.getKey(...).toString()` String allocs + 5k
  `StringBuilder.append(x:y:z=id)` steps, all synchronously on the tick.
- **P2** Silent 4 KiB truncation via `if (sb.length() > cap) break;` after a
  hard 4096 cap — large explosions lost audit rows.
- **P2** `onRightClickBlock` read `BlockState` twice per RC (container
  detection + CLICK submit).
- **P2** `cleanupContainerSnapshots` scanned the full `CONTAINER_SNAPSHOT_AT`
  map on every container open (O(n) per open regardless of what expired).
- **P1** `EventGate.shouldLog` ran the full hook chain (PerWorldEventHook,
  BlacklistFileHook, PreLogEventHook) per submit even for mixin-authored
  events that no external mod would legitimately veto.

## Reusable design patterns

### Off-thread StringBuilder join for large affected-block lists

Introduced `core.event.ExplosionJoinWorker` (see the source, ~200 LOC). Shape:

```
Server thread (unchanged):
  loop affected → capture (x[], y[], z[], resolvedBlockId[]) into pooled
    ThreadLocal<ExplosionScratch> arrays; call getBlockState + Registry lookup
    inline — those are NOT documented as thread-safe on ServerLevel.

Worker thread (VonixGuardian-ExplosionJoin daemon):
  StringBuilder join, chunked to MAX_ENTRIES_PER_CHUNK (96) entries per row,
  each row an independent EXPLOSION Action sharing (center, sourceTag, actor).
  Then EventSubmitter.submitExplosion(...) → queue.
```

Key decisions we locked in with tests:

- **`ServerLevel.getBlockState` stays on the server thread.** Prism, Ledger,
  and CoreProtect all agree it's not thread-safe. The win still lands (94.24 %
  measured) because the `StringBuilder` join and queue enqueue dominate.
- **Pooled `ThreadLocal<ExplosionScratch>`** with grow-by-doubling `int[]` +
  `String[]`. One per server thread. Steady-state cost: ~4 KiB idle.
- **Chunked rows are storage-transparent** — W5's rollback iterates the
  affected-list per row, so N chunks = N restore iterations. No schema
  change, no parser change.
- **`ExplosionJoinWorker` constructor** takes an `ExecutorService` (default:
  single-thread daemon). Tests pass a `SameThreadExecutor` to observe the
  join synchronously; the async test uses a `CountDownLatch` to prove the
  caller returns before the submit fires.

### EventGate two-list fast-path (standard vs internal hooks)

Reusable shape for any future gate work where an event class is known to be
un-vetoable by external policy:

```java
private final List<EventHook> hooks         = new CopyOnWriteArrayList<>();  // standard
private final List<EventHook> internalHooks = new CopyOnWriteArrayList<>();  // opt-in
private volatile long internalBypassCount;

public boolean shouldLog(Action a) {
    // ... kill-switch, type toggle, blacklists ...
    boolean mixinSourced = MixinHotEventFilter.isMixinSourced(a.sourceTag());
    List<EventHook> chain = mixinSourced ? internalHooks : hooks;
    if (mixinSourced) internalBypassCount++;
    for (EventHook h : chain) {
        Decision d = h.test(a);
        if (d == ACCEPT) return true;
        if (d == DENY)   return false;
    }
    return true;
}
```

`addInternalHook(EventHook)` is the opt-in for observers that genuinely need
mixin-event visibility (e.g. a diagnostic rate meter). Standard operator
hooks stay on `addHook(...)` and never see mixin-sourced actions.
`internalBypassCount()` is a diagnostic counter that `/vg status` can
surface later without further wiring.

### `cleanupContainerSnapshots` amortization

Loader-side pattern applied consistently across 4 Forge/NeoForge cells and
4 Fabric bridges:

```java
private static final AtomicInteger CONTAINER_CLEANUP_TICK = new AtomicInteger();
private static final int CONTAINER_CLEANUP_EVERY = 32;  // power-of-two so we can mask

private static void cleanupContainerSnapshots() {
    // Fast-path: bounded over-cap eviction ALWAYS runs (never grow unbounded).
    while (SNAP.size() > MAX_CONTAINER_SNAPSHOTS) {
        evictOldestContainerSnapshot();
    }
    // Amortized: full TTL scan only every N opens.
    int tick = CONTAINER_CLEANUP_TICK.incrementAndGet();
    if ((tick & (CONTAINER_CLEANUP_EVERY - 1)) != 0) return;

    long cutoff = System.currentTimeMillis() - SNAP_TTL_MS;
    SNAP_TIME.entrySet().removeIf(...);
}
```

Two invariants worth locking in tests:

- 100 opens run TTL scan ≤ 4 times (ceil(100/32)), not 100.
- Over-cap eviction fires on the very first open regardless of counter phase.

Tested via a portable pure-Java `Model` mirror in
`ContainerCleanupAmortizationTest` — no loader deps required.

### `onRightClickBlock` BlockState dedup

Two-hit pattern (`ev.getBlockEntity` before, `getBlockState` after) collapsed
into one read reused across both check + submit. The `is-this-a-container`
gate uses:

```java
state.getBlock() instanceof net.minecraft.world.level.block.EntityBlock
```

**not** `state.hasBlockEntity()` — that method doesn't exist on 1.18.2's
`BlockState`. `EntityBlock` is stable across all four MC versions and gates
the BE-map lookup equivalently.

## API-drift found this wave (extend the loader-glue table)

The existing loader-glue diff table in the main skill body didn't cover
`ExplosionEvent.Detonate` or `BlockState` container-entity checks. What we
actually landed:

| Symbol / API                                       | 1.18.2 Forge                                    | 1.19.2 Forge                                                        | 1.20.1 Forge                                       | 1.21.1 NeoForge                                    |
|----------------------------------------------------|-------------------------------------------------|---------------------------------------------------------------------|----------------------------------------------------|----------------------------------------------------|
| `ExplosionEvent.Detonate` level accessor           | `ev.getWorld()`                                 | `ev.getLevel()`                                                     | `ev.getLevel()`                                    | `ev.getLevel()`                                    |
| Attribution: WorldKey.of(...) argument             | `ev.getWorld()`                                 | `(Level) ev.getLevel()`                                             | `(Level) ev.getLevel()`                            | `(Level) ev.getLevel()`                            |
| Explosion source entity                            | `getSourceMob()` (LivingEntity)                 | `getExploder()` (Entity)                                            | `getDirectSourceEntity()` (Entity)                 | `getDirectSourceEntity()` (Entity)                 |
| Explosion center                                   | `Vec3 c = getPosition(); new BlockPos(c)`       | `Vec3 c = getPosition(); new BlockPos((int) floor(c.x), ...)`       | `Vec3 c = getPosition(); BlockPos.containing(c)`   | `BlockPos.containing(getExplosion().center())`     |
| `PlayerInteractEvent.RightClickBlock` player       | `ev.getPlayer()`                                | `ev.getEntity()`                                                    | `ev.getEntity()`                                   | `ev.getEntity()`                                   |
| RightClick level accessor                          | `ev.getWorld()`                                 | `ev.getLevel()`                                                     | `ev.getLevel()`                                    | `ev.getLevel()`                                    |
| `BlockState.hasBlockEntity()`                      | **absent** — use `Block instanceof EntityBlock` | present                                                             | present                                            | present                                            |

Portable gate: `state.getBlock() instanceof net.minecraft.world.level.block.EntityBlock`
works in all four cells.

## 8-cell migration discipline reminders

- **Sanity-check API drift BEFORE writing the Python script.** I burned a
  build round-trip on this wave because I wrote the script assuming 1.19.2 =
  1.20.1 API surface. `git show HEAD:<path>` the analogous method in one cell
  from EACH major version (`1.18.2`, `1.19.2`, `1.20.1`, `1.21.1`) before
  writing the replacement template. The `vonixguardian-development` skill's
  MC-version registry API table is invariant-checking discipline that applies
  here too — extend it before mirroring.
- **Structural anchors > exact-string anchors.** For F/NF cells the reliable
  anchor pattern is `re.compile(r'@SubscribeEvent\n    public static void '
  + methodName + r'\(...\).*?\n    \}\n', re.DOTALL)` — spans the whole
  method body including trailing `} catch (Throwable t)` block. Non-greedy is
  mandatory so the regex stops at the method's own closing brace.
- **Test the regex on the canonical cell first** (NeoForge 1.21.1 in this
  repo — most recent API surface). Then run the script on the other 3.
- **Keep the migration script in the tree** under `scripts/w3-*.py` so the
  next reviewer can see exactly what changed and re-run if needed. This wave
  shipped two: `scripts/w3-migrate-forge-cells.py` (3 Forge cells) and
  `scripts/w3-migrate-fabric-bridges.py` (4 Fabric cells).

## Fabric-side Guardian lookup

`FabricMixinBridge.java` on all four cells uses:

```java
network.vonix.guardian.core.Guardian g = VonixGuardianFabric.guardian();
if (g == null) return;
```

`FabricBootstrap` does NOT expose a `static Guardian` field. Every Fabric cell
routes through `VonixGuardianFabric.guardian()` (static method with a
volatile-backed field set by the bootstrap on `SERVER_STARTING`). New static
methods on the bridge should follow the same pattern — resolve the facade at
call time, null-check, no captured references at class-init.

## Regression coverage shape

For a wave that touches loader cells but does core-side surgery, the test
package layout that worked:

```
core/src/test/java/network/vonix/guardian/core/
  event/
    ExplosionJoinWorkerTest.java         # sync + async proof, chunking, sentinel defaults
    EventGateFastPathTest.java            # standard vs internal chain routing
    ContainerCleanupAmortizationTest.java # portable model mirror (no MC deps)
  rollback/
    ExplosionAffectedListChunkedParsingTest.java
  bench/
    BenchExplosionAffectedListJoin.java       # main-runnable
    BenchExplosionAffectedListJoinTest.java   # CI shim locking ≥90% reduction
```

**Portability trick for loader-side code:** when the loader-side logic is a
small counter/dispatch pattern (like the container amortization), mirror it
as a pure-Java `Model` class inside the test file itself. Test the model, not
the real cell — the pattern is what matters, not the surrounding MC types.

**Full `EventSubmitter` no-op stub inline in the test file** — the interface
has 38 `submit*` methods but you only care about one. Package-private
`NoopEventSubmitter` at the bottom of the test file overrides them all as
`{}` and lets you subclass for the specific submit you care about
(`RecordingExplosionSubmitter extends NoopEventSubmitter { @Override submitExplosion(...) }`).
Don't try to build a general shared test stub — it drifts every time the
interface widens (see `FireGuardHarness.Recording` which is already
out-of-date w.r.t. `submitClick`).

## Bench discipline

- `main`-runnable + JUnit shim. `main` prints human-readable output; the shim
  asserts the reduction target and locks it in CI.
- **Both paths use the SAME input data** — build the fixture arrays once,
  reuse for old-path + new-path.
- **Warmup separately for each path.** 10 warmup + 200 measured is enough
  to observe the win at 5,000 affected blocks per explosion.
- **Wait for the async worker to drain before returning `Result`.**
  Otherwise the JVM can shut down mid-submit and the last chunks race the
  test tear-down. Simple `while (count < atLeast) Thread.sleep(1)` with a
  30 s deadline is sufficient.
- **Don't measure bytes allocated** for off-thread wins — the interesting
  axis is caller-thread wall time, since that's what freezes the tick.

## Numbers we shipped

```
BenchExplosionAffectedListJoin (200 explosions × 5000 blocks)
  OLD (server thread join):  11,390,948 ns caller wall time (avg 56,954 ns / explosion)
  NEW (off-thread join):        655,589 ns caller wall time (avg  3,277 ns / explosion)
  Server-thread wall-time reduction: 94.24 % (target ≥ 90 %)
```

Regression tests: 23 new cases across 5 files, all passing on
`:core:build`. Loader-cell builds green: Forge 1.18.2 / 1.19.2 / 1.20.1
(JDK 17) + NeoForge 1.21.1 (JDK 21).

## What NOT to change here

- **Do not move `ServerLevel.getBlockState` off the server thread.** It is
  not documented thread-safe. Test coverage assumes the current shape;
  changing it silently is a correctness regression waiting to bite.
- **Do not raise `MAX_ENTRIES_PER_CHUNK` above ~120.** Worst-case per-entry
  footprint is ~40 chars; at 120 that's 4800, over the VARCHAR(4096) cap.
  96 gives comfortable headroom for oddly-long modded block IDs.
- **Do not fold `internalHooks` into `hooks` "just for symmetry".** The
  whole point of the split is that mixin-sourced events skip standard
  policy — the two lists are semantically distinct hook chains, not
  variants of the same one.
- **Do not remove the scratch pool's `ThreadLocal` in favor of a queue-per-
  explosion allocation.** The scratch pool is why the server thread returns
  in µs rather than allocating three fresh arrays per detonation.
