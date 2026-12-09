# VonixGuardian v1.2.6 TODO-cleanup pass — field notes (2026-07)

Context: WeedMeister asked "Make sure EVERYTHING is completed we should have no functionality gaps or stuff marked 'todo'" and followed with "update version accordingly you only need to test build in the end to save time and tokens." That is a repeatable pass shape. Codify it here.

## Pass shape (workflow preference)

TODO-cleanup passes have a specific rhythm:

1. **One-shot audit** first, before touching anything:
   ```bash
   grep -rn "TODO\|FIXME\|XXX" --include='*.java' core/src/main mc-*/*/src/main/java
   grep -rn "TODO\|FIXME\|XXX" --include='*.md' <docs paths>
   ```
   Classify hits into: (a) live/actionable, (b) shipped-in-a-later-wave (stale label), (c) not code (`@code TODO` in javadoc, TODO.md doc file, CHANGELOG history).

2. **Resolve, don't delete.** For (a) implement the fix. For (b) relabel the comment as `HISTORY(<wave>): ... (delivered <wave>)` — never just delete the explanation, future audits benefit from the "why this looks like a gap but isn't" note. Grepping `TODO|FIXME|XXX` after the pass must return 0 in main sources.

3. **Bump version at the END, not incrementally.** Change `gradle.properties#mod_version`, `GuardianAPI.PLUGIN_VERSION`, and CHANGELOG in one atomic step after all code changes land. The user does not want to see per-fix version bumps.

4. **One build test at the end.** `:core:build` (runs 500+ tests) + `-PbuildProfile=forgeonly` aggregate of the 4 shippable cell jars. Do NOT run incremental builds after each fix — the user has been explicit: "test build in the end to save time and tokens." Compile-only during the run only if debugging a specific error.

5. Fabric cells intentionally not built locally; rely on structural byte-parity with sibling forge/neoforge builds and CI. This is a pre-existing constraint (fabric-loom 1.7.4 aggregate config bug) — do not re-litigate it.

## Concrete techniques from v1.2.5 → v1.2.6

### The "parked TODO on a public API method" anti-pattern

`GuardianAPI.queueLookup(worldId, x, y, z)` shipped in v1.2.0 as `public` but always returned `List.of()` with a `TODO(v1.2.x): BatchedAsyncWriteQueue does not currently expose a pendingSnapshot()`. This is the wrong shape: a public API method that unconditionally returns empty is a functionality gap disguised as a completed feature.

**Fix pattern:** if adding a public API method depends on an internal accessor that doesn't exist yet, add the accessor *in the same commit*. Never merge a stub public method with a parked TODO.

The fix here:

```java
// core/queue/BatchedAsyncWriteQueue.java
public List<Action> pendingSnapshot() {
    return List.copyOf(queue);   // ArrayBlockingQueue copy — non-draining
}
```

then

```java
// core/api/GuardianAPI.java
List<Action> pending = guardian.queue().pendingSnapshot();
for (Action a : pending) {
    if (!worldId.equals(a.worldId())) continue;
    if (a.x() != x || a.y() != y || a.z() != z) continue;
    out.add(a);
}
```

Regression test: `GuardianAPIExtendedTest.queueLookup_filters_pending_queue_snapshot` — pauses the queue, submits both matching and non-matching actions, asserts the filter isolates the matching one.

### The `setPaused` pause-race

Naive implementation:
```java
public void setPaused(boolean p) { this.paused = p; }
```

Bug: worker thread is already parked in `queue.poll(pollMs, TimeUnit.MILLISECONDS)` when `setPaused(true)` fires. It wakes on next arrival, pulls the head, drains, THEN the next loop iteration observes `paused=true`. So the first N post-pause submits still get drained. `pendingSnapshot()` looks empty even though the operator paused the queue and submitted work.

**Fix:** interrupt the worker on the paused transition, and add a paused-check at the top of the worker loop that sleeps instead of polling:

```java
public void setPaused(boolean p) {
    boolean wasPaused = this.paused;
    this.paused = p;
    if (p && !wasPaused && !shutdown) {
        worker.interrupt();   // wake it out of poll()
    }
}

// in runWorker():
if (paused && !shutdown) {
    try { Thread.sleep(pollMs); } catch (InterruptedException ignored) {}
    if (shutdown) break;
    continue;   // do NOT drain the ring buffer while paused
}
Action head = queue.poll(pollMs, TimeUnit.MILLISECONDS);
```

`shutdown` always overrides `paused` so `drainAndFlush()` still completes at close time. Existing `submit_whenFull_incrementsDroppedCounter` test (which parks the sink to fill the ring buffer) still passes because that test never sets `paused`.

**Diagnostic contract:** "paused = pipeline frozen" — `/vg consumer pause` + `queueLookup` MUST see the in-flight tail. If a future refactor breaks this contract, it also breaks the API method.

### `p:x,y,z` QueryParser token + `parseRadiusTok` interaction

Added to `core/query/QueryParser.java`:

```java
case "p" -> parsePositionTok(tok, value, b);
...
private void parsePositionTok(String tok, String value, QueryFilter.Builder b) {
    String[] parts = splitComma(value);
    if (parts.length != 3) throw bad(tok, "position token must be p:x,y,z");
    try {
        int x = Integer.parseInt(parts[0].trim());
        int y = Integer.parseInt(parts[1].trim());
        int z = Integer.parseInt(parts[2].trim());
        b.center(x, y, z);
    } catch (NumberFormatException e) {
        throw bad(tok, "position token must contain integer x,y,z coordinates");
    }
}
```

Critical: `parseRadiusTok` must *not* clobber a pre-set center from an earlier `p:` token. Change:

```java
// OLD
b.radius(r);
b.center(ctx.x(), ctx.y(), ctx.z());

// NEW
b.radius(r);
if (b.centerX() == null || b.centerY() == null || b.centerZ() == null) {
    b.center(ctx.x(), ctx.y(), ctx.z());
}
```

This lets `p:10,65,20 r:0` mean "at exactly (10,65,20)" regardless of caller position. The inspector `atPos()` across all 8 loader cells now emits filters like `"p:X,Y,Z r:0 t:30d r:#world_<key>"`.

### Blockstate meta `applyMeta` helper — 4 mutators

All 4 shipped loader `WorldMutator` implementations (mc-1.18.2 forge, mc-1.19.2 forge, mc-1.20.1 forge, mc-1.21.1 neoforge, plus their Fabric siblings) had this TODO:

```java
BlockState state = block.defaultBlockState();
level.setBlock(new BlockPos(x, y, z), state, Block.UPDATE_ALL);
// TODO: parse targetMeta (block-state properties JSON) when NbtCodec lands.
```

That gap meant rollback of stairs/slabs/waterlogged blocks/anything with blockstate properties reverted to *default* state, not the actual pre-mutation state. Ledger comparison called this out as the #1 fidelity gap.

Fix pattern (one helper injected per mutator, version-independent because it uses only 1.18-era APIs):

```java
private static BlockState applyMeta(BlockState base, String meta) {
    if (meta == null || meta.isEmpty()) return base;
    String body = meta.trim();
    if (body.startsWith("{")) {
        body = body.substring(1, body.endsWith("}") ? body.length() - 1 : body.length());
    }
    BlockState state = base;
    for (String kv : body.split(",")) {
        int eq = kv.indexOf('=');
        if (eq <= 0 || eq >= kv.length() - 1) {
            int colon = kv.indexOf(':');
            if (colon <= 0 || colon >= kv.length() - 1) continue;
            eq = colon;
        }
        String key = unquote(kv.substring(0, eq).trim());
        String val = unquote(kv.substring(eq + 1).trim());
        if (key.isEmpty() || val.isEmpty()) continue;
        net.minecraft.world.level.block.state.properties.Property property =
                state.getBlock().getStateDefinition().getProperty(key);
        if (property == null) continue;
        java.util.Optional value = property.getValue(val);
        if (value.isEmpty()) continue;
        try {
            state = state.setValue(
                (net.minecraft.world.level.block.state.properties.Property) property,
                (Comparable) value.get());
        } catch (Throwable ignored) { /* skip on registry drift */ }
    }
    return state;
}
```

Accepts both `facing=north,waterlogged=true` and `{"facing":"north","waterlogged":"true"}` forms so producers can pick whichever is convenient. Unknown properties/values silently skip so a mismatched meta blob NEVER blocks rollback — critical for modded blocks whose blockstate definitions drift.

Applied via 8-cell Python recipe; Forge cells did not have the TODO comment (already stripped in a prior wave) but still lacked the parse, so a second pass with a shorter anchor caught them.

### Retire, don't excise, shipped-wave TODOs

FabricEvents / ForgeEvents / NeoForgeEvents across all 8 cells carried multi-line `TODO(v1.2.0): mixin — W4-04/W4-06` / `TODO(A9-style)` / `TODO(1.0.5)` blocks describing feature gaps that were actually delivered in later waves (W5-08 mixins, W5 buckets, etc.). A naive `sed 's/TODO/DONE/'` would delete the explanation prose those blocks contained.

Correct pattern: bulk-relabel the TAG only, preserving explanation:

```python
replacements = [
    ("TODO(v1.2.0): mixin — W4-04/W4-06", "HISTORY(v1.2.0): mixin — W4-04/W4-06 (delivered W5-08)"),
    ("TODO(A9-style, W2-02)", "HISTORY(A9-style, W2-02)"),
    ("TODO(A9-style)",        "HISTORY(A9-style)"),
    ("TODO(1.0.5)",           "HISTORY(1.0.5)"),
]
```

Also patch the meta-comment `(original TODO block, kept for history)` → `(original wave-note block, kept for history)` and `(see W4-04 TODO block above)` → `(see W4-04 HISTORY block above)` in the FabricEvents cells that reference them, otherwise the audit grep will still trigger.

## What NOT to change

- **`docs/history/*` and `CHANGELOG.md`**: TODO strings there are appropriate historical record. Don't touch shipped changelog sections.
- **`docs/COREPROTECT-COMPARISON.md` gap markers** describing genuine remaining parity gaps — those are living tracking notes, not stale labels.
- **`TODO.md` at repo root**: a summary roadmap, distinct from in-code TODOs. Leave it alone.
- **javadoc `@code TODO`**: examples embedded in prose, not real TODOs.

## Final build audit (v1.2.6 baseline)

Both must pass:

```
./gradlew -PbuildProfile=coreonly :core:build   # ~14s, 577 tests
./gradlew -PbuildProfile=forgeonly \
    :mc-1.18.2:forge:build \
    :mc-1.19.2:forge:build \
    :mc-1.20.1:forge:build \
    :mc-1.21.1:neoforge:build -x test           # ~52s, 4 jars
```

Produces `vonixguardian-forge-1.18.2-1.2.6.jar`, `vonixguardian-forge-1.19.2-1.2.6.jar`, `vonixguardian-forge-1.20.1-1.2.6.jar`, `vonixguardian-neoforge-1.21.1-1.2.6.jar`. Fabric jars come from CI on tag push.

Post-audit invariant:

```
grep -rn "TODO\|FIXME\|XXX" --include='*.java' core/src/main mc-*/*/src/main/java
# → 0 matches (must)
```
