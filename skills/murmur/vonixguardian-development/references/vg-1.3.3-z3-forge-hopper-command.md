# vg-1.3.3-z3-forge-hopper-command — Forge hopper + /fill //setblock event-bus fallback (bounded diff-sample + CommandEvent arg extraction)

Wave Z3 (2026-07-03, v1.3.3) closed round-3 audit findings P1-B and P1-C:
the three Forge cells (1.18.2 / 1.19.2 / 1.20.1) shipped six dormant mixin
files (`HopperBlockEntityMixin`, `FillCommandMixin`, `SetBlockCommandMixin` × 3)
that compiled without `vg.mixins.json` wiring so hopper transfers and per-block
writes from `/fill` and `/setblock` produced zero audit rows on Forge. Z3
shipped as commit `7180a68` in ~1 session on `feature/v1.3.3-z3-forge-hopper-command`.

Z3 is the **third sibling of Y2/Z2** but hit a new wave-shape pitfall neither
predecessor had: **neither the Y2 pure-event-bus pattern nor the Z2 pre-state-LRU-on-NeighborNotifyEvent pattern applies to hopper transfers or /fill+/setblock**.

- Hopper transfers: no Forge event fires. There is no NeighborNotifyEvent to
  latch onto because `HopperBlockEntity#tryMoveItems` writes item slots, not
  block state. Z2's LRU classifier has no trigger.
- /fill and /setblock: `CommandEvent` fires ONCE per command, not per-block.
  Z2's diff-on-neighbor-notify pattern would need a NeighborNotifyEvent per
  written block — vanilla /fill sets blocks with `flags & ~1` in the bulk
  path, suppressing many of the notifies.

Z3 introduces **two new patterns** to add to the trilogy.

## When to reach for each of the three Forge-event-bus fallback patterns

Extending the Y2/Z2 selector:

| Wave/pattern | Trigger | Payload source | Cache/state | Cost |
|---|---|---|---|---|
| Y2 pure event bus | Public Forge event with full payload | The event itself | None | O(1) per event |
| Z2 pre-state LRU + NeighborNotifyEvent | `BlockEvent.NeighborNotifyEvent` | Diff of `ev.getState()` vs cached prev at `ev.getPos()` | Bounded LRU `Map<Long, String>` cap 4 096 | O(1) per neighbor-notify |
| **Z3-A bounded diff-sample via TickEvent** | `TickEvent.WorldTickEvent`/`LevelTickEvent` at `Phase.END` | Diff of block-entity content vs cached snapshot per sampled position | Bounded per-level roster (deque) + snapshot map, cap 8 192/level, sampler poll 20/tick | O(sample × slots) per tick per level |
| **Z3-B CommandEvent pre/post region diff** | `CommandEvent` name match | Snapshot pre-state block ids across the parsed region, defer via `server.execute()`, diff at post-tick | Ephemeral `String[]` per command, capped by volume | O(volume) once per command |

**Reach for Z3-A** when: the surface writes NON-block-state (hopper item
slots, mob equipment slots, etc.) so NeighborNotifyEvent isn't fired and Z2's
trigger is unavailable. Requires a maintained roster of positions to sample
(populated via ChunkEvent + BlockEvent) plus a per-tick bounded poll.

**Reach for Z3-B** when: the surface is a command whose per-block writes
Forge does not surface. `CommandEvent` fires ONCE before execution, so the
whole strategy is: parse the command, snapshot the region, defer diff.

**Do NOT reach for Z3 patterns when Y2 or Z2 applies.** Y2 has O(1) per-event
cost with no cache; Z2 has O(1) per-neighbor-notify cost with a bounded
cache. Z3-A is O(sample × slots) per tick per level — always more expensive.

## Z3-A — bounded diff-sample pattern (hoppers)

The reusable pipeline. Reference impl in `mc-1.20.1/forge/.../ForgeEvents.java`
`§ v1.3.3 Z3` in commit `7180a68`. Structure:

