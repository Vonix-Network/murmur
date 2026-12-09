# VG v1.3.0 W2 — Server-thread allocation cuts

Field notes from shipping the v1.3.0 W2 wave: three durable patterns for
cutting allocations on the `Guardian.submit(...)` hot path plus one wave-close
recipe (folding a sibling wave's Guardian-level policy check into the gate).

## The three allocation patterns

### 1. ThreadLocal scratch builder + `reset()`

Applies whenever you have a `SomethingBuilder` allocated per event on a
server-thread hot path (piston farm, fire spread, entity spam, hopper chains
— hundreds of thousands of allocations per second on modded shards).

**Shape:**

```java
// In the builder class — add a reset() that clears every field back to
// freshly-constructed state. Every field, not just the "important" ones —
// missed fields become cross-event corruption under mixed-load bursts.
public SomethingBuilder reset() {
    this.id = -1L;
    this.timestamp = null;
    // ... every field, back to freshly-constructed defaults ...
    return this;
}

// In the class that owns the seed(...) call —
private static final ThreadLocal<SomethingBuilder> SCRATCH =
        ThreadLocal.withInitial(SomethingBuilder::new);

// Package-visible accessor so regression tests can assert per-thread stability.
static SomethingBuilder scratchBuilderForCurrentThread() {
    return SCRATCH.get();
}

private SomethingBuilder seed(...) {
    return SCRATCH.get().reset()
        .type(type)
        .actorUuid(actorUuid)
        ...;
}
```

**Tradeoff to document in Javadoc.** The immutable payload `build()` produces
is still fresh per submit — you're only recycling the mutable scratch, which is
the amortizable half. Steady-state memory: one builder instance per producer
thread (server thread + maybe an AI executor + a few async producers on a
Minecraft server = ~8 × <200 bytes).

**Regression test template.** `ActionBuilderPoolingTest` in this repo has three
tests worth cargo-culting:

1. `resetClearsEveryField()` — populate every field, `reset()`, then rebuild
   with only required fields and assert every optional is back to default.
   Catches a missed field in `reset()`.
2. `pooledBuilderProducesSameActionAsFreshBuilder()` — two back-to-back
   build/reset cycles on the same builder produce byte-identical outputs to
   two fresh builders. Proves pooling is transparent.
3. `tenThousandCyclesOnPooledBuilderRemainStable()` — 10k reset/populate/build
   cycles, each compared against a fresh builder. Catches accumulated leak.

### 2. Pre-populated ConcurrentHashMap at boot

Applies whenever `computeIfAbsent(key, k -> new Counter())` sits on a
hot-path. Even after the first-touch, the lambda still gets captured on every
call and JIT has to prove the key exists to elide the allocation — you can't
count on that in a Minecraft server JVM where escape analysis is fragile.

**Shape:**

```java
// Enum-keyed map — seed with every enum value at construction.
private final ConcurrentHashMap<String, LongAdder> counterByType = new ConcurrentHashMap<>();

public MyQueue(...) {
    // v1.3.0 W2: pre-populate at boot so hot path is plain map.get()
    for (ActionType t : ActionType.values()) {
        counterByType.put(t.name(), new LongAdder());
    }
    counterByType.put(UNKNOWN_TYPE_KEY, new LongAdder()); // sentinel for null/synthetic
}

public void submit(Action a) {
    String typeKey = a.type() == null ? UNKNOWN_TYPE_KEY : a.type().name();
    LongAdder counter = counterByType.get(typeKey);
    if (counter == null) {
        // Defensive fallback for out-of-band synthetic action types (tests,
        // future extensions). Shipped code never hits this branch.
        counter = counterByType.computeIfAbsent(typeKey, k -> new LongAdder());
    }
    counter.increment();
}
```

**Snapshot compatibility.** If pre-1.3 callers relied on the map only holding
"touched" keys, filter zeros in the public snapshot methods:

```java
for (var e : counterByType.entrySet()) {
    long v = e.getValue().sum();
    if (v > 0L) snap.put(e.getKey(), v);   // preserves pre-1.3 semantics
}
```

**Regression test template.** `BatchedAsyncWriteQueueNoComputeIfAbsentTest`:

1. **Pre-population size assertion.** Immediately after construction,
   `size == enum.values().length + sentinelCount` and every counter is 0.
2. **Identity check across a burst.** Capture the counter instance for a
   specific key BEFORE the burst; after N submits, `map.get(key)` returns the
   SAME object (`assertThat(...).isSameAs(before)`) — proof that no new key
   was inserted on the hot path.

### 3. De-boxed throttle map: `Map<String, Long>` → `ConcurrentHashMap<String, AtomicLong>`

Applies to any per-key "last time this fired" throttle. The naive
`map.put(key, now)` autoboxes a fresh `Long.valueOf(now)` on every call —
several MB/s of short-lived garbage on entity-heavy shards.

**Shape:**

```java
private static final Map<String, AtomicLong> SPAWN_LIMIT = new ConcurrentHashMap<>();
private static final long SPAWN_LIMIT_MS = 1_000L;

// Hot path:
AtomicLong last = SPAWN_LIMIT.get(type);
if (last == null) {
    AtomicLong fresh = new AtomicLong(now);
    AtomicLong prev = SPAWN_LIMIT.putIfAbsent(type, fresh);
    if (prev != null) prev.set(now);   // lost the race — update the winner
} else {
    if (now - last.get() < SPAWN_LIMIT_MS) return;   // throttled
    last.set(now);
}
```

**Do it in all 8 cells at once.** SPAWN_LIMIT lives per-cell — use the 8-cell
Python recipe from the main skill (structural anchor on the exact declaration
lines). Pattern was byte-identical across all 8 cells in W2.

**Regression test template (`SpawnLimitDeBoxTest`).** Because SPAWN_LIMIT is
cell code (core can't see it), pin the *pattern* in a core test that models
the throttle:

1. **AtomicLong instance identity across 10k updates** — after 10k in-place
   `set(now)` calls, `map.get(type)` returns the same object first inserted.
   If code regressed to `map.put(type, Long.valueOf(now))`, the value would be
   replaced every time.
2. **Distinct types → distinct AtomicLong instances**, remaining stable
   across bursts.
3. **Throttle window still holds** — first-touch never throttles; within
   `SPAWN_LIMIT_MS` throttles; past the window doesn't.

## Bench template: `BenchGuardianSubmitAllocation`

Main-runnable, no JMH dep. Measures old vs new allocation for a hot-path
submit shape. Key techniques:

- **10k warmup + 100k measurement** so the JIT has compiled both paths.
- **Wall-time + allocated bytes**. Bytes via HotSpot's
  `com.sun.management.ThreadMXBean.getThreadAllocatedBytes(long)`, loaded
  reflectively so the bench compiles on non-HotSpot JVMs.
- **Volatile sink field** to prevent DCE:
  `SINK = a.type().id() ^ a.x();`
- **Reflective HotSpot probe** — returns `-1L` when unavailable, harness
  falls back to a wall-time-only threshold. Never hard-depend on `com.sun.*`.

Measured on the W2 landing (100k iterations, HotSpot 21):
```
OLD:   100000 submits in 29.5M ns (17.6 MB allocated)
NEW:   100000 submits in 18.7M ns ( 8.8 MB allocated)
Wall-time reduction:  36.6%
Alloc-bytes reduction: 50.0%
```

The 50 % allocation drop matches the W2 dispatched target exactly. Wall-time
gains a bit less because the immutable payload allocation half is unchanged.

**Bench runner recipe.** No `gradle test` invocation runs a `public static
void main` class. Build a classpath and shell out:

```bash
# Init script prints the runtime classpath.
cat > /tmp/print-cp.gradle << 'EOF'
allprojects {
    afterEvaluate { project ->
        if (project.name == 'core') {
            project.task('printBenchClasspath') {
                doLast {
                    def cp = (project.sourceSets.main.runtimeClasspath +
                              project.sourceSets.test.runtimeClasspath)
                        .files.collect { it.absolutePath }.join(':')
                    println "CP:${cp}"
                }
            }
        }
    }
}
EOF
CP=$(./gradlew -q -PbuildProfile=coreonly -I /tmp/print-cp.gradle \
        :core:printBenchClasspath 2>&1 | grep '^CP:' | sed 's/^CP://')
java -cp "$CP" network.vonix.guardian.core.bench.BenchGuardianSubmitAllocation
```

## Wave-close recipe: fold a sibling wave's `NOTE(W2)` predicate into the correct owner

W4 had put a mixin-hot-events kill-switch predicate directly in
`Guardian.submit` with a `NOTE(W2)` marker saying "W2 should fold this into
EventGate as a proper hook so `shouldLog(a)` can bail before hook-chain
traversal." Executed cleanly:

1. **Move the predicate to the gate constructor field cache.** Add a
   `private final boolean mixinHotEventsEnabled;` on EventGate that reads
   `cfg.mixinHotEvents()` once. A config reload rebuilds the gate (see
   `Guardian#reloadConfig`) — no volatile needed, no drift.
2. **Short-circuit at the TOP of `shouldLog`**, before `typeEnabled`,
   blacklist lookups, and hook-chain traversal. The whole point of a
   load-shedding kill-switch is O(1) response.
3. **Remove the import + delete the caller-side check + delete the NOTE.**
   Guardian.submit becomes: null check → `gate.shouldLog(a)` → increment/queue.
   Simpler surface.
4. **New regression test** (`MixinHotEventsGateTest`) with 5 cases:
   `#fire`/`#natural`/`#dispenser` all dropped; non-mixin tags still log;
   kill-switch=`true` passes everything.

Behaviour is identical — the regression test verifies. Sibling waves' NOTEs
that mark "owner X should fold this into their pass" are cheap TODO markers
worth honouring at wave-close time.

## Version-bump-owner wave gotchas

W2 was designated version-bump owner (its commit lands v1.3.0). Reminders
that would have burned time otherwise:

- **`GuardianAPI.PLUGIN_VERSION` is a `String` literal**, not read from
  gradle.properties. Bump BOTH. Grep confirms no test hardcodes the literal
  in this repo (would have needed an update if it did — this pattern last
  bit us on `VonixGuardianAPITest` for the 1.2.0→1.2.1 emergency bump).
- **CHANGELOG `## [1.3.0]` section covers the FULL wave**, not just W2.
  Even when W2 is only 3 of 6 workstreams, the release commit's CHANGELOG
  entry documents W1a/b/c/W2/W4/W5 together — release notes are one entry,
  not five.
- **The `core:test` task has occasional timing-flaky tests.** A `--rerun-tasks`
  pass immediately after confirms whether a failure is real. If the retry
  passes, it's flaky, not a regression — proceed. If flaky tests are named,
  add them to the standing skill so future waves know not to panic.

## When to reach for this reference

- Any wave B/C/... follow-up on allocation cuts on Guardian.submit or
  BatchedAsyncWriteQueue.
- Any future wave that adds a boolean toggle + sourceTag prefix pipeline
  (same `MixinHotEventFilter` shape).
- Any per-cell throttle map introduction (SPAWN_LIMIT was one; there will
  be others — burn cooldowns, chunk-populate throttles).
- Any wave-close "fold sibling wave's NOTE(WN)" cleanup.
