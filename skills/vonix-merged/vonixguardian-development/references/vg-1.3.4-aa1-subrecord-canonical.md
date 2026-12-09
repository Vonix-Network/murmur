# v1.3.4 AA1 — sub-record canonical ctor sweep

**Generalization of `vg-config-widening-reload-and-boot-plumbing.md`.**
Z1 (v1.3.3) closed the **outer** `GuardianConfig(N-arg)` boundary in `/vg config set`.
AA1 (v1.3.4) closed the **inner sub-record** boundaries — `GuardianConfig.LogFile(N-arg)`,
`GuardianConfig.Actions(N-arg)`, and by extension every future widened sub-record.

The lesson: the widening-canonical-ctor discipline applies **at every record depth**, not
just the outer type. If you widen `Actions` from 18→32 args across releases, every
`new GuardianConfig.Actions(...)` call site in the cells needs the same treatment as the
outer `new GuardianConfig(...)` did.

## The AA1 defect surface

Round-4 audit flagged `LogFile(4-arg)` at `line ~842` of each cell's `GuardianCommands.java`.
Manual grep revealed a much bigger surface: `Actions(18-arg)` at 14 of 15 `actions.*`
case-arms in every cell (lines ~851-864). Only `actions.mixinHotEvents` was canonical —
because W4 added it AS the 32nd arg, so its case-arm was written canonically from day one.
Every other arm dated to the W5-07 era (v1.3.0) when Actions was 18-arg canonical.

**Silent drop mechanism identical to Z1 at outer depth:**

```java
// Z1 outer-boundary defect (fixed in v1.3.3):
withValue(c, "theme", "gold")
  → new GuardianConfig(c.database(), ..., c.purge(), c.theme())   // 9-arg overload
  → drops storage/rollback/language

// AA1 inner-boundary defect (fixed in v1.3.4):
case "actions.logBlocks" -> withActions(c, new GuardianConfig.Actions(
    parseBool(value, key), a.logContainers(), ..., a.entityChangeLogAllEntities()))  // 18-arg overload
  → drops ALL 13 W1 CP-parity fields + mixinHotEvents

case "logFile.enabled" -> new GuardianConfig(c.database(), c.queue(),
    new GuardianConfig.LogFile(parseBool(value, key), lf.directory(),
        lf.gzipRotated(), lf.retentionDays()),  // 4-arg overload — drops forceSyncOnFlush
    a, c.permissions(), ...)
```

Symptom: operator sets `actions.logWaterFlow=true` (off by default because expensive).
Later flips `actions.logBlocks=false` for maintenance. The 18-arg shim silently resets
`logWaterFlow` back to `false`. Worse: the W4 `mixinHotEvents` kill-switch that operators
toggle **off** under overload gets silently toggled back **on** the next `/vg config set
actions.*` — actively re-drowning the queue they were protecting.

## Fix mechanics (reusable across future widenings)

Every non-canonical sub-record ctor call in the cells gets its trailing widened fields
threaded via getters on the source sub-record:

```java
// LogFile(4→5) — thread lf.forceSyncOnFlush()
new GuardianConfig.LogFile(parseBool(value, key), lf.directory(), lf.gzipRotated(),
    lf.retentionDays(), lf.forceSyncOnFlush())

// Actions(18→32) — thread all 13 W1 fields + mixinHotEvents from `a`
new GuardianConfig.Actions(parseBool(value, key), a.logContainers(), ...,
    a.entityChangeLogAllEntities(),
    a.logNaturalBreaks(), a.logTreeGrowth(), a.logMushroomGrowth(), a.logVineGrowth(),
    a.logSculkSpread(), a.logPortals(), a.logWaterFlow(), a.logLavaFlow(),
    a.logFireExtinguish(), a.logCampfireStart(), a.logHopperMetaFilter(),
    a.logDuplicateSuppression(), a.logCancelledChat(), a.mixinHotEvents())
```

## The reusable scanner/fixer (ship as scripts, don't hand-count)

