# VG 1.3.2 Y1 — NBT surface activation (activating a dormant X-α gate)

Landed on `feature/v1.3.2-y1-nbt-activation` (base `343153f`, commit
`5cac4d6`). Y1 closes X1's dead API: X1 shipped schema v5 + submitter
overloads + WorldMutator default-delegate interface, but NO producer called
the NBT overloads and NO WorldMutator impl overrode them. Y1 wires the full
end-to-end path.

This note codifies the reusable **"activate a dormant X-α surface"** wave
shape plus the concrete cross-cell techniques it required.

## The wave shape: "activate a dormant interface surface"

X-α gates (see `references/vg-1.3.1-x1-nbt-fidelity-gate.md`) intentionally
ship additive-only interfaces where default methods delegate to legacy, so
sibling waves rebase behind them without atomic 8-cell migration. That
leaves the shipped surface DORMANT until a follow-up wave overrides the
defaults per cell AND wires producers to call the NBT-carrying overloads.
Y1 is the canonical example.

**Activation wave checklist:**

1. **Grep-audit before you code.** Run these four greps on the base HEAD to
   confirm the surface is actually dormant (and to spot cells where a
   sibling wave already wired part of it):
   ```bash
   # Any producer calling the NBT-aware overloads?
   rg -n '\.blockEntityNbt\(|\.itemNbt\(|\.entityNbt\(' mc-*/**/src
   # Any WorldMutator impl overriding the NBT overloads?
   rg -n 'setBlock\(String[^)]+byte\[\] blockEntityNbt' mc-*/**/*WorldMutator.java
   # Any engine-side branch on hasNbt?
   rg -n 'a\.hasNbt\(\)|action\.hasNbt\(\)' core/src/main
   # Config gate wired?
   rg -n 'persistNbt\(\)' core/src/main mc-*/**/*Events.java
   ```
   If any of these return non-zero on a cell, that cell got partial
   activation from a sibling wave — read the git log for that file BEFORE
   overwriting.

