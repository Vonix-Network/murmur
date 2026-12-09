# Perf-shape changes break test mocks — audit them before declaring the wave done

When a perf-polish wave changes the *shape* of a call (page size, batch size,
eviction stride, prep-stmt count, retry count) — not just its speed — the
existing Mockito `verify(...)` calls and cap-assertion tests that were correct
against the OLD shape will fail against the new shape. This is a class of
pitfall that shows up every time a Vonix mod does a perf audit close-out.

## What to grep for BEFORE running `:core:test`

For every perf-shape change in the diff, do the corresponding grep in
`core/src/test/java/`:

| Change kind | Grep pattern | Fix |
|---|---|---|
| Paged DAO call now requests `PAGE_SIZE+1` | `dao.query.*eq(<oldPageSize>)` | Rewrite mock stubs + `verify(dao).query(any(), eq(<new>), eq(<new>))` |
| Eviction stride raised (`if (size > cap) evictOldest()` → `if (counter % STRIDE == 0)`) | `isLessThanOrEqualTo(<cap>)` in tests near the amortized structure | Update bound to `cap + STRIDE`; add `EVICT_STRIDE` constant used in test |
| Batched insert size raised | `verify.*insertBatch.*hasSize(<N>)` | Update expected size |
| Semaphore permits changed (fair→unfair, count change) | `Semaphore.*permits\|acquire()` in tests | Rare — usually behavior-invariant, but check |
| Prep-stmt cache added | `verify.*prepareStatement.*times(<N>)` | Cache means fewer prepare calls; expected count drops |
| Off-thread routing added (`ForkJoinPool.supplyAsync`, `worker.execute`) | Synchronous-only tests that assert immediate effects | Add `.join()` / `await()` / `Awaitility` |
| Backward-compat record constructor added | Positional-args instantiation in tests | Fine — that's exactly what backward-compat ctors exist for |

VG v1.3.1 X6 hit both #1 and #2 in a single commit:

- `RollbackEngineTest` — three tests mocked `dao.query(any(), eq(0), eq(2))`
  and `dao.query(any(), eq(2), eq(2))`. After the `PAGE_SIZE+1` change the
  code called `dao.query(..., eq(3))`, matching NO stub, returning `null`,
  breaking the pagination loop. Fix: rewrite every mock to `eq(pageSize+1)`
  and update the `verify(dao).query(...)` counterparts.
- `DamageHistoryTest.overflowEvictsOldest` — asserted
  `dh.size().isLessThanOrEqualTo(16)` after 20 inserts against a cap of 16.
  With `EVICT_STRIDE=64`, the map now sits at 20 (four over-cap inserts, no
  sweep yet) until the 64th over-cap insert. Fix: push `cap + STRIDE`
  inserts and assert `isLessThanOrEqualTo(cap + STRIDE)`.

## Add a `<Feature>AmortizationTest` alongside every amortized eviction change

For any change that switches from "sweep every event at cap" → "sweep every
Nth event at cap", ship a companion test that pins the new invariant:

1. Under-cap inserts NEVER trigger a sweep (`evictions() == 0`).
2. Sustained cap pressure keeps size bounded by `cap + STRIDE`.
3. A test constant guard-rails the `STRIDE` value (so someone changing it
   from 64 to 256 later gets a visible red).

Template shape:

```java
@Test
void steady_state_stays_bounded_by_cap_plus_stride() {
    int cap = 128;
    Structure s = new Structure(cap);
    for (int i = 0; i < cap * 10; i++) s.insert(distinctKey(i));
    assertThat(s.size()).isLessThanOrEqualTo(cap + Structure.EVICT_STRIDE);
    assertThat(s.evictions()).isGreaterThan(0L);
}

@Test
void under_cap_never_triggers_sweep() {
    Structure s = new Structure(64);
    for (int i = 0; i < 64; i++) s.insert(distinctKey(i));
    assertThat(s.evictions()).isZero();
}

@Test
void stride_matches_documented_constant() {
    assertThat(Structure.EVICT_STRIDE).isEqualTo(64);   // guard rail
}
```

## Sweep MUST evict at least STRIDE entries per call

The subtle bug: if you amortize the trigger (`if (counter % STRIDE == 0)
evictOldest()`) but the eviction itself only removes ONE entry per sweep,
the map grows linearly — every 64 events you evict 1, net gain 63.

Fix: batch-evict `EVICT_STRIDE` entries per sweep. Cheap way is a
fixed-size `PriorityQueue` with reverse ordering so `peek()` returns the
newest of your current picks, letting you replace with older entries as
you scan:

```java
int target = EVICT_STRIDE;
java.util.PriorityQueue<Map.Entry<K, Long>> topOldest =
    new java.util.PriorityQueue<>((a, b) -> Long.compare(b.getValue(), a.getValue()));
for (var e : map.entrySet()) {
    long ts = e.getValue().timestamp();
    if (topOldest.size() < target)          topOldest.add(Map.entry(e.getKey(), ts));
    else if (ts < topOldest.peek().getValue()) { topOldest.poll(); topOldest.add(Map.entry(e.getKey(), ts)); }
}
for (var e : topOldest) if (map.remove(e.getKey()) != null) evictions.incrementAndGet();
```

Same worst-case O(n) as the pre-amortization single-eviction sweep, but
now it's paid every N events instead of every event.

## Two-STRIDE amortization variant (primary+secondary sweep, capped)

Some memories don't fit the DamageHistory "one STRIDE-sized batch evict per
sweep" template because their eviction has two passes: a fast primary
(`removeIf` on a cheap predicate, e.g. half-TTL cutoff) that usually
finishes the job, and a fallback secondary "drop arbitrary entries" loop
when the primary can't get us under cap.

Left alone the secondary loop is O(overshoot) per sweep. Amortize by
capping BOTH the outer trigger AND the inner arbitrary loop:

```java
static final int HARD_EVICT_STRIDE       = 64;   // outer gate
static final int HARD_EVICT_ARBITRARY_CAP = 128; // inner cap

// caller
if (size() > maxEntries) {
    if ((hardEvictCounter.incrementAndGet() % HARD_EVICT_STRIDE) == 0L) {
        hardEvict(now);
    }
}

// hardEvict body
entries.entrySet().removeIf(e -> e.getValue().ts < halfTtlBoundary);   // primary
if (entries.size() <= maxEntries) return;
int dropped = 0;
var it = entries.entrySet().iterator();
while (entries.size() > maxEntries && it.hasNext() && dropped < HARD_EVICT_ARBITRARY_CAP) {
    it.next(); it.remove(); dropped++;
}
```

Amortized per-call bound becomes `O(HARD_EVICT_ARBITRARY_CAP / HARD_EVICT_STRIDE)`
scan steps regardless of `maxEntries`. Steady-state size can transiently
overshoot cap by up to `STRIDE + ARBITRARY_CAP` — the new test invariant is
`isLessThanOrEqualTo(cap + STRIDE + ARBITRARY_CAP)`, not the DamageHistory
`cap + STRIDE`.

Also: **remember to reset `hardEvictCounter` in `clear()`**. Otherwise a
reload leaves the counter mid-stride and the first over-cap insert after
`clear()` may fire a sweep sooner than the invariant claims. Add a
`clear_resets_evict_counter_so_next_storm_starts_fresh()` test case.

Worked example: VG v1.3.2 Y5 TntPrimeMemory.hardEvict. Legacy
`overCapEvictsOldestEntries` in TntPrimeMemoryTest asserted
`size <= cap`; had to be updated to the new `cap + STRIDE + ARBITRARY_CAP`
bound. This is a legitimate assertion update, not a test being weakened —
the tight quantitative bound moves into the new
`<Feature>HardEvictAmortizedTest` alongside a `stride_matches_documented_constant`
guard rail AND an `arbitrary_cap_matches_documented_constant` guard rail
(one guard rail per amortization constant).

## Lock-free fast-path via volatile-size snapshot

Related P1-class pattern: memories with a `ReentrantLock`-guarded map that
sit on a hot path where the empty case dominates (e.g. `FluidSourceMemory`
called every fluid tick, but only populated during bucket-empty events on a
griefed server). Every empty-case call was paying a full lock cycle + map
iterator alloc for nothing.

Fix: expose a `volatile int size` snapshot updated inside the lock at every
write site, and short-circuit the hot path on it OUTSIDE the lock:

```java
private volatile int size;   // published inside lock

public Record lookup(...) {
    if (worldId == null) return null;
    if (size == 0) return null;               // ⟵ lock-free fast path
    lock.lock();
    try {
        // ... existing logic ...
        if (anyRemoved) size = byPos.size();  // keep snapshot fresh
        return best;
    } finally { lock.unlock(); }
}

public void recordBucketEmpty(...) {
    lock.lock();
    try {
        // ... existing insert + eviction ...
        size = byPos.size();                  // publish new size
    } finally { lock.unlock(); }
}

public int size() { return size; }            // becomes lock-free too
```

Test contract to pin the win:

- Reflective check that the `size` field carries the `volatile` modifier.
- After N (say 10,000) empty `lookup()` calls, reflectively read the
  internal `ReentrantLock` and assert `!lock.isLocked() && !lock.hasQueuedThreads()`
  — direct evidence the fast-path is actually avoiding the lock.
