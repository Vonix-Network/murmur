# vg-1.3.3-z2-forge-natural-blocks — Forge natural-block event-bus fallback (dormant-mixin closure, pattern generalisation)

Wave Z2 (2026-07-03, v1.3.3) closed round-3 audit P1-A: the three Forge cells
(1.18.2 / 1.19.2 / 1.20.1) shipped 15 mixin source files
(`FireBlockMixin`, `IceBlockMixin`, `LeavesBlockMixin`,
`SpreadingSnowyDirtBlockMixin`, `DispenserBlockMixin` × 3) that compiled
dormant — no `vg.mixins.json` wiring — so `BURN`, `IGNITE`, `FADE`, `FORM`,
`SPREAD`, `LEAVES_DECAY`, `DISPENSE` action rows were never emitted on Forge.
Z2 shipped as commit `6565a32` in ~1 session.

Z2 is the **direct sibling of Y2** (see `vg-1.3.2-y2-forge-event-bus-parity.md`)
but hit a wave-shape pitfall Y2 did NOT: **Y2's surface had public Forge
events covering it (LivingTickEvent, NeighborNotifyEvent for fluids, PortalSpawnEvent,
ProjectileImpactEvent, etc.). Z2's surface has NONE — every action type in scope
requires a diff between pre-state and post-state that Forge does not expose.**

## When to reach for this pattern (extension to Y2)

Reach for **Y2's pure-event-bus pattern** when Forge exposes a first-class
event whose payload contains everything needed to submit the action row.

Reach for **Z2's pre-state-LRU + NeighborNotifyEvent classifier** when:

- The dormant mixins are chasing a **block-state transition** (BURN, IGNITE,
  FADE, FORM, SPREAD, LEAVES_DECAY, freeze/thaw/decay/spread families).
- There is NO Forge event that carries both pre-state and post-state at a
  position — only `BlockEvent.NeighborNotifyEvent` (fires after every
  `Level.updateNeighborsAt` from `setBlock`/`removeBlock` with the notify
  flag set).
- You are OK with a bounded per-position LRU cache (few KiB steady-state).

**DO NOT reach for Z2's pattern when**: the surface exposes a payload not
recoverable from a state diff (DISPENSE's ejected `ItemStack` + origin
`BlockPos`, HOPPER's slot delta, `/fill`'s per-block context). Acknowledge
the gap explicitly in comments + `docs/PERF-NOTES-*.md` rather than fake
coverage from an incomplete proxy.

## The Z2 classifier — reusable pipeline

Every Z2 handler on the three Forge cells is byte-parallel. Reference impl
lives in `mc-1.20.1/forge/.../forge/ForgeEvents.java § v1.3.3 Z2` in commit
`6565a32`. Structure:

```java
private static final Map<Long, String> NATURAL_BLOCK_CACHE = new ConcurrentHashMap<>();
private static final int NATURAL_BLOCK_CACHE_MAX = 4096;
private static final Map<String, Long> Z2_WARN_LIMIT = new ConcurrentHashMap<>();

// Packed cache key: (worldId hash << 32) ^ (x << 38) ^ (y << 26) ^ z
private static long naturalCacheKey(String worldId, BlockPos pos) { ... }

// Category classifier keyed on registry id (string-only, no MC deps)
private static String naturalCategory(String blockId) {
    if (blockId.equals("minecraft:fire") || blockId.equals("minecraft:soul_fire")) return "fire";
    if (blockId.equals("minecraft:ice") || ... snow/ice family ...) return "ice";
    if (blockId.endsWith("_leaves")) return "leaves";       // modded leaves too
    if (blockId.endsWith("_concrete_powder")) return "powder";
    if (blockId.endsWith("_concrete")) return "concrete";
    if (blockId.equals("minecraft:grass_block") || ... ) return "grass";
    if (blockId.equals("minecraft:dirt") || ... ) return "dirt";
    if (blockId.equals("minecraft:water") || ... ) return "water";
    if (blockId.equals("minecraft:lava") || ... ) return "lava";
    if (blockId.equals("minecraft:obsidian")) return "obsidian";  // FORM target
    if (blockId.equals("minecraft:cobblestone")) return "cobblestone";
    if (blockId.equals("minecraft:stone")) return "stone";
    if (blockId.equals("minecraft:basalt")) return "basalt";
    return null;
}

// "Primary hot" cache admission gate — see pitfall below
private static boolean isPrimaryHot(String cat) {
    return switch (cat) {
        case "fire", "ice", "leaves", "powder", "concrete", "grass", "dirt", "water", "lava" -> true;
        default -> false;  // obsidian/cobble/stone/basalt NOT primary
    };
}

@SubscribeEvent
public static void onNaturalBlockNeighborNotify(BlockEvent.NeighborNotifyEvent ev) {
    // 1. Guard rails: submitter, cur state, ServerLevel
    // 2. Compute cache key, cur id + category, prev id + category
    // 3. If prev != null && prev != cur → classifyAndSubmit(...)
    //    ELSE IF prev == null && cur is fresh fire → submitIgnite (special case!)
    // 4. Cache maintenance: put IFF cur is primary hot OR prev was hot (one-hop retention)
    //    → enforceCacheBound() drops 32 oldest via Iterator.remove()
    // 5. Catch Throwable → rateLimitedZ2Warn (60s per throwable-class)
}
```