2. **Engine-side branch on the record predicate.** The engine is the
   single choke point that decides "NBT row → NBT overload" vs "plain row
   → legacy overload". Pattern:
   ```java
   boolean nbt = a.hasNbt();
   switch (a.type()) {
       case BLOCK_BREAK -> {
           if (nbt) mutator.setBlock(..., a.oldBlockState(), a.blockEntityNbt());
           else     mutator.setBlock(..., a.targetMeta());   // legacy
       }
       ...
   }
   ```
   Non-NBT rows land on the legacy overload — NO extra allocation, no lambda
   capture, no `default:` branch. Keep exhaustive-per-ActionType so future
   enum additions still trip the compile-time coverage check (see the
   umbrella's ActionType-extension recipe).

3. **Cell-side override + log-and-fallback discipline.** Every NBT overload
   catches `Throwable`, logs at DEBUG, and delegates to the legacy overload.
   Never throws — the mutator contract is best-effort. Concrete recipe:
   ```java
   @Override
   public void setBlock(..., String blockState, byte[] blockEntityNbt) {
       try {
           // place block (with state props if provided), then load BE NBT
           if (blockEntityNbt != null) {
               CompoundTag tag = decodeNbt(blockEntityNbt); // catches, returns null on failure
               if (tag == null) return;      // block already placed via legacy path
               BlockEntity be = level.getBlockEntity(pos);
               if (be == null) return;
               try { be.loadWithComponents(tag, level.registryAccess()); be.setChanged(); }
               catch (Throwable t) { LOG.debug(..., "BE apply failed"); }
           }
       } catch (Throwable t) {
           LOG.warn(..., "setBlock (nbt) failed");
           setBlock(worldId, x, y, z, targetId, targetMeta); // final safety net
       }
   }

   private static CompoundTag decodeNbt(byte[] bytes) {
       try (DataInputStream in = new DataInputStream(new ByteArrayInputStream(bytes))) {
           return NbtIo.read(in);
       } catch (Throwable t) { LOG.debug(...); return null; }
   }
   ```

4. **Producer-side config gate + server-thread capture.** The producer path
   is gated by the config toggle so operators who leave it off pay NOTHING:
   ```java
   private static boolean persistNbt() {
       GuardianConfig c = cfg();
       return c != null && c.storage() != null && c.storage().persistNbt();
   }

   if (persistNbt()) {
       String stateProps = NbtCapture.blockStateProps(state);
       byte[] beNbt = be == null ? null : NbtCapture.blockEntity(be, registries);
       s.submitBlockBreak(..., stateProps, beNbt);
   } else {
       s.submitBlockBreak(..., blockId, null);       // legacy overload
   }
   ```
   NBT snapshotting (`saveCustomOnly`, `saveWithoutMetadata`,
   `ItemStack.save`, `Entity.saveAsPassenger`) runs on the SERVER TICK
   thread inside the event handler — safe because
   `BlockEvent.BreakEvent` / `LivingDeathEvent` / `ItemTossEvent` /
   `PlayerContainerEvent.Close` all fire synchronously on tick. The
   encoded byte[] then travels through the normal async write queue.
   `NbtIo.read` (the decode side) runs on the rollback executor — the same
   thread `WorldMutator` mutations already required.

5. **Per-cell `NbtCapture.java` helpers** (one per loader package). Package-
   private, 512 KiB payload cap, one entry point per capture kind
   (`blockEntity`, `blockStateProps`, `itemStack`, `entity`). Every method
   catches `Throwable` and returns `null` on failure so a broken mod's NBT
   never blocks event submission. Two flavors (see the API-drift table
   below) — 1.21+ with `HolderLookup.Provider`, pre-1.21 without.

6. **Regression triple.** For an activation wave, the triple shifts from
   X1's "storage + record + reset" shape to a plumbing-invariant shape:
   - `Nbt<Feature>RoundTripTest` — engine routes NBT-carrying rows to
     the NBT overloads AND non-NBT rows to legacy. Use `.isSameAs(...)`
     byte[] identity (not `.isEqualTo`) so a defensive copy trips it.
     Include a row-without-NBT case pinning the "no spurious NBT call on
     the hot path" invariant.
   - `Nbt<Feature>FailureFallbackTest` — mutator NBT overload throws →
     engine catches → next row still applied through legacy. Second
     scenario: loader-side pattern where the NBT overload catches its own
     decode failure and delegates internally.
   - `PersistNbtToggleTest` — toggle-off through Guardian facade drops
     the payload before it reaches the queue; toggle-on preserves byte[]
     identity end-to-end. Boots a real Guardian on `@TempDir` with a
     hook that captures the queued `Action`.

## The `[^)]+` regex trap on `WorldKey.of(<expr>)`

Bit us HARD across three cells during the 8-cell Python migration in Y1.
The producer call sites all look like:
```
s.submitItemDrop(p.getUUID(), p.getName().getString(),
        WorldKey.of(p.level()),                    // ← .level() on 1.20.1+
        pos.getX(), pos.getY(), pos.getZ(),
        itemId(stack), stack.getCount(), null);
```

Naive regex: `WorldKey\.of\(([^)]+)\)` — captures `p.level` and stops at
the FIRST `)` (the inner one from `.level()`), then the outer `\)` fails
to match `(` (the outer's opening — wait, actually fails to match the next
non-`)` char). Symptom: `re.search` returns None on 3 of 6 files, the
migration silently no-ops on those cells, downstream verification catches
"NBT capture on server thread" comment missing.

**Fix — allow one nested `()` in the argument:**
```python
r'WorldKey\.of\(([^)]+(?:\([^)]*\))?)\)'
```
This handles `WorldKey.of(p.level())` (method), `WorldKey.of(world)` (var),
`WorldKey.of((Level) ev.getLevel())` (cast — the `(Level)` cast is one
level of nesting, then `.getLevel()` is another BUT it's inside the same
`[^)]+` group because there's nothing between the closing casts).

**General rule for 8-cell regex migration:** any capture group inside a
method call MUST allow one nested `()` because MC's fluent-getter idiom
(`entity.level()` / `p.getUUID()` / `state.getBlock()`) is everywhere.
Add a preflight test to your migration script that asserts the pattern
matches BEFORE running the mutation — a Python one-liner that greps each
target file and prints per-cell match count, so a 6-of-8 result is
obvious:
```python
for f in FILES:
    m = pattern.search(Path(f).read_text())
    print(f'{"OK" if m else "NO-MATCH"} {f}')
```
Do NOT trust silent zero-matches. If any cell says NO-MATCH, inspect that
cell before proceeding.

## Fabric vs Forge producer topology (memorize)

Fabric cells do NOT hold all producers in `FabricEvents.java`. The split:

| Producer            | Forge/NeoForge cells | Fabric cells                             |
|---------------------|----------------------|------------------------------------------|
| `BlockEvent.Break`  | `*Events.java`       | `FabricEvents.java` (`onBlockBreakAfter`) |
| `LivingDeathEvent`  | `*Events.java`       | `FabricEvents.java` (`onAfterDeath`)      |
| `ItemTossEvent`     | `*Events.java`       | `FabricMixinBridge.java` (`itemDrop`)     |
| Container change    | `*Events.java`       | `FabricMixinBridge.java` (`containerClose`) |
| Container open snap | `*Events.java`       | `FabricMixinBridge.java` (`containerOpen`)  |

When patching producer surfaces across all 8 cells, remember fabric splits
across TWO files. Missing this = fabric cells silently skip ItemToss +
ContainerClose while forge cells look correct.

## The `VonixGuardianFabric.guardian()` vs `FabricBootstrap.guardian()` trap

`FabricMixinBridge.java` uses `VonixGuardianFabric.guardian()` to reach
the Guardian facade — NOT `FabricBootstrap.guardian()` (that would be a
field that doesn't exist). This is codified in the umbrella's loader-glue
API table but is easy to miss when auto-injecting a helper via Python.

If you script an injection that adds `Guardian g = FabricBootstrap.guardian();`
into the bridge, the compile error is:
```
error: cannot find symbol
    Guardian g = FabricBootstrap.guardian();
                                ^
  symbol:   method guardian()
  location: class FabricBootstrap
```
Fix: template the reference per file and use `VonixGuardianFabric.guardian()`
in `FabricMixinBridge.java` (and any other file that already imports
`VonixGuardianFabric`), or grep for the local convention before scripting.

## NBT API drift table (field-verified 2026-07)

| API surface              | 1.18.2 / 1.19.2 / 1.20.1                       | 1.21.1 (fabric + neoforge)                              |
|--------------------------|-----------------------------------------------|--------------------------------------------------------|
| BE encode                | `be.saveWithoutMetadata()` → `CompoundTag`   | `be.saveCustomOnly(HolderLookup.Provider)`             |
| BE decode                | `be.load(CompoundTag)`                        | `be.loadWithComponents(CompoundTag, HolderLookup.Provider)` |
| Item encode              | `stack.save(new CompoundTag())` → `CompoundTag` | `stack.save(HolderLookup.Provider)` → `Tag` (cast to `CompoundTag`) |
| Item decode              | `ItemStack.of(CompoundTag)`                   | `ItemStack.parseOptional(HolderLookup.Provider, CompoundTag)` |
| Entity encode            | `entity.saveAsPassenger(tag)`                 | same                                                    |
| Entity decode            | `EntityType.loadEntityRecursive(tag, level, x -> {...})` | same                                       |
| Level→registryAccess     | `level.registryAccess()` (1.19.2+ only)       | same                                                    |

**Verification recipe** used to build this table (reusable for any future
MC-version cross-check):
```bash
# 1.18.2 / 1.19.2 come from quilt-loom's cached merged jar:
find ~/.gradle/caches/quilt-loom -name 'minecraft-merged-named.jar'
# 1.20.1 forge from ForgeGradle's mapped user_repo jar:
find ~/.gradle/caches/forge_gradle/minecraft_user_repo -name '*mapped_official_1.20.1.jar'
# 1.21.1 from fabric-loom's minecraftMaven merged jar:
find ~/.gradle/caches/fabric-loom/minecraftMaven -name '*neoforge*minecraft-merged*.jar' -not -name '*sources*'

# then:
cd /tmp/nbt-inspect && rm -rf * && unzip -q "$JAR" \
    net/minecraft/nbt/NbtIo.class \
    net/minecraft/world/level/block/entity/BlockEntity.class \
    net/minecraft/world/item/ItemStack.class \
    net/minecraft/world/entity/EntityType.class \
    net/minecraft/world/entity/Entity.class
javap -p net/minecraft/nbt/NbtIo.class | rg 'read|write'
javap -p net/minecraft/world/level/block/entity/BlockEntity.class | rg 'load|save'
javap -p net/minecraft/world/item/ItemStack.class | rg 'save|of\(|parse'
javap -p net/minecraft/world/entity/EntityType.class | rg 'loadEntityRec|loadStatic|create\('
javap -p net/minecraft/world/entity/Entity.class | rg 'saveAs|save\(|saveWithoutId'
```
Do this BEFORE writing the mixin/mutator template — the API changed under
your feet at 1.21 (component migration) and pre-1.21 vs 1.21+ code paths
cannot share bodies. Two flavors, not one.

## Producer signature shapes (fabric)

Fabric's `onBlockBreakAfter` receives the `BlockEntity` as a PARAMETER
from the `PlayerBlockBreakEvents.AFTER` callback — no `getBlockEntity`
lookup needed at capture time. Contrast forge's `BlockEvent.BreakEvent`
which only exposes `ev.getState()` + `ev.getLevel()` + `ev.getPos()`;
the BE lookup happens in the handler (`lvl.getBlockEntity(pos)`).

## PersistNbtToggleTest — booting a real Guardian in a test

Guardian.boot() needs the FULL canonical `GuardianConfig` (13 args as of
v1.3.1 X8) — the 9-arg / 11-arg backward-compat overloads exist for other
callers, but tests that own their config should use the canonical form:
```java
new GuardianConfig(
    new Database("sqlite", dbDir.resolve("test.db").toString(), null, null, null),
    new Queue(1000, 5_000L, 100),
    new LogFile(false, "logs", true, 30),
    new Actions(...18 args...),
    new Permissions(true, 3),
    new Lookup(10, 10_000, 100_000, 4),
    new Privacy(false, "some-16-char-salt-000000"),
    new Purge(86_400L, 3_600L, 0L, "03:30"),
    new Storage(persistNbt),
    Rollback.defaults(),
    "aqua",
    "en_us"
)
```
The compile error when you miss the trailing `String language`
argument is `incompatible types: Storage cannot be converted to String`
— because the 11-arg overload expects `Storage` in position 9 and `String
theme` in position 10, so a 12-arg call with `Rollback` in position 10
tries to route the string past a `Storage`-shaped slot. Always use the
FULL 13-arg canonical constructor in new tests.

Then intercept the queued Action via an `EventGate` hook returning `DENY`:
```java
AtomicReference<Action> captured = new AtomicReference<>();
g.gate().addHook(a -> { captured.set(a); return EventHook.Decision.DENY; });
g.submitBlockBreak(uuid, "Notch", worldId, x, y, z, blockId, null, stateProps, payload);
assertThat(captured.get().hasNbt()).isFalse();  // when toggle=false
assertThat(captured.get().blockEntityNbt()).isSameAs(payload);  // when toggle=true (identity!)
```

## What NOT to touch in an activation wave

Same list as X1: schema (finalized upstream), mixin files, ActionBuilder
(setters were shipped at X1), `Guardian.reload*` (Y3 owns), config record
(X1 shipped `Storage.persistNbt` already). Y1 owns:
- `RollbackEngine.applyInverse` / `applyForward` (engine branch)
- 8 `*WorldMutator.java` (per-cell NBT overrides)
- 7 `*Events.java` + 4 `FabricMixinBridge.java` (producer wiring)
- 8 new `NbtCapture.java` helpers (one per loader package)
- 3 regression tests + PERF-NOTES-1.3.2.md

## Generalises to any dormant-surface activation

The same wave shape applies whenever an X-α gate ships a
default-delegate-to-legacy interface and sibling waves later need to
override it. Recent candidates on the roadmap:
- **`WorldMutator.removeEntity`** currently has a no-op default —
  activation wave would override per cell to actually discard the
  matching entity in the AABB.
- **`EventSubmitter.submitFluidFlow`** currently delegates to
  `submitBucketEmpty` — activation would wire real fluid-source
  attribution memory per cell (see X3's `FluidSourceMemory`).
- Any future X-α that adds a default method: read this note before
  building the follow-up wave.
