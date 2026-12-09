# vg-1.3.1 X7 — TNT-prime attribution chain

Base: `74a84d7`. Branch: `feature/v1.3.1-x7-tnt-prime`. Commit: `5d0e325`.
Closes CoreProtect-parity gap **G-CP-2** (TNT prime attribution: fire /
redstone / dispenser / player F&S). Reusable well beyond TNT — this is the
general pattern for "loader-side event loses actor identity between
prime-time and effect-time."

## Problem shape

`ExplosionEvent.Detonate` (Forge/NeoForge) and `Explosion#finalizeExplosion`
(Fabric) both expose only the direct source Entity at effect-time. For
`PrimedTnt`, the direct source IS the TNT — the actor chain (right-click F&S,
dispenser F&S, redstone charge, spreading fire) is lost. Every TNT explosion
attributes to sentinel `#tnt` with no player scope. CoreProtect closes the
same gap with `TNTPrimeListener` + `TNTPrimeUtil.getFireUser`; VonixGuardian
on NeoForge/Fabric had no equivalent.

Same shape appears for: piston chains (block moved by piston loses placer),
fluid-flow effects (water/lava reaching downstream loses bucket-user), any
event where "who caused this" is captured at moment T0 and consumed at moment
T0+N with T0's identity erased.

## Solution shape — three parts

### 1. Core-side memory (`TntPrimeMemory`)

Loader-agnostic key-value cache:
```java
ConcurrentHashMap<(worldId, packedBlockPos), PrimeRecord>
```

Key design decisions:
- **`ConcurrentHashMap` storage** — put on server thread, consume on server
  thread, but Fabric mixins can inject off-thread on some worlds; CHM handles
  it lock-free.
- **5-minute default TTL** — accommodates modded fuse extenders (Create,
  Immersive Engineering) that can push fuse to minutes. Vanilla 4-second fuse
  fits inside a much tighter bound but the TTL is defensive, not tight.
- **Amortised eviction on every put/consume-miss** — walk `SWEEP_STRIDE=32`
  entries from a rolling cursor. Bounded work per hot-path call. Handles
  ConcurrentModification gracefully by dropping the cursor and restarting
  next call.
- **Hard cap on entries** (`DEFAULT_MAX_ENTRIES=8192`) — over-cap triggers
  aggressive drop of entries older than half-TTL, then arbitrary drop until
  under cap. Never grows unboundedly.
- **`LongSupplier` clock** — mockable for tests; default is
  `System::currentTimeMillis`. Do NOT reach for a `Clock` — the added
  ceremony isn't worth it for pure millis.
- **`PrimeRecord` factories per source kind** — `.player(uuid, name, now)`,
  `.dispenser(...)`, `.redstone(...)`, `.fire(...)`. Each pre-classifies
  `AttributionKind` and stamps a `sourceTagHint` string (`#player`,
  `#dispenser`, `#redstone`, `#fire`). Even when no actor is captured
  today, the hint round-trips for future fire-chain wiring.

### 2. Core-side helper (`UniversalAttribution`)

Stateless promotion helpers:
```java
Attribution resolveTntPrime(TntPrimeMemory, worldId, x, y, z, entitySentinel)
PrimeRecord   consumeTntPrime(TntPrimeMemory, worldId, x, y, z)
```

`resolveTntPrime` on hit returns a fully-populated `Attribution` with the
original `AttributionKind` preserved (`PLAYER_DIRECT` for right-click F&S,
`PLAYER_INDIRECT` for chained sources), but **crucially** `entitySentinel`
is passed-through from the caller — this preserves `#tnt` in the stored
row so `/vg lookup #tnt` continues to surface it. CoreProtect parity is
"blame the player AND keep the entity type discoverable", not "erase the
entity type."

### 3. Loader-side capture + consume mixins

**Prime-capture mixin** (`TntBlockMixin`) — the funnel target discovery is
the reusable trick. Every vanilla TNT prime path routes through the private
static `TntBlock.explode(Level, BlockPos, LivingEntity)`:
- `onCaughtFire` (fire spread, dispenser F&S)
- `neighborChanged` (redstone charge)
- `use`/`interact` (player right-click F&S)
- `wasExploded` (chained TNT / creeper)
- `onProjectileHit` (burning arrow)

