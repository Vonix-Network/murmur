# Coverage architecture: hook the write chokepoint, not the event layer

The question that produces this file: *"does this work on other mods and other
grief types?"* If the mod records what game **events** report, the honest answer
is no, regardless of how many handlers exist.

## The two architectures

| | Event layer | Write chokepoint |
|---|---|---|
| What it sees | Only paths vanilla chose to instrument | Every block write in the game |
| Coverage of third-party mods | None, unless that mod raises vanilla events | Automatic, including mods that have never heard of you |
| Attribution | Rich — actor, item, source tag | None; you know a position changed |
| Cost | Cheap, fires rarely | Fires on every block change |
| Failure mode | Silent blindness | Double-logging if layered carelessly |

Both renderers and correct tools use **both**: the chokepoint for coverage, the
event layer for attribution. Ledger is the reference for this shape — 104 mixins
against a handful of gameplay events, anchored on `LevelChunk.setBlockState` and
`BlockBehaviour.onExplosionHit`.

Symptom that you need the chokepoint: a player rides a modded mount, burns a base,
and the log has no actor — or worse, no rows at all. Adding a hook for *that mount*
is the wrong instinct. The next modded dragon re-opens the hole.

## Where to hook (Forge/NeoForge 1.18.2 evidence)

`LevelChunk.setBlockState(BlockPos, BlockState, boolean)` — the single method every
block write passes through. Resolve it from the SRG for the target version before
writing the mixin:

```bash
grep -n 'm_6978_' mc-<ver>/<loader>/build/extractSrg/output.srg
# a (Lgj;Lcov;Z)Lcov; m_6978_   ->  setBlockState(BlockPos, BlockState, boolean)
```

Inject at `HEAD` and compare `level.getBlockState(pos)` against the incoming state.

## The mandatory part: suppression

This is where a chokepoint hook fails if built naively. A player breaking a block
raises `BlockEvent.BreakEvent` **and** calls `setBlockState`. Hook both without
coordination and every break in the game is written twice — once attributed, once
as `unknown` — which is worse than not having the hook.

Record attributed writes and have the fallback check them:

- A bounded, access-ordered map of packed `(world, x, y, z)` -> timestamp.
- **TTL, not call bracketing.** Event handler and write are microseconds apart, but
  some paths classify a tick late (`NeighborNotifyEvent` diffs). A ~2s window covers
  both without wrapping forty-odd handlers individually.
- Populate it at the **single funnel every attributed action passes through**
  (the submit boundary), not per handler. One place cannot be forgotten as handlers
  are added; forty bracketed call sites rot.
- Bounded capacity with eldest eviction, or a busy server leaks memory.
- Suppression must expire, or a genuine later change at the same position — the
  griefing case — is silently dropped forever.

## Fidelity is not optional in this layer

An unattributed row has no second row to fall back on. If the hook calls the
8-argument `submitBlockBreak`/`submitBlockPlace` it drops the block-state property
string and block-entity NBT, and a rollback then restores the right block in the
wrong orientation: stairs facing the wrong way, a chest restoring empty, half a door.
Always call the NBT-fidelity overloads from a chokepoint hook.

Read block entities with `EntityCreationType.CHECK`, never the creating variant. An
invented empty entity is captured as "this block had contents" and a rollback puts
an empty container over a full one.

## Honest attribution

Record `UNKNOWN` as the actor when the layer genuinely cannot tell. Naming a suspect
is worse than admitting ignorance in an audit log, and the operator can still
rollback the change.

## Adding an ActionType: the gates that will catch you

A new enum variant is an exhaustive-switch break in every place that switches over
`ActionType`, and several structural tests pin exact counts. Expect to fix:

- `isRollbackable`, `applyInverse`, `applyForward` in the rollback engine
- inspector kind/verb formatters and the lookup text formatter
- `ActionTypeTest` size pin, family membership tests (`INTERACT` holding only `CLICK`)
- `ActionTypeProducerCoverageTest`: the type needs a real `emitters.put(...)` entry
  **and** a producer method on `EventSubmitter`

Add the producer method as a `default` on the interface. A new abstract method
breaks every hand-written test double across the suite at `compileTestJava`.

**Do not declare a type before wiring its producer.** Two drafted types
(`FALLING_BLOCK_LAND`, `FROST_WALK`) were removed again because nothing emitted
them — dead enum values that read as capability. When the chokepoint already
records that change as place/break, which rollback handles correctly, a dedicated
type buys nothing.

## Verification order

1. `:core:compileJava` — catches the exhaustive-switch breaks.
2. `:core:test` — catches the count/family/producer pins.
3. Build the **cell**, not just core — label switches live only in the cells.
4. Boot. The chokepoint hook can only be proven live: grow sugar cane, break a
   block with an unmodded client, watch that the row count moved by one and not two.

Performance is **unmeasured** by any of the above. A chokepoint hook runs on every
block write; state that plainly until a benchmark exists rather than implying the
cost is negligible.