Transition classifier: exhaustive `if` chain matching prev-cat → cur-cat:

| prev cat | cur cat | ActionType | actorName | sourceTag |
|---|---|---|---|---|
| `fire` | not `fire` | `BURN` | `Sentinel.FIRE` | `#fire:burnout` |
| not `fire` | `fire` | `IGNITE` | `Sentinel.FIRE` | `#fire:ignite` |
| `ice` | not `ice` | `FADE` | `#natural:fade` | `#natural:fade` |
| `powder` | `concrete` | `FORM` | `#natural:form` | `#natural:form` |
| `water`/`lava` | `obsidian`/`cobblestone`/`stone`/`basalt` | `FORM` | `#natural:form` | `#natural:form` |
| `water`/(null) | `ice` | `FORM` (freeze) | `#natural:form` | `#natural:form` |
| `dirt` | `grass` | `SPREAD` | `#natural:spread` | `#natural:spread` |
| `leaves` | not `leaves` | `LEAVES_DECAY` | `#natural:decay` | `#natural:decay` |

All sourceTags reuse `MixinHotEventFilter.PREFIX_FIRE` / `PREFIX_NATURAL` so the
v1.3.0 W4 mixin-hot kill-switch still short-circuits.

## Two pitfalls Z2 hit (the classifier's failure modes)

### Pitfall 1 — Fresh fire with no prior cache entry must ALSO emit IGNITE

`FireBlockMixin#onPlace(TAIL)` used to emit IGNITE for every fresh fire
appearance, regardless of whether the position had been observed before.
The naive Z2 classifier ONLY fires on `prev != null && prev != cur`, so
`/setblock ~ ~ ~ fire`, flint&steel on a fresh block, or lightning-spawned
fire ALL miss the IGNITE row on cold-cache positions.

**Fix**: after the `prev != null && prev != cur` classifier branch, add:

```java
} else if (prevId == null && "fire".equals(curCat)) {
    s.submitIgnite(null, Sentinel.FIRE, worldId, x, y, z, curId, "#fire:ignite");
}
```

Regression test: `ignite_airReplacedByFire_emitsIgniteRow` — asserts ONE
IGNITE row after a single `observe(pos, "minecraft:fire")` call with an empty
cache.

### Pitfall 2 — Do NOT cache FORM-target categories as first-touch

The initial classifier cached anything that returned a non-null category from
`naturalCategory`. Two failure modes:

1. **Cache pollution** — a `/setblock` of `stone` (or natural cobble
   placement) puts the position in the LRU. Under sustained pressure the
   4 096 cap fills with useless FORM-target entries and evicts genuinely
   hot positions.
2. **Regression test fails** — `nonHotBlock_isNeitherCachedNorClassified`
   put `stone` as the second observation and expected `cacheSize == 0`. Old
   code violated this because `stone` returned a non-null category.

**Fix**: introduce `isPrimaryHot(String cat)` — returns true ONLY for
`fire / ice / leaves / powder / concrete / grass / dirt / water / lava`.
Cache admission becomes `if (isPrimaryHot(curCat)) put; else if (prevCat != null) put (one-hop retention); else skip`. FORM-target categories only
matter as the CUR side of a water/lava transition where the prev is already
cached — you don't need to remember them first-touch.

