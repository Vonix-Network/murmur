# VG 1.3.1 X1 — Schema V5 NBT fidelity + producer surface (Ledger-parity gate)

Landed on `feature/v1.3.1-x1-nbt` (base `99bb9e9`) as the **X-α dependency
gate** for v1.3.1: X1 goes solo, then X-β (X2/X3/X4/X5/X7/X8/X9) fan out in
parallel behind it, then X-γ (X6) rebases last because it touches
`Guardian.java`. This note codifies the reusable patterns so future
Ledger-parity waves (X-β itself, and any future "widen storage + producer
surface without breaking existing callers" pass) can cargo-cult them.

## The five columns

Additive on `vg_actions`, all nullable, no default:

| Column             | SQLite | MySQL       | PostgreSQL |
|--------------------|--------|-------------|------------|
| `old_block_state`  | TEXT   | TEXT        | TEXT       |
| `new_block_state`  | TEXT   | TEXT        | TEXT       |
| `block_entity_nbt` | BLOB   | LONGBLOB    | BYTEA      |
| `item_nbt`         | BLOB   | LONGBLOB    | BYTEA      |
| `entity_nbt`       | BLOB   | LONGBLOB    | BYTEA      |

Block-state strings are compact `k=v,k=v` produced by
`BlockStateProperties.serialize()` — same format the v1.2.6 `applyMeta()`
loader-side helper already parses. NBT bytes are raw
`net.minecraft.nbt.NbtIo.write(CompoundTag, DataOutputStream)` output; decode
via `NbtIo.read(...)`. **`LONGBLOB` not `MEDIUMBLOB`** — a single BE fits in
16 MB today but modded inventories can blow through it and LONGBLOB costs
nothing extra on-disk.

Migration `V5NbtFidelity` copies the `V4SignMetadata` shape verbatim:
per-dialect duplicate-column error swallow (MySQL 1060 / PG SQLSTATE 42701 /
SQLite message match), each ALTER issued separately, safely re-runnable
under the MySQL DDL-autocommit crash window. Register in
`MigrationRunner.defaults()` and bump `Schema.CURRENT_VERSION`.

## Interface widening via default methods (the X1 trick)

Sibling to the `Actions` record widening compat-constructor trick already in
the skill. When you extend a loader-facing interface (`EventSubmitter`,
`WorldMutator`) with NBT-carrying overloads and there are 8 cell impls plus
test doubles you don't want to migrate atomically:

```java
public interface WorldMutator {
    void setBlock(String worldId, int x, int y, int z, String targetId, String targetMeta);

    /** v1.3.1 X1 NBT-aware overload — default delegates to legacy. */
    default void setBlock(String worldId, int x, int y, int z, String targetId, String targetMeta,
                          String blockState, byte[] blockEntityNbt) {
        setBlock(worldId, x, y, z, targetId, targetMeta);   // discard the NBT payload
    }
}
```

Every one of the 8 `*WorldMutator.java` cell impls that only overrides the
legacy method keeps compiling untouched — they inherit the default, which
routes NBT-carrying calls back into their legacy override. Sibling waves
override the NBT overloads per cell to actually reconstruct BE / ItemStack /
Entity from the byte[]. Pin the invariant with a regression that runs a
legacy-only test double through the NBT overload and asserts the legacy
method got called (`NbtRollbackFidelityTest.null_nbt_action_takes_the_delegated_legacy_path`).

Same trick works for `EventSubmitter`: 10 NBT-aware default overloads
(`submitBlockBreak(..., String oldBlockState, byte[] blockEntityNbt)`, etc.)
delegate to the pre-1.3.1 non-NBT overload. `Guardian` overrides them with a
`persistNbt()` gate that either routes into the NBT-populating builder path
or delegates back to the legacy overload — zero allocation, zero DAO cost
when the toggle is off (the default).

## `storage.persistNbt` gate + backfill discipline

Ships in a new `Storage` record inside `GuardianConfig`:

```java
public record Storage(boolean persistNbt) {
    public static Storage defaults() { return new Storage(false); }
}
```

The 5-step config widening recipe applies (from the umbrella skill). Ship
TWO backward-compat constructors — one for `(pre-storage, has-language)`,
one for `(pre-storage, pre-language)` — so every existing test call site
keeps compiling untouched. Do NOT bump the wave's cost by migrating 15 test
files.

**Backfill trap (learned this session):** `ConfigLoader.migrateForwardCompat`
already has multiple sequential `if` branches that each rebuild
`GuardianConfig` via the 9-arg `theme`-shim constructor. When you widen
`GuardianConfig` with a new field, EVERY one of those rebuilds must be
updated to preserve the new field, else an operator config that triggers an
earlier backfill (e.g. `purge.autoPurgeTime==null` → pre-W3-B4 backfill)
will lose their explicit `storage.persistNbt=true` because the 9-arg shim
constructor blindly resets it to `Storage.defaults()`. Fix pattern:

```java
work = new GuardianConfig(
    work.database(), work.queue(), work.logFile(), work.actions(),
    work.permissions(), work.lookup(), work.privacy(), newPurge,
    work.storage() == null ? GuardianConfig.Storage.defaults() : work.storage(),
    work.theme(), work.language() == null ? "en_us" : work.language()
);
```

Then add ONE dedicated `if (work.storage() == null) { ... }` branch at the
end of the sequence to catch configs that don't trigger any earlier
backfill. `validate()` gets `if (storage == null) errors.add("storage: section missing")`.

## The three-file test triple (mandatory for X-α gates)

Every X-α-shaped wave (new schema version + producer API surface + downstream
sibling contract) should ship this exact triple:

1. **`V<N>NameMigrationTest`** — v(N-1)→v(N) upgrade on SQLite in-memory,
   idempotent rerun (simulates MySQL DDL-autocommit crash window), fresh
   install ends at `CURRENT_VERSION`, per-dialect DDL keyword assertions via
   `Schema.tableDdlFor(Dialect.MYSQL)` string-contains for e.g. `LONGBLOB`
   vs `BYTEA` (can't stand up MySQL/PG in unit tests, but the DDL text is
   the authoritative source).
2. **`<Feature>RollbackFidelityTest`** — end-to-end round-trip through
   `ActionBuilder` → immutable `Action` record → the NBT-aware mutator
   overload, using a `RecordingMutator` that captures overload arguments
   AND a `LegacyOnlyMutator` that proves the default delegate path works.
   Byte[] identity (`.isSameAs(...)`) rather than deep equality — the
   builder MUST NOT copy the payload on the hot path.
3. **`ActionBuilder<Feature>ResetTest`** — verifies `reset()` clears every
   new field, returns `this` for fluent identity, AND that a reused
   scratch builder produces an `Action` byte-parity with a fresh builder
   (`ThreadLocal<ActionBuilder>` is the v1.3.0 W2 hot path — leaking NBT
   across submits is a correctness bug, not just a memory leak).

## `Action` record widening — 3rd compat constructor

`Action` now carries 22 args (was 17 after v1.1.7 sign metadata, was 14
pre-v4). Ship BOTH the 14-arg and 17-arg overloads as compat-constructors
that delegate to canonical with the new fields null. Every existing
producer, third-party API caller, and internal test that constructs `Action`
directly keeps compiling. `hasNbt()` predicate on the record itself makes
`if (a.hasNbt())` legible in the rollback engine and avoids repeated
null-chain checks.

## What NOT to touch in X1

The prompt was explicit and worth restating: mixin files, `Events.java`,
`RollbackEngine` explosion supplement, `EventGate`, `ExplosionJoinWorker`,
`QueryParser`, `PurgeEngine` — X1 owns storage/action/config/mutator-surface
only. Every cell WorldMutator.java stays UNTOUCHED at X1 land time; the
interface default delegates and sibling waves override per cell in X-β.

## Build discipline (matches umbrella)

```bash
./gradlew -PbuildProfile=coreonly :core:build   # must pass, all tests green
JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64 PATH=$JAVA_HOME/bin:$PATH \
  ./gradlew -PbuildProfile=mc1211 :mc-1.21.1:neoforge:build -x test   # must pass
```

Do NOT commit until every `vg_wave_status` tracker task is complete. Do NOT
tag/push/deploy — X1 is a gate branch, not a release. X-β rebases onto X1
after landing.

## Wave-shape marker for X-α gates in general

Reusable across future Ledger-parity or cross-cutting-schema waves:

- **X-α (solo, 30-60 min):** schema bump + record widening + interface
  widening via default methods + config-record widening + regression triple
  + docs/PERF-NOTES.
- **X-β (parallel, 7 subagents):** each sibling wave owns its per-cell
  overrides + producer wiring. All rebase onto X-α HEAD.
- **X-γ (solo, last):** the wave that touches `Guardian.java` for
  shutdown-ordering / reload-atomicity / final polish. Rebases onto merged
  X-β so it sees every producer's edits.

The pattern generalises to any wave shape where (a) one workstream sets a
storage/API contract every sibling depends on, (b) siblings are file-disjoint
once the contract is stable, and (c) exactly one final wave collides on a
single file the parallel workstreams may have edited.
