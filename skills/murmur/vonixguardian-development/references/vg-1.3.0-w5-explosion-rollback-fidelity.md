# v1.3.0 W5 — Explosion rollback fidelity (Option A)

**Date:** 2026-07-03 · **Branch:** `feature/v1.3.0-w5-explosion-rollback` · **Base:** `2557a2e` (v1.2.7)

## The bug

Before v1.3.0 `RollbackEngine` filtered EXPLOSION rows purely by the blast-center coord recorded on `Action.x/y/z`. The actual TNT damage lives in the comma-joined affected-list stored in `Action.targetId` by `EventSubmitter.submitExplosion` (loader-side `*Events.java`). Two user-visible consequences:

1. `/vg rollback r:5 t:2m` centered on the crater restored ONE block (the center) — not the full radius.
2. A player at the outer edge of a large blast running the same command matched ZERO rows — the row's center coord was outside their radius even though damage reached them.

Not a storage problem — the data was already there. The rollback engine's interpretation of the row was too narrow. WeedMeister chose **Option A**: expand the affected-list at rollback time (CoreProtect-parity). No schema change.

## The fix — "supplemental scan" pattern

Generalizable pattern any time a SQL spatial predicate is semantically too tight for a "does this row's *effect* intersect the query box?" question, and you don't want to bloat the schema with a bounding-box column.

### Step 1 — Add an affected-list value class

`core/src/main/java/network/vonix/guardian/core/rollback/ExplosionAffectedList.java`

- `parse(String)` — tolerant of null/blank, skips malformed entries with debug log rather than failing the whole list. **A corrupt tail must not sabotage the head.**
- `serialize()` — round-trip; matches the on-disk `x:y:z=blockId[|meta],...` format.
- `anyWithinRadius(cx, Integer cy, cz, radius)` — the semantic predicate the SQL can't express. Cubic bounding box, inclusive boundary, matches `QueryCompiler` box semantics. `cy==null` skips Y check. `radius<0` = `#global` = always true.

### Step 2 — Use the value class in the mutation branches

`applyInverse(EXPLOSION)` and `applyForward(EXPLOSION)` iterate `list.entries()` and issue one `mutator.setBlock` per affected coord. Old inline `parseExplosionEntry` + `ExplosionEntry` record were removed; single parser now.

### Step 3 — Add a supplemental scan in `streamPlan`

After the primary paged scan completes, call `supplementExplosions(filter, builder, options, pages, scanned)`. It:

- **Skips when unnecessary**: `radius==null` or `<0` (#global — primary already covers everything), no center, or the caller's `actions:` filter excludes EXPLOSION.
- **Clones the filter** with `withExplosionOnlyNoSpatial(base)`: `radius=null`, `centerX/Y/Z=null`, `worldEditPlayer=null`, `actions=[EXPLOSION]`. Preserves users, temporal bounds, worldSel, include/exclude, rolledBack.
- **Pages the DAO** with the same `options.pageSize()` / `maxScannedActions()` / cancel / progress plumbing as the primary loop — do NOT rewrite the safety envelope, mirror it.
- **Skips already-covered rows** with a cheap "center inside box?" check before parsing the affected-list. Prevents double-add.
- **Filters remaining rows** via `ExplosionAffectedList.parse(action.targetId()).anyWithinRadius(...)`.

## Serialization format gotcha (pitfall)

The affected-list uses two separator layers:

```
x1:y1:z1=blockId[|meta],x2:y2:z2=blockId[|meta],...
                       ^                       ^
                       entry separator         top-level split
      ^  ^ ^          ^
      |  | |          block-id/meta separator
      |  | axis separator
```

`,` is the entry separator. **Meta CANNOT contain top-level commas** — the top-level `split(",")` treats them as entry boundaries. Loader-side event producers strip commas from meta before writing. A test that put `facing=north,waterlogged=false` in meta will falsely fail.

## Regression coverage template

Two test classes side by side, ~21 tests total:

- `ExplosionAffectedListTest` — pure-unit on the value class. Malformed-entry tolerance, empty/null, negative coords, round-trip, inclusive boundary of `anyWithinRadius`, null-Y skip, `#global` short-circuit.
- `ExplosionRollbackFidelityTest` — mocks `GuardianDao`, uses `RecordingMutator`, exercises `RollbackEngine.rollback(filter, false)` end-to-end. Cover the two before/after scenarios from the wave brief plus:
  - Restore direction parity (`applyForward` also loops all coords).
  - Out-of-range negative — supplemental scan sees the row but `anyWithinRadius` rejects.
  - Non-EXPLOSION `a:` filter — verify `dao.query` invoked exactly once (no supplemental round-trip).
  - `#global` short-circuit — supplemental scan skipped.

Mocking pattern: stub `dao.query(any(), anyInt(), anyInt())` with a sequence — first return is the primary page, subsequent returns are supplemental pages. Use `verify(dao, times(N)).query(...)` when the point of the test is that the supplemental scan didn't fire.

## Per-block failure tolerance (large blasts)

An explosion row carries up to ~96 affected positions. Requiring **all** of them
to restore makes large-blast rollback permanently fail: in any real world a
handful of positions are already different — another mod claimed the block, a
player refilled it, fluid flowed back — so the row escalates to
`REPAIR_REQUIRED`, the batch stays OPEN, and a rollback of a serious griefing
incident can never report success. Field symptom: an operator retries repeatedly
and every attempt logs `applied=1` / `partial explosion mutation ... 95 of 96`.

Triage by the three distinct outcomes, which are NOT interchangeable:

| Applied | Outcome |
|---|---|
| 0 | plain `FAILED` — nothing changed, the row is retryable as-is, no repair gap exists |
| 1..N with a small miss | success; WARN the count and continue |
| miss above a real share | `REPAIR_REQUIRED` via `PartialExplosionMutationException` |

Express the threshold as a named percentage constant, not a magic number, and
keep the 0-applied case explicitly ahead of it — collapsing "nothing applied"
into the repair path is wrong, because there is no half-applied state for an
operator to reconcile and the existing test that asserts `FAILED` is correct.

## Attribution: ridden mounts and source-less blasts

Explosion attribution resolves through `Explosion.getSourceMob()`, which returns a
source **only when it is a `LivingEntity`**. Forge's own patch shows the underlying
field is `f_46016_` and `getExploder()` returns it unconditionally. So a blast from
a fireball, a modded explosion, or a **ridden** mount's breath yields
`getSourceMob() == null` — meaning `source` itself is null, the resolver is never
called, and the row is written as `unknown` even though a player was demonstrably
driving the entity that caused it. That is the exact "it cannot see who griefed
this" complaint.

**Fix at the source, not downstream.** Fall back to `getExploder()` before
delegating to the resolver:

```java
Entity source = ev.getExplosion().getSourceMob();
if (source == null) {
    source = ev.getExplosion().getExploder();   // non-living / modded causes
}
```

The resolver already checks `getControllingPassenger()` first, ahead of owner and
damage-history fallbacks — so **do not add rider handling at the call site**. Doing
that is dead code: with `source == null` there is no entity to read a passenger
from, and with `source != null` the resolver has already handled it. Verify which
layer is actually missing before writing an attribution branch; a redundant guard
compiles, looks like a fix, and changes nothing.

This only affects **future** rows — an already-written `unknown` row cannot be
re-attributed, so say so rather than implying a fix reaches existing history.

## Container rollback: return items, do not insist on the slot

A batch of `CONTAINER_WITHDRAW` / `CONTAINER_DEPOSIT` rows can fail **all at once**
— hundreds of rows, batch left `OPEN` as `REPAIR_REQUIRED`, `applied=1` — with no
exception and no detail in the log. Field symptom: every failure line identical
(`mutation unsuccessful for action id=... type=CONTAINER_WITHDRAW`) so the operator
cannot tell a missing chest from a full one from one holding different items.

**The cause is slot-exactness.** Restoring a withdrawal means putting items back
into a container. The recorded `inventorySlot` is where they were *then*; by the
time an operator rolls back, the chest has been used again, so that slot holds a
different item or the same item at capacity. A mutator that refuses in either case
fails the whole batch.

Rules for the container write:

- **Place the stack wherever it fits, not where it was.** Top up matching partial
  stacks first, then take any empty slot. A rollback returns items to their owner;
  it does not promise a coordinate. Fail only when the container is genuinely full,
  which is a real gap the operator must know about.
- **Compare stacks with the API the cell actually has.** `ItemStack.isSameItemSameTags`
  exists up to 1.20.1; **1.20.5+ replaced it with `isSameItemSameComponents`**. The
  wrong name is a compile error only in the cells that renamed it, so a helper
  written against one lane silently breaks the others — see
  `build-profiles-and-cross-cell-porting.md`.
- **Keep the preflight-then-consume shape on the removal side.** Counting availability
  before shrinking any slot is what stops a partial consume when the quantity turned
  out short.
- **Name the row's data in the failure line** — world, position, target item, amount,
  slot. An id-and-type message repeated N hundred times is not diagnosable; the four
  missing fields are exactly the ones that distinguish the three failure modes.

Known limitation to state rather than hide: the type-only path in
`tryRemoveFromContainer` matches on item id, not NBT, so modded items sharing an id
with different payloads can match the wrong stack.

## A sentinel-prefixed id is not a registry id

`ENTITY_KILL` rollback failed on **every** row — 74 identical
`mutation unsuccessful` lines — because the recorded target was
`#mob:minecraft:pillager`. Entity identity is stored as a sentinel string, and
`ResourceLocation.tryParse` cannot parse a leading `#`: it returns null, the respawn
returns false, and the row fails with no exception to explain it.

The rule: **strip the sentinel before any registry parse**, on every overload of the
respawn path (plain and NBT-carrying). One helper used by both, so a future overload
cannot skip it. Treat a null parse of a stored id as a likely prefix/shape mismatch
before assuming a missing registry entry.

This class of bug is invisible until a rollback is actually attempted — the row
records fine, plan-time validation accepts it, and only the mutation fails. It is
another reason the failure line must carry the recorded target: without `target=` in
that log, all 74 failures were indistinguishable from a missing entity type.

## A skip reason that hides three causes is not a diagnostic

A single `MALFORMED_PAYLOAD` bucket silently absorbed unrelated problems. A live
result read `MALFORMED_PAYLOAD=434` and the operator reasonably hunted for
corruption; the actual cause was `storage.persistNbt: false`, so inventory rows were
written with no item identity and plan-time validation had *correctly* refused them.
Nothing was damaged — one config key was off at capture time.

A skip reason is operator-facing text. Split it whenever the causes have different
**fixes**, not merely different code paths:

| Reason | Means | Fix |
|---|---|---|
| `MISSING_ITEM_IDENTITY` | no item NBT was ever captured | set `storage.persistNbt: true` |
| `MISSING_ACTOR` | row has no actor, cannot be aimed | not repairable; the request was never valid |
| `MALFORMED_PAYLOAD` | stored payload genuinely will not parse | investigate damage |

Two consequences worth stating to the owner rather than leaving implicit:

- **Turning `persistNbt` on does not repair existing rows.** The data was never
  written, so those rows stay unrestorable by design. Say that plainly instead of
  implying the toggle fixes history.
- **Changing a config file on a live server is an effect, not a diagnostic step.**
  Read the value to explain the failure; propose the change and let the owner apply
  it.

When splitting a reason, expect the tests that asserted the old blanket name to
fail — and audit their fixtures while you are there. A fixture built through a
positional `Action` constructor may never have reached the field under test (the
no-arg `itemNbt` slot sits ~20 components in), so the test had been asserting
nothing. Build such fixtures through `ActionBuilder` so the field is genuinely null.

## Recording the right target for state-transition rows

For a row whose effect is "block X appeared", the rollback target must be the
block that was there **before**, not the one that appeared. Recording the
current/result block makes undo try to re-place the effect itself — in the fire
case it tried to place fire over the ground it had already burned, so restore
could never succeed and every such row logged `mutation unsuccessful`.

Check both directions at the producer:

- effect = block appeared (`IGNITE`, `BUCKET_EMPTY`, growth) -> store `prevId`
- effect = block removed (`BURN`, `FADE`, decay) -> store `prevId`

The two look symmetric in the engine's dispatch switch but read opposite fields
at the event site; audit them as a pair rather than fixing one direction.

## Reusability

This "supplemental scan with semantic in-Java post-filter" pattern applies to any future correctness gap where the DAO SQL can't express the real predicate:

- Explosion damage that reaches into a query box (this fix).
- Piston chains where the source-block coord differs from the head-block coord.
- WorldEdit-brush-style effects that mutate a bounding volume around a click point.
- Any action whose logical footprint differs from its stored `(x,y,z)`.

Keep the second-scan filter narrow (single action type) so the DAO's `type IN (...)` index still helps. Reuse `RollbackOptions` limits — don't invent new caps.
