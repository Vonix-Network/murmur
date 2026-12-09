# Multi-cell attribution threading (core-first + 8-cell fan-out)

How to add a new *attribution* feature (thread a causing actor/entity into an
event that today submits an anonymous/world actor) across all 8 loader cells
without drift. Proven on C2 (fire-causer pairing/suppression) in v1.3.10.

## Architecture rule: logic in CORE, wiring in cells

Put ALL decision logic in `core` where it's unit-testable with a mockable
clock; cells only (a) record the causer and (b) consume the verdict.

- **Memory class** (`core/.../attribution/<X>Memory.java`): short-lived,
  spatially-indexed cache keyed by `(worldId, x, y, z)` with a TTL (~5s) and a
  radius-tolerant lookup. Copy `TntPrimeMemory` / `FireCauserMemory` as the
  template. Record type carries `{actorUuid, actorName, entityKey, allowlisted,
  sourceTag, ts}`. Provide static factories like `CauserRecord.allowlisted(...)`
  and `CauserRecord.suppressed(entityKey, ts)`.
- **Resolver** (`UniversalAttribution.resolve<X>(mem, worldId, x,y,z)`): returns
  a small verdict value object, NOT a bare actor. Three-verdict shape works well:
  `PAIR` (allowlisted causer → attribute + sourceTag so it lands in the same
  region+time+actor rollback bucket as the source event), `SUPPRESS`
  (non-allowlisted causer → drop the event at the bridge, the real orphan/flood
  fix), `PASSTHROUGH` (no causer → unchanged world behavior).
- **Guardian accessor**: add `private final <X>Memory <x>Memory;` + init in the
  private ctor + a public `<x>Memory()` getter, mirroring `tntPrimeMemory()`.
  Compile `:core:compileJava :core:compileTestJava -PbuildProfile=coreonly`
  BEFORE touching any cell.

## No DB schema change for coupled rollback

`EventSubmitter` has NO pairId/groupId column; `RollbackEngine` selects row
types (IGNITE/BURN/ENTITY_CHANGE_BLOCK) independently by **region+time+actor**.
A region+time rollback window already captures both the source break row and
the paired side-effect rows → coupled restore happens naturally. Do NOT add a
join column (schema migration + RollbackEngine surgery + parity regression
risk). Achieve pairing purely via `sourceTag`/actor threading. Keep any internal
`pairId` field as a diagnostic only.

## Causer-recording placement (the pitfall)

At the entity-break handler (`onLivingDestroyBlock` on NeoForge/Forge;
`livingDestroyBlock`/`entityBreak`/`entityChange` on Fabric bridges), the
`VanillaGrieferSet.shouldRecord(...)` gate usually `return`s early when false.
You MUST record a **suppressed** causer BEFORE that early return, and an
**allowlisted** causer AFTER attribution resolves on the pass path. If you only
record on the pass path, the gate-failed branch records nothing and orphan-fire
SUPPRESS can never fire.

## Bridge consume pattern

In the loader mixin bridge (`NeoForgeMixinBridge` / `FabricMixinBridge`), the
fire/side-effect submit methods call a private `resolveFire(level, pos)` helper
that returns a loader-agnostic value class (`suppress` flag + actorUuid +
actorName + sourceTag). `suppress` → return without submitting; `PAIR` → submit
with the entity attribution + `entity:`+tag sourceTag; else keep the existing
`#fire`/`world:*` submit. The `resolveFire` helper + its value-class inner type
are loader-agnostic Java — copy them VERBATIM across all cells.

## Fan-out & verification consolidation

- Wire the **reference cell first** (mc-1.21.1/neoforge), compile it green, then
  `git diff` the two touched files to `/tmp/<feature>-reference.diff`.
- Delegate the remaining 7 cells in parallel, one subagent per cell, handing each
  the reference diff + cell-specific notes (older 1.18.2/1.19.2 use `Registry.*`;
  Fabric uses mixin bridges not Forge events and may have multiple entity-break
  entry points). Subagents: read_file/search_files/patch/terminal only, no git.
- **Consolidation win:** a per-cell compile of the NEW feature also validates any
  EARLIER feature (e.g. a `/vg entitylog` command) already present in the same
  file — so one `:mc-X.Y.Z:<loader>:compileJava` per cell verifies both at once.
  Don't run a separate compile pass for the older feature.

## Build profiles

- `coreonly` — core only (fast; use for the memory+resolver+tests loop).
- `mc1211` — single-cell 1.21.1 (neoforge+fabric); use to verify the reference cell.
- `all` — 8-jar build; can trip a fabric-loom classloader conflict at CONFIGURE
  time. If `-PbuildProfile=all` fails at configure, fall back to per-cell
  `:mc-X.Y.Z:<loader>:compileJava` (check `settings.gradle` for the mapping).
