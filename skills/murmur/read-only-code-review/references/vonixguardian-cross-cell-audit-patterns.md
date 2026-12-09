# VonixGuardian cross-cell audit patterns (2026-07-04)

Session context: read-only release audit over `/root/DEV/VonixGuardian` using the parent-orchestrated `FILES-OPENED / ISSUES / DEFECT-CLASSES / VERDICT` contract. The most valuable findings came from treating one suspicious line as a defect class and sweeping all loader cells, not from staying inside the first file.

## Patterns to sweep

### Async worker + reusable scratch arrays

Risk shape:

- loader/event code uses a pooled `ThreadLocal` scratch buffer (`scratch.xs`, `scratch.ids`, etc.) to avoid per-event allocation;
- it passes those arrays to a worker thread;
- the worker stores references instead of copying before scheduling.

Concrete sweep queries:

```text
ExplosionScratch|ThreadLocal<ExplosionScratch>|scratch.grow\(|scratch\.xs, scratch\.ys, scratch\.zs, scratch\.ids
final int\[] fxs = xs|worker\.execute\(\(\) -> joinAndSubmit
```

Review implication: a later event on the same server thread can overwrite the scratch arrays before the worker serializes them. Report both the worker capture site and every producer cell that passes reusable arrays.

### Encoded field contracts: targetId / targetMeta inversions

Risk shape:

- event API says `oldBlockId, newBlockId`;
- storage reuses generic fields such as `targetId` and `targetMeta`;
- rollback comments or code define which side lives in which generic field;
- one overload reverses them.

Concrete sweep queries:

```text
targetId\(newBlockId\)|targetMeta\(oldBlockId\)|targetId\(oldBlockId\)|targetMeta\(newBlockId\)
ENTITY_CHANGE_BLOCK|submitEntityChangeBlock
```

Review implication: compare every overload against rollback semantics, not just against parameter order. If non-NBT and NBT overloads differ, the NBT path can restore the post-change block instead of the original block.

### Schema bootstrap stamping before migrations

Risk shape:

- `createTables()` uses `CREATE TABLE IF NOT EXISTS` for current schema;
- `init()` calls `createTables()` then `MigrationRunner.migrateToCurrent()`;
- `createTables()` stamps `CURRENT_VERSION` when the version table is empty.

Concrete sweep queries:

```text
createTables\(|vg_schema_version|isVersionTableEmpty|stampVersion\(|migrateToCurrent
```

Review implication: on an existing unversioned database with older tables, version table creation makes the version table empty; stamping current before migrations can cause the runner to skip required ALTERs. Check whether the code distinguishes truly fresh DB from existing unversioned schema.

### Config record widening and command exposure

Risk shape:

- `record`/DTO config gets new fields;
- command `get`/`set` rebuilds nested records manually;
- command exposes only a subset of config keys.

Concrete sweep queries:

```text
record Actions|new GuardianConfig\.Actions\(|case "actions\.|default -> null
storage\.persistNbt|rollback\.explosionSupplementalReach|language
```

Review implication: first verify manual rebuilds preserve all widened sections; then verify every operator-facing toggle is addressable. A correct constructor thread can still leave important toggles unchangeable through `/vg config set`.

### Command/mixin bridges bypassing fidelity overloads

Risk shape:

- block break/place event handlers use NBT-aware submitters when `persistNbt` is enabled;
- command/mixin bridges for `/fill` or `/setblock` call legacy non-NBT submitters;
- rollback has NBT-aware `WorldMutator.setBlock` support, but no producer path captures command block-entity state.

Concrete sweep queries:

```text
commandBlockBreak\(|commandBlockPlace\(|submitBlockBreak\(|submitBlockPlace\(|NbtCapture\.blockEntity
FillCommandMixin|SetBlockCommandMixin
```

Review implication: report as a fidelity/parity gap when command-mutated block entities cannot be restored despite the global `storage.persistNbt` toggle.