- Consistency: after over-cap eviction OR TTL-driven opportunistic evict
  inside `lookup()`, the `size` snapshot must equal `byPos.size()`.

Worked example: VG v1.3.2 Y5 FluidSourceMemory. Measured 36 ns/op on empty
fast-path vs. baseline ~1-2 µs for a lock cycle — the ceiling in the CI
bench moves accordingly.

## Do NOT put UUID.randomUUID() inside the timed loop of a bench

SecureRandom-backed `UUID.randomUUID()` costs ~800 ns per call on modern
JVMs — dominates any sub-µs code-under-test measurement. Y5's TntPrimeMemory
bench first measured 3405 ns/op; hoisting UUID allocation out of the
measured loop dropped it to 805 ns/op with no code-under-test change.

Symmetric pitfall: pre-generating an array of N UUIDs and indexing into it
still allocates a `PrimeRecord` (or equivalent value class) per iteration if
the constructor is inside the loop. Hoist the value object too — the memory
under test rewrites the timestamp via a `withTimestamp(now)` method or
similar, so a single reused instance is safe:

```java
// good — one alloc outside timing window
TntPrimeMemory.PrimeRecord actor =
        TntPrimeMemory.PrimeRecord.player(UUID.randomUUID(), "P", now.get());

long t0 = System.nanoTime();
for (int i = 0; i < MEASURE_OPS; i++) {
    mem.record("w", i, 64, 0, actor);   // one hot call, no per-iter alloc
}
```

General rule for the `core/src/test/.../bench/` benches: nothing inside the
timed loop that (a) hits `SecureRandom`, (b) allocates a value class, (c)
calls `String.format`, or (d) takes a `ReentrantLock` when the code under
test's win is *avoiding* the lock. Everything hot goes above `System.nanoTime()`.

CI ceiling for bench `@Test` shims: pick something loose (Y5 uses 5000 ns/op
for a target of <100 ns/op amortized). The goal is "regressed back to
locked/O(n)" detection, not tight perf pinning — CI runners are noisy.

## Boot the test suite locally BEFORE committing

`./gradlew -PbuildProfile=coreonly :core:test` is 20 seconds and catches
the mock drift instantly. Don't rely on CI — the wave's `:core:build`
gate exercises tests too, but you want to iterate on the fixes while your
context is still hot, not queued behind a Gradle daemon restart.

For a wave with N perf-shape items, expect N-1 tests to break on the first
run. That's the norm, not a signal something went wrong. Update mocks +
bounds; re-run.

## Nested-record backward-compat constructor pattern

When you add a nested record field to an existing `record`
(`Database(..., Hikari hikari)`), Java does NOT auto-generate a
backward-compat constructor. Every downstream call that used the old
positional signature will fail to compile. Two ways to keep the compile
green:

1. **Compact constructor + explicit backward-compat overloads.** Add one
   overload per prior signature that delegates to the canonical form with
   the new field defaulted:

   ```java
   public record Database(String type, String file, String jdbcUrl,
                          String user, String password,
                          MigrationTarget migrationTarget, Hikari hikari) {
       public Database(String type, String file, String jdbcUrl,
                       String user, String password) {
           this(type, file, jdbcUrl, user, password, null, Hikari.defaults());
       }
       public Database(String type, String file, String jdbcUrl, String user,
                       String password, MigrationTarget migrationTarget) {
           this(type, file, jdbcUrl, user, password, migrationTarget, Hikari.defaults());
       }
   }
   ```

2. **Add a `defaults()` factory on the nested record.** Callers/tests that
   want the safe default don't have to remember `Hikari.defaults()` vs a
   fresh `new Hikari(10, 30_000L, 1_800_000L, 0L)` — they compose from
   `defaults()` and only override what they care about.

Also add a `ConfigLoader` backfill: on-disk configs predating the field
deserialize with `null` for the nested record; replace with `defaults()`
BEFORE `validate()` runs so validation sees the intended shape. See
`references/java-record-schema-migration.md` for the full seven-site
edit map; the nested-record case adds two more sites: `ConfigLoader`
backfill AND the `validate()` block for the new record's own invariants.

## Symptom: tests fail after a perf wave, diff LGTM to eyeballs

Trace: the perf wave changed a *shape*. The tests were correct against
the old shape. Run the grep table above, then either:

- Update the mock/bound to match the new shape (most cases — the test
  was pinning the old behavior which is now wrong).
- Revert the perf change if the test is asserting an invariant you
  didn't mean to break (rare — usually the perf change is intentional
  and the test just needs updating).

Never blindly delete the failing test or `@Disabled` it. The whole
point of the mock is to pin the shape; the fix is to re-pin at the
new shape with a comment naming the wave (`// v1.3.1 X6 (P3-6): ...`).