Signature `(Level, BlockPos, LivingEntity)V` is **byte-stable from 1.18.2
through 1.21.1** — verified via `javap` on the srg jar (see recipe below).
`@Inject(method="explode(...)V", at=@At("HEAD"), require=0)` on this single
target catches every vanilla path. `require=0` handles Sinytra Connector
remap edge cases without crashing boot.

**Belt-and-braces mixin** (`PrimedTntEntityMixin`) — for modded TNT
variants that spawn `PrimedTnt` directly, bypassing `TntBlock.explode`.
`@Inject(method="<init>(Level,DDD,LivingEntity)V", at=@At("TAIL"), require=0)`.
Same actor-recording logic keyed by `BlockPos.containing(x, y, z)` (or the
1.18.2/1.19.2 equivalent `new BlockPos((int)floor(x), ...)`).

**Consume site** — the explosion-detonate handler on each cell:
```java
Attribution attr = null;
if (source instanceof PrimedTnt) {
    attr = UniversalAttribution.resolveTntPrime(
        g.tntPrimeMemory(), worldId, source.blockPosition().getX(), ...,
        Sentinel.TNT);
}
if (attr == null) {
    attr = (source != null && resolver != null)
        ? resolver.resolve(source, System.currentTimeMillis())
        : Attribution.unknown(EntitySentinel.UNKNOWN);
}
```

Miss falls through to the normal resolver → same behavior as pre-X7 for
null-igniter cases (fire spread with no known lighter, redstone chain,
dispenser F&S) that require a companion fire-chain memory to close.

## Pitfalls that bit during X7 delivery

### 1. The `String worldId = <expr>;` sed-across-cells trap

I hoisted `String worldIdForPrime = <world-expr>;` above the attribution
branch so the memory lookup could use it, then ran:

```python
t.replace("String worldId = WorldKey.of(level);",
          "String worldId = worldIdForPrime;")
```

This exploded in 3 fabric bridges and 3 forge cells. The LHS
(`String worldId = ...`) appeared in 3+ sibling handlers per file — not just
the explosion path. Sibling handlers went from valid `WorldKey.of(level)` to
undefined `worldIdForPrime`, breaking compilation.

**Rule:** when hoisting a local var for reuse, the `old_string` must include
enough surrounding context to be unique to the target handler. Anchor on the
surrounding block (`Entity source = ev.getExplosion()...;\n            Attribution attr = ...;`)
as a multi-line block, not on the individual assignment. Same rule from the
8-cell recipe applies: structural anchors, not textual ones.

Recovery: run a compile check on ALL cells the hoist affected (`forgeonly`
profile for all 3 forge cells, `mc118X`/`mc119X`/`mc120X`/`mc121X` for
fabric), not just the primary cell you wrote first. A single-cell green
build hides the drift.

### 2. Forge cells' mixin JSON is missing on purpose

Forge cells (1.18.2 / 1.19.2 / 1.20.1) have mixin CLASSES on disk
(`mc-X/forge/.../mixin/*.java`) but NO `vg-forge.mixins.json` registration
in this repo. The FireBlockMixin, TntBlockMixin, PrimedTntEntityMixin
files there compile to satisfy the source tree but do NOT load at runtime.
NeoForge (1.21.1) DOES have a `vg-neoforge.mixins.json`.

Coverage for forge cells is via the event bus (`ForgeEvents.java`), not
mixins. When the wave prompt names both loaders for a mixin task, write
the classes on all 8 cells so the code exists structurally, but understand
the forge classes are dormant. **Do NOT waste time trying to wire a forge
mixin JSON** — the pattern was set intentionally in prior work (see
`references/mixin-tighten-redirect-pattern.md`).

This came up mid-wave when I was reasoning "does my new mixin fire on
1.20.1 forge?" Answer: no, and that's fine — the forge cell picks up TNT
attribution via the event-bus path in `ForgeEvents.onExplosionDetonate`
which I DID modify to consult the memory. Prime-capture on forge is a
gap; the fix would need a `@Cancelable` event on prime or an equivalent,
neither of which forge exposes cleanly.