```java
// Roster (bounded, round-robin sampled)
private static final Map<String, ConcurrentLinkedDeque<Long>> HOPPER_POS_BY_LEVEL
        = new ConcurrentHashMap<>();
private static final Map<Long, String[]> HOPPER_SNAPSHOT = new ConcurrentHashMap<>();
private static final Map<Long, BlockPos> HOPPER_POS_LOOKUP = new ConcurrentHashMap<>();
private static final int HOPPER_SAMPLE_PER_TICK = 20;
private static final int HOPPER_TRACKER_MAX_PER_LEVEL = 8_192;
private static final int HOPPER_SLOTS = 5;

// Populate: chunk-load walk + BlockPlace of the tracked block type
@SubscribeEvent
public static void onChunkLoadRegisterHoppers(ChunkEvent.Load ev) {
    // walk chunk.getBlockEntitiesPos() → chunk.getBlockEntity(p) instanceof HopperBlockEntity
    // → z3Register(worldId, p)
}
@SubscribeEvent
public static void onHopperPlacedRegister(BlockEvent.EntityPlaceEvent ev) {
    if (ev.getPlacedBlock().getBlock() instanceof HopperBlock) { z3Register(...); }
}

// Drain: chunk-unload + BlockBreak (priority=LOWEST so we run after other handlers)
@SubscribeEvent
public static void onChunkUnloadDropHoppers(ChunkEvent.Unload ev) { ... }
@SubscribeEvent(priority = EventPriority.LOWEST)
public static void onHopperBrokenUnregister(BlockEvent.BreakEvent ev) { ... }

// Sample: TickEvent.END, round-robin drain-and-enqueue
@SubscribeEvent
public static void onWorldTickHopperSampler(TickEvent.WorldTickEvent ev) {
    if (ev.phase != Phase.END || ev.side != LogicalSide.SERVER) return;
    Level level = ev.world;  // 1.18.2; use ev.level on 1.19.2+
    if (!(level instanceof ServerLevel sl)) return;
    var deque = HOPPER_POS_BY_LEVEL.get(WorldKey.of(sl));
    if (deque == null || deque.isEmpty()) return;
    int sampled = 0;
    while (sampled < HOPPER_SAMPLE_PER_TICK) {
        Long k = deque.pollFirst();
        if (k == null) break;
        sampled++;
        if (sampleOne(sl, worldId, k, s)) deque.addLast(k);   // re-enqueue if still tracked
    }
}
```

**Slot encoding**: use `"item_id|count"` strings so diff detects both count
change and item-type change. Item-type swap in a single slot between samples
emits **both** a Pull(prev) and a Push(cur) row so rollback can undo either
side.

### Discipline traps

1. **Round-robin drain-and-re-enqueue, not indexed iteration.** A
   `for (Long k : deque)` scan would always start at the head and starve the
   tail under overflow. `pollFirst() + addLast()` guarantees every entry gets
   its turn within `⌈N/SAMPLE_PER_TICK⌉` ticks.
2. **Parallel `HOPPER_POS_LOOKUP` map** because the packed key
   `(worldHash<<32) ^ (x<<38) ^ (y<<26) ^ z` is not cleanly reversible from
   the XOR mixing. Do NOT try to decode the key back to a BlockPos — keep a
   separate lookup map populated at register time.
3. **`priority = EventPriority.LOWEST` on the BlockBreak unregister** so
   competing handlers can veto the break before we drop the roster entry —
   otherwise a cancelled break leaves our roster stale.
4. **Lazy cleanup inside the sampler** when `level.getBlockEntity(pos)` no
   longer returns the tracked type. Return `false` from the sampler so the
   caller does NOT re-enqueue the packed key. This is the safety net for
   chunk-unload → BE removal races.
5. **First-observation skip.** The very first sample of a hopper populates
   the snapshot with the CURRENT state; you must NOT emit rows on that pass
   or every server restart re-emits Push rows for every stack in every hopper.
   Test: `firstObservation_noRows`.

## Z3-B — CommandEvent pre/post region diff (/fill and /setblock)

The reusable pipeline for any command that writes blocks without firing
per-block Forge events. Reference impl in the same commit:

```java
@SubscribeEvent
public static void onCommandFillSetblock(CommandEvent ev) {
    ParseResults<CommandSourceStack> res = ev.getParseResults();
    if (res == null) return;
    String raw = res.getReader().getString();
    String trimmed = raw.startsWith("/") ? raw.substring(1) : raw;
    String cmdName = trimmed.split("\\s+", 2)[0];
    boolean isFill = cmdName.equals("fill") || cmdName.endsWith(":fill");
    boolean isSetblock = cmdName.equals("setblock") || cmdName.endsWith(":setblock");
    if (!isFill && !isSetblock) return;

    CommandSourceStack src = res.getContext().getSource();
    ServerLevel level = src.getLevel();
    // ... attribution: src.getEntity() instanceof Player → uuid+name, else Sentinel.COMMAND

    // The NON-OBVIOUS TRICK: extract typed args by walking the parsed argument map
    List<BlockPos> corners = new ArrayList<>(2);
    for (var entry : res.getContext().getArguments().entrySet()) {
        Object result;
        try { result = entry.getValue().getResult(); }
        catch (Throwable ignored) { continue; }
        if (result instanceof Coordinates coords) {
            corners.add(coords.getBlockPos(src));
        }
        // Also match: BlockInput bi → target block id via bi.getState()
    }
    if (corners.isEmpty()) return;   // acknowledged gap: no coords → no diff

    // Snapshot pre-state
    long volume = ...; if (volume <= 0 || volume > 32_768) return;
    String[] preState = new String[(int) volume];
    // ... fill from level.getBlockState(...)

    // Defer to post-tick — vanilla commands complete synchronously, so post-tick
    // sees the fully-written region
    level.getServer().execute(() -> {
        // diff pre vs post, emit submitBlockBreak(prev) + submitBlockPlace(cur)
        // per changed position
    });
}
```

### The non-obvious trick

`ParseResults.getContext().getArguments()` returns a `Map<String, ParsedArgument>`.
Every `ParsedArgument#getResult()` returns the **typed** parsed value —
`net.minecraft.commands.arguments.coordinates.Coordinates` for coordinate
args, `net.minecraft.commands.arguments.blocks.BlockInput` for block args,
etc. You do NOT need to reparse the command string — the Brigadier tree has
already done the work. `Coordinates#getBlockPos(source)` resolves relative
coords (`~ ~ ~` / `^ ^ ^`) against the CommandSourceStack for free.

This means: **any command whose arguments Brigadier already types can be
diffed by walking `.getArguments().values()` with instanceof matching**. No
regex on the raw string; no vanilla-syntax fragility. Modded /fill variants
that add arguments still work as long as they use the same argument types.

### Discipline traps

1. **Volume cap MUST be checked before allocation.** `FILL_MAX_REGION_BLOCKS = 32_768`
   matches vanilla /fill's own cap. A modded /fill with a widened cap would
   otherwise blow the snapshot heap on a single 1M-block command. Rows are
   safely omitted (no false log).
2. **Defer via `level.getServer().execute(Runnable)`, NOT via a fixed sleep
   or a `TickEvent` handler.** `MinecraftServer.execute` runs the runnable
   on the next tick boundary on the server thread, guaranteed after the
   command's synchronous execution completed. This is the same primitive Y2
   uses for the lightning fire-scan defer.
3. **Modded aliases via `namespace:fill` / `namespace:setblock`.** Detect
   both the bare name AND the `:cmd` suffix so `worldedit:fill` or similar
   are covered. Test asserts both work.
4. **CommandEvent fires BEFORE cancellation is resolved.** If a
   higher-priority listener cancels the CommandEvent, our pre-snapshot still
   fires, but the deferred diff finds pre == post and emits no rows —
   correct under-log rather than false-positive.
5. **Attribution: `src.getEntity() instanceof Player`, NOT `getPlayerOrException()`.**
   The latter throws for console; the former silently falls through to the
   `Sentinel.COMMAND` sentinel.

## Cross-Forge-version API drift for Z3 (mandatory reference)

Z3 confirms and extends the drift table in `vg-1.3.3-z2-forge-natural-blocks.md`:

| API surface | 1.18.2 | 1.19.2 | 1.20.1 |
|---|---|---|---|
| `TickEvent.WorldTickEvent` / `LevelTickEvent` | `WorldTickEvent` (`ev.world`) | `LevelTickEvent` (`ev.level`) | `LevelTickEvent` (`ev.level`) |
| `ChunkEvent.Load` / `ChunkEvent.Unload` package | `net.minecraftforge.event.world.ChunkEvent` | `net.minecraftforge.event.level.ChunkEvent` | `net.minecraftforge.event.level.ChunkEvent` |
| `ChunkEvent#getWorld()` / `getLevel()` | `ev.getWorld()` | `ev.getLevel()` | `ev.getLevel()` |
| `BlockEvent.*#getWorld()` / `getLevel()` | `ev.getWorld()` | `ev.getLevel()` | `ev.getLevel()` |
| `ChunkAccess.getBlockEntitiesPos()` / `getBlockEntity(pos)` | identical | identical | identical |
| `HopperBlock` / `HopperBlockEntity` package | `net.minecraft.world.level.block.HopperBlock` / `.entity.HopperBlockEntity` | identical | identical |
| `Container#getContainerSize()` / `getItem(int)` | identical | identical | identical |
| `ItemStack#isEmpty()` / `getCount()` | identical | identical | identical |
| `CommandEvent` / `ParseResults` / `Coordinates` | identical | identical | identical |
| `Coordinates#getBlockPos(CommandSourceStack)` | identical | identical | identical |
| `CommandSourceStack#getEntity()` / `getLevel()` | identical | identical | identical |
| `MinecraftServer#execute(Runnable)` | identical | identical | identical |

The `ForgeMixinBridge#blockId(state)` / `itemId(stack)` mixin-bridge helpers
already handle `Registry.BLOCK` vs `BuiltInRegistries.BLOCK` drift.

## Port workflow (1.18.2 reference → 1.19.2 → 1.20.1) — 3 cells

Z3 is authored 1.18.2-first (unlike Z2 which was 1.20.1-first) because the
1.18.2 API is the one with rename friction — the newer cells are byte-parallel
after two `.replace(...)` swaps:

```python
# Author Z3 block for 1.18.2 first, save to /tmp/z3-block.txt
# Then substitute into 1.19.2 and 1.20.1:
python3 <<'EOF'
for cell, pkg in [
    ("mc-1.19.2/forge/.../ForgeEvents.java", "v1_19_2"),
    ("mc-1.20.1/forge/.../ForgeEvents.java", "v1_20_1"),
]:
    with open("/tmp/z3-block.txt") as f: block = f.read()
    block = (block
             .replace("net.minecraftforge.event.world.ChunkEvent",
                      "net.minecraftforge.event.level.ChunkEvent")
             .replace("TickEvent.WorldTickEvent", "TickEvent.LevelTickEvent")
             .replace("Level level = ev.world;", "Level level = ev.level;")
             .replace("public static void onWorldTickHopperSampler",
                      "public static void onLevelTickHopperSampler")
             .replace('rateLimitedZ3Warn("onWorldTickHopperSampler"',
                      'rateLimitedZ3Warn("onLevelTickHopperSampler"')
             .replace("LevelAccessor la = ev.getWorld();",
                      "LevelAccessor la = ev.getLevel();")
             .replace("Level level = (Level) ev.getWorld();",
                      "Level level = (Level) ev.getLevel();"))
    with open(cell) as f: src = f.read()
    marker = "    // ============... helpers\n"   # adjust to the actual marker
    assert marker in src
    open(cell, "w").write(src.replace(marker, block + "\n" + marker, 1))
EOF
```

**Also update `reset()` in each cell** to call `clearHopperTracker()` alongside
the existing `clearNaturalBlockCache()` from Z2 — otherwise in-JVM restarts
retain stale tracker state.

## Regression test template (20 tests, pure-Java model in `core/`)

Two new test files at `core/src/test/java/network/vonix/guardian/core/forgeevent/`:

- `Z3HopperSamplerTest.java` — 10 tests mirroring the sampler's classifier
- `Z3FillSetblockCommandTest.java` — 10 tests mirroring the region diff

Discipline (same as Z2): mirror the handler's classifier in an inner `Cell`
class with identical `parseId` / `parseCount` / `sampleOne`-shape methods.
Every handler-side branch needs a matching model branch.

**Sampler test cases**:

- First observation → no rows (bootstrap discipline)
- Slot count ↑ → push with delta
- Slot count ↓ → pull with delta
- Slot cleared → pull with previous count
- Item-type swap → pull(A) + push(B)
- No change → no rows
- All 5 slots simultaneously → 5 rows
- Independent hoppers tracked separately (positions don't cross-contaminate)
- Sentinel discipline (`actorName == Sentinel.HOPPER`, sourceTag == `Sentinel.HOPPER`, actorUuid == null)

**Command-diff test cases**:

- /setblock stone → air → BREAK only (no PLACE for air)
- /setblock air → diamond → PLACE only (no BREAK)
- /setblock cobble → stone → BREAK + PLACE
- /fill 3×3×3 air → glass → 27 PLACE rows
- Mixed pre-state, uniform post → correct per-position diff
- Region-volume cap sanity (33³ > 32 768 → skipped)
- No pre/post change → no rows
- Console attribution (`null` uuid + `Sentinel.COMMAND` name)
- Player attribution (uuid + name)
- Source tag distinguishes `cmd:fill` from `cmd:setblock`

Inline `Recorder implements EventSubmitter` per file (do NOT share; interface
widens over time and shared stubs drift — see W3 and Z2 references).

## Coverage gaps to document, not fake

Five gaps documented in `docs/PERF-NOTES-1.3.3.md § Z3` + inline comments:

1. **Hopper sampler is sampled, not exact.** ~20/tick/level → mean sample
   latency ~5 s on 2 000-hopper shards. Chained push+pull within one sample
   window cancels out. Fabric+NeoForge use exact mixin capture.
2. **Pre-existing hoppers before tracker init.** Server startup race between
   RegisterCommandsEvent and ChunkEvent.Load; unnotified hoppers pick up on
   next unload/load cycle.
3. **/fill regions >32 768 blocks.** Modded widened caps not audited.
4. **Deferred block writes.** Mod that delays /setblock to a later tick sees
   post == pre at `server.execute()` time → row safely omitted.
5. **Higher-priority CommandEvent cancellation.** Snapshot fires, deferred
   diff finds no change → no rows.

Discipline is unchanged from Z2: document in inline comments + PERF-NOTES +
commit message. Never emit a proxy row for a gap.

## Consequence: `ForgeMixinBridge` is now dead code

After Z2 removed the natural-block mixin call sites and Z3 removed the
hopper/command call sites, `ForgeMixinBridge.java` in all three Forge cells
has zero external references. It compiles fine on its own (all methods
static, no other-class deps beyond `EventSubmitter`/`Sentinel`/`Guardian`)
and Z3 leaves it in place as a non-blocking dead class. A future cleanup
wave can drop it; Z3's scope is event-bus fallback + orphan-mixin cleanup
only.

## Files touched

- `mc-{1.18.2,1.19.2,1.20.1}/forge/src/main/java/.../ForgeEvents.java` — ~365
  lines of Z3 block + `reset()` update in each cell
- `core/src/test/java/.../forgeevent/Z3HopperSamplerTest.java` (NEW, 10 tests)
- `core/src/test/java/.../forgeevent/Z3FillSetblockCommandTest.java` (NEW, 10 tests)
- `docs/PERF-NOTES-1.3.3.md` (Z3 section prepended)
- `CHANGELOG.md` (Unreleased Added + Changed)
- Deletions: 6 orphan mixin files (`Hopper`/`Fill`/`SetBlock` × 3 cells)

Total: 6 modified + 2 new + 6 deleted. Base `aed9019` → tip `7180a68`.

## Related patterns

- `references/vg-1.3.3-z2-forge-natural-blocks.md` — the pre-state-LRU on
  NeighborNotifyEvent sibling. Complementary: Z2 handles block-state
  transitions, Z3 handles block-entity slot changes + command writes.
- `references/vg-1.3.2-y2-forge-event-bus-parity.md` — the pure event-bus
  ancestor. Same "dormant mixin → event bus" shape, but had public events.
- `references/vg-1.3.1-x4-hopper-portal-command.md` — the ORIGINAL X4 wave
  that shipped the six mixin files Z3 replaces on Forge. X4 targeted Fabric
  and NeoForge via wired `vg.mixins.json`; the Forge cells shipped the same
  mixin sources but never wired them, producing the P1-B/P1-C dormancy Z3
  closes.
- `references/vg-cross-mod-parity-audit-pattern.md` — the audit shape that
  produced round-3 findings P1-B and P1-C. Grep for dormant mixin files:
  `find mc-*/forge -name '*Mixin.java'` cross-referenced against
  `find mc-*/forge/src/main/resources -name '*.mixins.json'` (Forge cells
  have none — the classpath-scan trap X4 documented but round-2 audit missed).