Both the audit ("which sites are non-canonical?") and the fix ("thread widened fields
via getters") are mechanical. Do NOT eyeball 120 ctor sites across 8 cells — parse
the record definitions, count args on every `new GuardianConfig.X(...)` call, and
mechanically inject the trailing getters. Two scripts live under this skill:

- `scripts/count_ctor_args.py` — scans all `.java` under a repo, finds every
  `new GuardianConfig.X(...)`, counts top-level commas (handles nested parens like
  `parseBool(v, k)` and quoted strings), classifies each site as CANONICAL /
  LEGACY-N / NON-CANONICAL-N vs the record's canonical arity. Prints one line per
  defect site. Update the `RECORD_CANONICAL` dict at the top when a new sub-record
  is added or an existing one widens.
- `scripts/fix_cell_ctors.py` — targeted fixer for the `mc-*/*/common/GuardianCommands.java`
  case-arm surface. Currently hard-coded to inject the AA1 tails (LogFile 4→5,
  Actions 18→32). For a future widening (e.g. Actions 32→33 for a new W-wave field),
  copy the script, update `ACTIONS_W1_TAIL` and the `if args == 18` guard to the new
  pre/post arity, re-run.

Post-fix invariant: after running the fixer, `count_ctor_args.py` should report zero
LEGACY-N or NON-CANONICAL-N sites under `mc-*/*/common/GuardianCommands.java`. Test
sites (`core/src/test/**`) intentionally keep legacy shims for compilation-shim
purposes — do NOT sweep those; the shims are documented per-record javadoc as
"backward-compat for callers/tests written before X existed".

## Regression test template

`core/src/test/java/…/ConfigSetPreservesSubRecordFieldsTest.java` (AA1 shipped this) is
the pinning suite. It mirrors the exact fixed cell code as private static helpers
(`withLogFileEnabled`, `withActionsLogBlocks`) so any future regression to a shorter
shim on either sub-record boundary fails at the core-module level before the cells
even build. Structure to copy for the next widening wave:

1. **Fixture** — build a `GuardianConfig` where every field of the widened sub-record
   is flipped away from its default. If the shim drops any field, its default returns,
   and the assertion catches it.
2. **Cell mirror helper** — private static function byte-for-byte matching the fixed
   cell's case-arm. If the cell regresses, the test's mirror will diverge next commit.
3. **Focused tests** — one per obvious defect surface (e.g. `case "logFile.enabled"`,
   `case "actions.logBlocks"`).
4. **Parameterized survival test** — enumerate every field of every touched sub-record,
   verify each survives both mirror helpers. Cheap coverage against future widenings.

## Sites explicitly OUT OF SCOPE for a sub-record sweep

Do NOT fix these on an AA-style sweep; report them and move on:

- `MigrateDbCommand.java` uses `Database(6-arg)` legacy shim to build the migration
  destination descriptor. The 6-arg shim intentionally nulls `migrationTarget` (correct
  — the destination has no cascade) and defaults `Hikari` — intentional, migration is a
  one-shot operator command with its own pool sizing.
- All test files use legacy shims (`Database(5-arg)`, `LogFile(4-arg)`, `Actions(18-arg)`,
  `Actions(31-arg)`, `Permissions(2-arg)`). These are the compilation shims per javadoc
  — they exist so tests written pre-widening keep compiling without atomic monorepo
  migrations. Test suites round-trip through their own `withXxx` helpers or through
  `ConfigLoader.save`+`load`, so any dropped field is exercised at the level the test
  actually cares about.

## Regression scoreboard (extends the outer-boundary one)

For every widened sub-record boundary (not just the outer `GuardianConfig`):

| Site | Verified by |
|---|---|
| Outer `Guardian.reloadConfig` merged builder | `ReloadPreservesSectionsTest` |
| Outer `Guardian.boot()` engine ctor | Boot with non-default cfg, assert engine state |
| Outer `/vg config set` write path (`withValue` 8 cells) | `ConfigSetPreservesSectionsTest` (Z1) |
| **Sub-record ctor call sites in `/vg config set` (`withActions`, `withLogFile...`, etc.) 8 cells** | **`ConfigSetPreservesSubRecordFieldsTest` (AA1)** |

The last row is the AA1 addition. Every future widening of a sub-record (not just the
outer record) needs this row's checkbox ticked.

## Build gotchas encountered

- **Fabric cells cannot share a gradle invocation.** `fabric-loom` throws
  `class BuildSharedServiceManager$Inject cannot be cast to class BuildSharedServiceManager`
  when multiple fabric cells are configured in one gradle project graph. Build them
  per-cell: `./gradlew -PbuildProfile=mc1182 :mc-1.18.2:fabric:compileJava` etc. This is
  documented in `settings.gradle` comments but easy to miss when trying to batch-verify
  the sweep across all 4 fabric cells at once.
- **Known-flaky :core:test.** Two tests are timing/perf-sensitive and can fail on first
  run under load, pass on retry — do NOT panic on a single failure:
    - `GuardianAPIExtendedTest.queueLookup_filters_pending_queue_snapshot` — queue
      timing race.
    - `BenchExplosionAffectedListJoinTest.serverThreadWallTime_reducedByAtLeast90Percent`
      — perf bench hits ~78% instead of ≥90% under CPU contention.
  Rerun `./gradlew -PbuildProfile=coreonly :core:build` — both should pass on the second
  attempt. If they fail twice in a row on your changes, THEN suspect regression.

## Historical waves at sub-record depth

- **AA1 v1.3.4** — LogFile 4→5, Actions 18→32 across 8 cells (this wave, 120 sites)
- **W4 v1.3.0** — Actions 31→32 (`mixinHotEvents`): the `actions.mixinHotEvents` case-arm
  was written canonically because W4 both added the field AND the case-arm in the same
  commit. Only shim uncaught was the one AA1 fixed (that arm survives because the wave
  was self-consistent).
- **W5-07 v1.3.0** — Actions 18→31 (13 CP-parity toggles): this is the widening AA1
  closed out. The wave shipped the ctor + defaults + validation + on-disk migration
  correctly, but never audited the `/vg config set` sub-record ctor sites — because Z1
  didn't yet exist to teach the pattern, and Z1 only grepped the OUTER boundary.
- **X6 v1.3.1** — LogFile 4→5 (`forceSyncOnFlush`): same story. AA1 closed out.

Every future sub-record widening MUST run `scripts/count_ctor_args.py` at wave-close.
Non-canonical sub-record sites are silent-drop bugs — no compile error, no runtime
warning, just a config knob that silently reverts to default on the operator's next
`/vg config set` command.