### Pitfall 3 — The `hasSize(6)` assertion trap (test model must mirror the fresh-fire branch)

The reserved-prefix pinning test observed 6 pre-cached transitions PLUS one
fresh-fire IGNITE at pos 2 (no prev). Assertion `hasSize(6)` fails with 7
rows. **Update the test model in lock-step with the handler** — every
handler-side branch needs a corresponding pure-Java model branch, and every
count assertion in the pinning test needs to reflect the model.

## Cross-Forge-version API drift (mandatory reference — Z2 confirmed)

Y2 already documented most of this; Z2 confirms the following are still
correct for `BlockEvent.NeighborNotifyEvent` specifically:

| API surface | 1.18.2 | 1.19.2 | 1.20.1 |
|---|---|---|---|
| `BlockEvent.NeighborNotifyEvent` package | `net.minecraftforge.event.world.BlockEvent` | `net.minecraftforge.event.level.BlockEvent` | `net.minecraftforge.event.level.BlockEvent` |
| Level accessor on the event | `ev.getWorld()` | `ev.getLevel()` | `ev.getLevel()` |
| `ev.getState()`, `ev.getPos()`, `ev.getNotifiedSides()` | identical | identical | identical |
| `net.minecraft.world.level.block.Blocks.*` | identical | identical | identical |
| `net.minecraft.core.registries.BuiltInRegistries` | absent — use `Registry.BLOCK` | absent — use `Registry.BLOCK` | present |

`blockId(state)` helper is already defined per-cell (uses the correct registry
for the version), so **the Z2 handler body does NOT need per-cell registry
substitutions** — only the `ev.getLevel()` → `ev.getWorld()` swap on 1.18.2.

## Port workflow (1.20.1 → 1.19.2 → 1.18.2) — 3 cells, ~5 min total

```bash
# 1. Author 1.20.1 first (reference cell). Replace the existing "HISTORY(A9-style, W2-02)"
#    comment block with the Z2 block. Add `import java.util.Iterator;` if missing.
# 2. Extract the Z2 block from 1.20.1 line range (after `// ============... vanilla block-state changes`
#    header through `// ACKNOWLEDGED GAP: DISPENSE...` end).
sed -n '<start>,<end>p' mc-1.20.1/forge/src/main/java/network/vonix/guardian/mc/v1_20_1/forge/ForgeEvents.java > /tmp/z2_block_1201.txt

# 3. Python-substitute into 1.19.2 and 1.18.2 (regex match the OLD HISTORY comment block
#    OR the whole Z2 block if you're re-porting after a fix).
python3 <<'EOF'
import re
z2 = open('/tmp/z2_block_1201.txt').read()
for cell in ['mc-1.19.2/.../ForgeEvents.java', 'mc-1.18.2/.../ForgeEvents.java']:
    c = open(cell).read()
    old_block_pat = re.compile(
        r'    // ={5,} vanilla block-state changes.*?unwired here so the audit stays honest: nothing "kind of" logs these\.\n',
        re.DOTALL)
    # OR — on RE-PORT after a fix — match the previous Z2 block:
    # r'    // ={5,} vanilla block-state changes.*?scope is event-bus fallback only\. See docs/PERF-NOTES-1\.3\.3\.md § Z2\.\n'
    c = old_block_pat.sub(z2, c)
    if 'import java.util.Iterator;' not in c:
        c = c.replace('import java.util.HashMap;\nimport java.util.List;',
                      'import java.util.HashMap;\nimport java.util.Iterator;\nimport java.util.List;')
    open(cell, 'w').write(c)
EOF

# 4. Fix 1.18.2's ONE ev.getLevel() -> ev.getWorld() swap (targeted, not global sed).
sed -i 's|Level level = (Level) ev.getLevel();|Level level = (Level) ev.getWorld();|' \
    mc-1.18.2/forge/src/main/java/network/vonix/guardian/mc/v1_18_2/forge/ForgeEvents.java

# 5. Compile-verify each cell.
JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64 ./gradlew -PbuildProfile=forgeonly \
    :mc-1.18.2:forge:compileJava :mc-1.19.2:forge:compileJava :mc-1.20.1:forge:compileJava