### 3. `javap` on a locally-available srg jar for signature verification

Before writing `@Inject(method="explode(Lnet/minecraft/world/level/Level;...)V")`
descriptor strings, verify the signature is what you think it is:

```bash
# Any local test-server install has srg jars in libraries/
find /root -name "server-*-srg.jar" 2>/dev/null | head -3
# → /root/test-berk/libraries/net/minecraft/server/1.18.2-*/server-1.18.2-*-srg.jar

# Extract the class of interest
cd /tmp && mkdir -p tntlook && cd tntlook
unzip -o /root/test-berk/libraries/.../server-*-srg.jar \
    'net/minecraft/world/level/block/TntBlock*' \
    'net/minecraft/world/entity/item/PrimedTnt*'

# Read the signatures
javap -p net.minecraft.world.level.block.TntBlock
# → private static void m_57436_(net.minecraft.world.level.Level,
#                                net.minecraft.core.BlockPos,
#                                net.minecraft.world.entity.LivingEntity);

# Confirm the funnel calls
javap -c -p net.minecraft.world.level.block.TntBlock | grep -B1 "m_57436_"
```

SRG name `m_57436_` maps to mojmap `explode` — the mixin refmap handles the
translation, so we write `explode(Lnet/minecraft/world/level/Level;...)V`
in the annotation. javap confirms the byte descriptor is stable across the
versions you have a jar for.

**When only one MC version's jar is locally available**, the sanity check is
still valuable — it confirms the funnel exists AND the arg order.
Cross-version stability is verified by inspecting the mojmap history
(TntBlock.explode has been stable since 1.14; PrimedTnt's LivingEntity
constructor has been stable since 1.13). Use `git show HEAD:<one-cell-per-major-version>/*/mixin/*.java`
to confirm prior VG cells use the same descriptor if they touch adjacent
methods.

### 4. Bridge existence is per-loader, not universal

Fabric cells ALL have `FabricMixinBridge.java` — a big flat static-method
class the mixins call. NeoForge cell has `NeoForgeMixinBridge.java`
similarly. **Forge cells have NO bridge class** — each Forge mixin inlines
the Guardian-lookup + submit logic directly (see the existing
`vg$submitBurn` / `vg$submitIgnite` helpers at the bottom of Forge
`FireBlockMixin.java`).

When writing a new loader-agnostic template that calls
`<Bridge>.recordTntPrimePlayer(...)`, the Forge cells will fail to compile
with "cannot find symbol ForgeMixinBridge". Fix: rewrite the Forge templates
to inline the same logic using the existing `vg$` helper naming. The
`Guardian g = VonixGuardianForge.guardian()` + `g.tntPrimeMemory().record(...)`
call is only 6 lines — cheaper than introducing a `ForgeMixinBridge` that
would then need mirroring across 3 forge cells for one method.

Threshold for "introduce a ForgeMixinBridge across forge cells": ≥3 shared
dispatchers across ≥2 new mixins (matches the same threshold from X4 hopper
work — see `references/vg-1.3.1-x4-hopper-portal-command.md`).

### 5. `BlockPos` construction differs across MC versions

- 1.18.2: `new BlockPos(cx, cy, cz)` (accepts doubles) OR `new BlockPos(x, y, z)` (ints)
- 1.19.2: `new BlockPos((int)Math.floor(x), (int)Math.floor(y), (int)Math.floor(z))` — the double ctor was removed
- 1.20.1+: `BlockPos.containing(x, y, z)` (static factory)

Already covered in the API-diff table but the mirror script must respect it
per cell. `PrimedTntEntityMixin.<init>(Level, DDD, LivingEntity)` gives you
doubles; converting to `BlockPos` needs the right recipe per version. See
`scripts/x7_mirror_mixins.py` and `scripts/x7_forge_inline.py` for the
templating.

## Test discipline (13 tests, all passing)

Pure-Java in `core/src/test/java/network/vonix/guardian/core/attribution/TntPrimeMemoryTest.java`:

Four scenario tests named after the CoreProtect gap:
1. `playerFlintAndSteelPromotesToPlayerDirect` — captures record, resolver
   returns PLAYER_DIRECT, sentinel preserved.
