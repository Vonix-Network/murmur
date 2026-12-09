# Canonical VG Idioms (locked patterns across all loader cells)

Patterns that MUST be preserved verbatim when adding new handlers or
touching existing ones. Deviating from these has cost real perf
regressions in prior waves.

## 1. CommandEvent server-side gate

Any `@SubscribeEvent` handler taking a `CommandEvent` (both
`net.minecraftforge.event.CommandEvent` and
`net.neoforged.neoforge.event.CommandEvent`) MUST gate on both:

```java
CommandSourceStack src = res.getContext().getSource();
if (src == null || src.getLevel() == null) return;
if (src.getServer() == null || !src.getServer().isSameThread()) return;
```

Why:
- `CommandEvent` fires on **both logical sides** on integrated
  singleplayer. Without the `getLevel() != null` guard the client-side
  dispatch NPEs on `WorldKey.of(...)` and gets swallowed by our
  try/catch — silent audit drop.
- Off-thread mixin injectors (Sinytra Connector has been observed
  doing this on NeoForge 1.21.1) can race the submitter. The
  `isSameThread()` check keeps the handler on the server tick.

Applied to: `onCommand`, `onCommandFillSetblock`, and any future
CommandEvent handler.

## 2. `/vg config set` and other blocking-IO commands: off-thread pattern

Blocking IO on the server tick (YAML save, DB write, re-parse) MUST
route through `WORKER.submit(...)` with result reporting hopping back
via `server.execute(...)`:

```java
// Validation stays on server thread — synchronous error surface.
try {
    next.validate();
} catch (Exception e) {
    LOG.warn(Guardian.MARKER, "Config set validation failed", e);
    send(src, ChatRenderer.error(g.theme(), "..."));
    return 0;
}
final GuardianConfig finalNext = next;
final java.nio.file.Path finalPath = path;
final MinecraftServer server = src.getServer();
WORKER.submit(() -> {
    try {
        ConfigLoader.save(finalPath, finalNext);
        Guardian.ReloadResult r = g.reloadConfig(finalPath);
        if (server == null) return;
        server.execute(() -> {
            // Success / partial-failure reporting on server thread.
            send(src, ChatRenderer.success(...));
        });
    } catch (Exception e) {
        LOG.warn(Guardian.MARKER, "... failed", e);
        if (server != null) {
            server.execute(() -> send(src, ChatRenderer.error(...)));
        }
    }
});
return 1;   // return immediately; async result reported via chat later
```

Why this shape:
- `WORKER` is the shared 2-thread `Executors.newFixedThreadPool(2, ...)`
  that already handles `/vg lookup`, `/vg rollback`, `/vg migratedb`.
  Reusing it costs zero new resources.
- Theme resolution (`g.theme()`) and `send(src, ...)` touch Level
  state which is single-threaded — MUST hop back via
  `server.execute`.
- Validation is CPU-only; keep it inline so validation errors
  return synchronously with the correct exit code.

## 3. NATURAL_BLOCK_CACHE key — always `record NaturalKey`

Never encode `(worldId, x, y, z)` into a packed long. The pre-1.3.6
scheme (`(worldId.hashCode() << 32) ^ (x << 38) ^ (y << 26) ^ z`)
had shift overlap causing spawn-region collisions.

Correct:
```java
private record NaturalKey(String worldId, int x, int y, int z) { }
private static final Map<NaturalKey, String> NATURAL_BLOCK_CACHE = ...;
private static NaturalKey naturalCacheKey(String worldId, BlockPos pos) {
    return new NaturalKey(worldId == null ? "" : worldId,
            pos.getX(), pos.getY(), pos.getZ());
}
```

## 4. Hopper tracker per-level structure — LinkedHashSet + per-level lock

Never use `ConcurrentLinkedDeque<Long>` for the per-level tracked
hopper set — `remove(Object)` is O(n). Correct shape:

```java
private static final Map<String, java.util.LinkedHashSet<Long>> HOPPER_POS_BY_LEVEL =
        new ConcurrentHashMap<>();
private static final Map<String, Object> HOPPER_LOCK_BY_LEVEL = new ConcurrentHashMap<>();

private static Object hopperLockFor(String worldId) {
    return HOPPER_LOCK_BY_LEVEL.computeIfAbsent(worldId, w -> new Object());
}
```

All mutations to the set MUST be under `synchronized (hopperLockFor(worldId))`.
The sampler drains a bounded snapshot (`HOPPER_SAMPLE_PER_TICK`)
under lock, then processes outside, then re-adds survivors under lock.

## 5. MutableBlockPos reuse for /fill and /setblock loops

Never allocate `new BlockPos(x, y, z)` inside a loop bounded by
`FILL_MAX_REGION_BLOCKS = 32,768`. Correct:

```java
BlockPos.MutableBlockPos scratch = new BlockPos.MutableBlockPos();
for (int y = ...; y <= ...; y++)
  for (int z = ...; z <= ...; z++)
    for (int x = ...; x <= ...; x++) {
        BlockState st = level.getBlockState(scratch.set(x, y, z));
        // ... use st, do not retain scratch
    }
```

`Level.getBlockState(BlockPos)` reads the coords immediately and
returns a shared BlockState — no need for an immutable position.

## 6. Amortized eviction stride pattern

For memory caches on the server tick, the canonical amortization
shape is:
- `EVICT_STRIDE` / `HARD_EVICT_STRIDE = 64` (once per 64 over-cap inserts)
- `HARD_EVICT_ARBITRARY_CAP = 128` (bound the arbitrary-drop pass)
- `SWEEP_STRIDE = 32` (max entries walked per amortized sweep)

Never share a sweep `Iterator` across threads via `volatile` — it's
CME-racy. Guard the cursor with a dedicated small-scope `sweepLock`
(NOT the storage lock) and catch `ConcurrentModificationException`
defensively as a safe under-sweep. See
`core/attribution/TntPrimeMemory.java` for the reference implementation.