```

**Trap**: if you're re-porting after fixing a bug in the reference cell,
your regex pattern needs to match the CURRENT block in the destination cells
(the Z2 pattern), not the pre-Z2 HISTORY comment. Missing this = the
python script logs `NO MATCH` and silently skips — always check the output.

## Regression test template (17 tests, pure-Java model in `core/`)

Location: `core/src/test/java/network/vonix/guardian/core/forgeevent/Z2NaturalBlockClassifierTest.java`.

**Discipline**: mirror the handler's classifier logic in an inner `Cell`
class (pure Java, no MC deps) with the exact same `cat()` / `isPrimaryHot()`
/ `classify()` methods. Every handler-side branch needs a matching model
branch. Records:

- BURN × 2 — `minecraft:fire → minecraft:air`, `minecraft:soul_fire → minecraft:dirt`
- IGNITE × 1 — fresh fire on cold cache (see pitfall 1)
- FADE × 2 — ice → water, snow → air
- FORM × 3 — powder → concrete, lava → cobble, water → ice (freeze)
- SPREAD × 2 — dirt → grass, coarse_dirt → mycelium
- LEAVES_DECAY × 2 — vanilla oak leaves, modded `mymod:cherry_leaves` (asserts `endsWith("_leaves")` catches modded)
- Negative × 3 — same-block no-transition (asserts single IGNITE from fresh-fire branch, not zero); non-hot pair (asserts `cacheSize() == 0`); unrelated transition (grass → dirt, not classified)
- Cache-bounded × 1 — overflow past `MAX = 4096`, assert `cacheSize <= MAX`
- Sourcetag reservation × 1 — pins ALL 7 emitted rows start with `#fire` or `#natural`

Inline `Recorder implements EventSubmitter` (per test-discipline convention,
NOT shared — the interface widens and shared stubs drift).

## Coverage gaps to document, not fake

DISPENSE is the canonical example. `DispenserBlock#dispenseFrom` is a
private static funnel with no companion Forge event carrying the ejected
`ItemStack` + origin `BlockPos`. `NeighborNotifyEvent` fires on the
redstone-pulse neighbor update but does NOT preserve ejection context.

**Discipline**: document the gap in THREE places:

1. Inline `ForgeEvents.java` — a `// ACKNOWLEDGED GAP: DISPENSE ...` block
   at the end of the Z2 section referencing `docs/PERF-NOTES-1.3.3.md § Z2`.
2. `docs/PERF-NOTES-1.3.3.md § Z2` — full gap rationale with alternatives
   considered ("a future forge-side vg.mixins.json wave could...").
3. Wave commit message — enumerate the gap explicitly so the release note
   auditor doesn't re-flag it in round-4.

Never emit a proxy row for a gap. A `#dispenser` row without the item stack
is worse than no row because it lies to `/vg lookup` about what happened.

## Related patterns

- `references/vg-1.3.3-z3-forge-hopper-command.md` — the third sibling of the
  Forge event-bus fallback trilogy. Where Y2 uses public Forge events and Z2
  uses `NeighborNotifyEvent` + pre-state LRU, Z3 introduces the bounded
  diff-sample pattern (`TickEvent` roster sampler for hoppers) AND the
  `CommandEvent` pre/post region-diff (for /fill and /setblock). Reach for Z3
  patterns when the surface writes non-block-state (item slots) or when the
  writes come from a command Forge doesn't surface per-block. Z3 also
  extends the API-drift table with the `WorldTickEvent` → `LevelTickEvent`
  rename at the 1.18.2 → 1.19.2 boundary.
- `references/vg-1.3.2-y2-forge-event-bus-parity.md` — the pure-event-bus
  ancestor of Z2. Same "dormant mixin → event bus" replacement shape, but
  Y2 had public Forge events for every action; Z2 required the pre-state
  LRU because Forge exposes no direct events for BURN/IGNITE/FADE/FORM/etc.
- `references/mixin-tighten-redirect-pattern.md` — the mixin patterns Z2
  replaces on Forge. Still authoritative for Fabric and NeoForge cells (which
  ship wired `vg.mixins.json`).
- `references/vg-cross-mod-parity-audit-pattern.md` — the audit shape that
  produced the round-3 P1-A finding that spawned Z2. The dormancy grep
  (`find mc-*/forge/src/main/resources -name vg.mixins.json`) is what
  surfaced the 15-file gap.