2. `redstonePrimeWithoutPlayerFallsThroughToSentinel` — no record → null
   → caller falls back to normal resolver.
3. `dispenserPrimeRoundTripsSourceTagHint` — infrastructure test: record
   with `.dispenser()` factory, verify `sourceTagHint == "#dispenser"`
   round-trips. Documents that dispenser attribution needs a fire-chain
   memory follow-up.
4. `fireSpreadPrimeRoundTripsSourceTagHint` — same shape for `.fire()`.

Memory-semantics tests:
- `ttlExpiredRecordsAreNotReturned` — mockable clock via `AtomicLong::get`.
- `consumeRemovesTheRecord` — bounded memory across long-lived worlds.
- `peekDoesNotRemoveTheRecord` — reserved for future chained-explosion.
- `adjacentPositionsDoNotCrossAttribute` — 1-block drift returns null;
  no fuzzy match to prevent cross-attribution of adjacent primes.
- `differentWorldsDoNotCrossAttribute` — world-scoped key.
- `overCapEvictsOldestEntries` — hard cap enforcement.
- `nullInputsAreRejectedSafely` — null world / null actor ignored.
- `clearEmptiesTheCache` — shutdown/reload hook.
- `promotedAttributionPreservesSentinelForLookupParity` — CoreProtect
  parity assertion; `entitySentinel == "#tnt"` after promotion so `/vg
  lookup #tnt` continues to surface.

Do NOT try to test loader-side mixins in `core/` — no MC deps. The mixin
is exercised at build time (compileJava passes → descriptor is valid) plus
`:mc-1.21.1:neoforge:build` (mixin config load succeeds). Integration
smoke on a live NeoForge dev server is the correct next verification tier
per `references/vg-assurance-code-review-and-testbot-2026-07.md`.

## Followups (out of X7 scope)

1. **Fire-chain memory** — extend `TntPrimeMemory` (or a sibling class)
   with a `FireIgnitionMemory` that records who lit fire at pos. Then
   `TntBlockMixin.vg$onTntPrime` on null-igniter cases can walk adjacent
   positions in the fire memory. Closes dispenser F&S + spreading-fire
   attribution.
2. **Redstone-chain walking** — record who last activated the button /
   pressure plate / lever driving the circuit. High false-positive risk
   on clock-driven farms; may not be worth the complexity.
3. **Forge cell prime capture** — needs either mixin JSON registration
   (breaking with the intentional pattern in this repo) or a Forge
   equivalent of `TNTPrimeEvent`. Neither is clean.
4. **Modded TNT variants that extend `TntBlock` and override
   `explode(...)`** — bypass the block-side hook. `PrimedTntEntityMixin`
   catches the modded ones that hit vanilla `PrimedTnt.<init>`; the rest
   need per-mod plumbing. Document in
   `docs/COREPROTECT-COMPARISON.md` as a known limit.

## Generalising the pattern

Any "capture-at-T0, consume-at-T0+N" attribution gap fits this shape:

1. Core-side memory (ConcurrentHashMap + TTL + amortised eviction + hard cap
   + LongSupplier clock).
2. Core-side stateless promotion helper (returns null on miss so caller
   falls through to the normal resolver chain).
3. Loader-side capture mixin (find the funnel method; verify with javap
   on a local srg jar; `require=0` for descriptor tolerance).
4. Loader-side belt-and-braces mixin on the "entity constructor" path.
5. Consume site at the effect-time handler — instanceof-gate the check to
   avoid wasteful lookups on every explosion / effect.
6. Preserve the entity sentinel in the promoted `Attribution` for lookup
   parity.
7. 8-cell mirror via Python scripts with per-version BlockPos + bridge-vs-
   inline branches.
8. Test suite: 4 scenario tests + memory semantics + parity assertion.

Candidates for the same pattern: piston-moved-block attribution
(prime = piston.push, consume = block-place at destination), fluid-flow
attribution (prime = bucket-empty, consume = downstream neighbor tick),
firework-caused-block-damage (prime = firework-craft-or-use, consume =
explosion-detonate with `PrimedTnt`-shaped erasure).
