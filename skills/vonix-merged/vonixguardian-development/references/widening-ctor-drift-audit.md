# Widening-ctor drift defect class (VonixGuardian)

## The defect class in one sentence

When a `record` or sub-record gains a field, every legacy back-compat
constructor becomes a silent operator-override reset waiting to happen —
call sites that predate the widening keep compiling, keep passing the
old arity, keep routing through the shim, and keep dropping the widened
field back to a hardcoded default. No NPE, no crash, no test failure
from the compiler's perspective. Just a silent revert of whatever the
operator set.

## History in VG

Every audit round has found more of these. Same shape each time:

- **Z1 (v1.3.3):** widened outer `GuardianConfig` at cell `/vg config set`
  call sites — reset `storage.persistNbt`, `rollback.explosionSupplementalReach`,
  `language`.
- **Y3 (v1.3.2):** `Guardian.java` reload merge used 9-arg
  `GuardianConfig(...)` shim, resetting storage/rollback/language on
  every `/vg reload`.
- **AA1 (v1.3.4):** widened sub-records `LogFile` (X6 `forceSyncOnFlush`)
  and `Actions` (W5-07 13 CP-parity toggles + W4 `mixinHotEvents`) at
  cell `/vg config set` case-arms. 120 sites (8 cells × 15 arms).
- **Round-5 audit (post-v1.3.4):** SURVIVING in `ConfigLoader.migrateForwardCompat`
  at 6 call sites using the 11-arg pre-X8 `GuardianConfig(...)` shim,
  silently resetting `rollback.explosionSupplementalReach` on any
  legacy-upgrade backfill path.
- **BB1 (v1.3.5):** closed the Round-5 finding. Threaded
  `work.rollback() == null ? Rollback.defaults() : work.rollback()` at
  the 10th positional arg of all 6 sites (lines 137, 150, 159, 173, 192,
  273). Pattern is identical to Z1/AA1 fix: null-check + fall-through to
  `.defaults()`, matching sibling `storage`/`language` null-guards
  already on the same call sites. Two regression test files (4 tests)
  pin the survival guarantee: one for custom-value preservation across
  the terminal rewrite branch + purge backfill branch, one for the
  fully-pre-X8 no-rollback-section input → clean migration to defaults.
- **CC1 (v1.3.6):** test-code sweep. 100 back-compat ctor call sites
  across 24 test files rewritten to canonical arity in one commit, plus
  `@Deprecated(since="1.3.6", forRemoval=true)` on all 7 shim overloads
  in `GuardianConfig.java` (outer 11/10/9-arg + `Database` 5/6-arg +
  `LogFile` 4-arg + `Permissions` 2-arg). The deprecation is what makes
  IDE warnings and `-Xlint:deprecation` light up on future drift —
  without it CC1's sweep would silently rot. Reusable transformer:
  `scripts/fix_test_ctors.py` (also has `--verify` mode for
  shim-detection without editing). Technique + pitfalls in
  `references/test-ctor-canonicalization-cc1.md`. Distinct from
  `scripts/fix_cell_ctors.py` because cell code threads live getters
  while test code needs literal defaults + `.defaults()` factories.

Track record: every round that widened a record has left a defect at the
next record boundary up. Assume the next widening will do the same
unless the audit explicitly grep-verifies it didn't.

### Latent same-defect-class site as of v1.3.5

- **`core/src/main/java/network/vonix/guardian/core/storage/dbmigrate/MigrateDbCommand.java:94`**
  builds a short-lived destination `GuardianConfig` wrapper via the pre-X1
  **9-arg** `GuardianConfig(...)` shim (drops `storage`, `rollback`,
  `language`). The AA1 reference noted only the inner `Database(6-arg)`
  shim on line 92 as intentional (which it is — migrationTarget nulled,
  Hikari defaulted). But the outer 9-arg wrapper ctor on line 94 is the
  same-defect-class trap: it drops storage/rollback/language, and while
  none of those fields currently influence migration copy semantics
  (wrapper opens → `StorageFactory.open` → `destDao.init()` → close), it
  becomes a live bug the moment MysqlDao/PostgresDao `init()` starts
  consulting `storage.persistNbt` or any other widened field. NOT a
  release blocker for v1.3.5 (no live-runtime symptom today), but flagged
  for a v1.3.6/v1.4.0 cleanup wave. Fix pattern: widen line 94 to the
  canonical 12-arg form threading `g.config().storage()`,
  `g.config().rollback()`, `g.config().language()`. Same LOC shape as BB1.

## A widened `boolean` is a silent default, not an absent key

Every case above assumes the new field's shim default is *harmless*. When the new
component is a primitive `boolean`, the default is `false`, and Gson maps an
absent JSON key straight onto that `false` — so every existing config file
silently acquires an explicit "off" the operator never chose.

Confirmed shape: `database.updateSchema` was specified as "absent means migrate"
(the behaviour of every prior release) but declared `boolean`. Gson deserialises
a missing key to `false`, so the first boot after upgrade would have refused to
migrate and failed closed — for every installed server, on a field nobody set.

Rule: **a widening whose correct default is `true` must be declared boxed
(`Boolean`), with `null` meaning "key absent" and a named resolver
(`updateSchemaEnabled()`), never a bare primitive.** The resolver is the single
place that interprets absent-versus-explicit, so call sites cannot re-derive it
and disagree. A primitive is only safe when `false` genuinely equals the
pre-requiring behaviour.

Test both directions: an absent key resolves to the old behaviour, and an
explicit `false` is honoured. A test that only constructs the record with a
literal `true` proves neither.

## `with*` copy helpers are shims wearing a different name

The record's `withField(...)` convenience methods are the same defect class as
the legacy constructors: each hand-spells the full component list, so adding a
component silently resets it in every helper you did not update. Confirmed: after
widening `Actions`, the `withItemBlacklist` and `withEntityChangeAllowlist`
helpers rebuilt the record from their own field list and would have wiped the new
`actionTypeBlacklist` on every `/vg config set` — exactly the operator-override
reset AA1 fixed one level up.

Grep the helper set in the same pass as the constructors:

```bash
grep -n 'public [A-Z][A-Za-z]* with' core/src/main/java/.../GuardianConfig.java
```

A helper that passes a literal (`List.of()`, `0`, `false`) where a sibling passes
a component name is the bug — it should thread `actionTypeBlacklist`. A helper
passing `List.of()` for the one field it exists to replace is correct.

## Adding an enum variant is an exhaustive-switch break in every cell

Not a widening defect, but it lands in the same compile gate and reads like one.
A new `SkipReason` / `ActionType` / status variant makes every non-wildcard
`switch` expression over it a compile error — including the operator-facing label
helpers inside the loader cells, which are the copy-paste-heavy code most likely
to hold a hand-written switch. **The core suite stays green**, because core's own
switches live in the file you just edited; the break appears only when a cell
compiles, so `:core:test` passing is not evidence the jar will package.

Fix by letting the compiler enumerate: build the *cell* (`:mc-<ver>:<loader>:build`),
not just core, and give a complete arm per variant with wording that matches the
result formatter's own label. Do not add `default ->` to silence it — a wildcard
on an operator-facing label switch guarantees the next variant prints nothing.

Find the affected switches before building:

```bash
grep -rln 'case AUDIT_ONLY' --include='GuardianCommands.java' mc-*/
```

## How to audit for it — the drill

1. **List every widened record / sub-record in the release window.**
   Read `CHANGELOG.md` and the target `NIGHTSHIFT-vX.Y.Z.md`. For each
   widened record, note both the OLD arity and the NEW arity.

2. **Grep for every construction site.** For each widened type `T`:
   ```
   search_files pattern='new T\('  # everywhere in the repo
   ```
   Cell code, core code, tests. Then cross-reference against the
   canonical arity in the record declaration.

3. **Count args per call site.** Cheap trick — the ctor calls are on one
   line each in the cells:
   ```
   grep 'new GuardianConfig.T(' file | tr ',' '\n' | wc -l
   ```
   Expected: N+1 for an N-arg ctor. Off-by-more-than-1 = shim call.
   For wrapped calls like `withActions(c, new Actions(...))` the count
   picks up the wrapper's args too — sanity-check the sample line.

4. **Verify every shim ctor at the record declaration** is either
   `@Deprecated` or intentional. Missing `@Deprecated` is a P3 finding
   worth reporting because it disables static-analysis nudging.

5. **Distrust the doc.** Every round's PERF-NOTES-1.3.x.md has claimed
   "the other files were verified canonical". Verify by grep, not by
   trust. AA1's doc claimed `ConfigLoader.java` was canonical — it
   wasn't (Round-5 found 6 surviving sites).

## Severity classification for widening-ctor findings

- **P0** — widened field survival matters for a non-optional runtime
  guarantee AND the shim path is on a hot code path (every request,
  every reload). Example: Y3 pre-fix — every `/vg reload` silently
  reset persistNbt.
- **P1** — widened field survival matters, but the shim path is on a
  cold/upgrade code path (legacy config migration, once-per-lifetime).
  Example: Round-5 finding — `ConfigLoader.migrateForwardCompat`
  drops rollback only when a pre-X6/X1/X8 backfill branch fires.
- **P2** — a doc claim is false but no operator-visible defect
  survives. Report it because the false claim will mislead the next
  audit round.
- **P3** — cosmetic/hardening: missing `@Deprecated`, style drift on
  shim declarations. Report but do not block release.

## Sites that DO NOT need re-verification each round (unless changed)

- `PerWorldConfigStore.merge` — reads a JSON object per field; no ctor
  drift possible if every widened field has a corresponding
  `bool(o, "fieldName", root.fieldName())` line. Grep for the new field
  name in this file after every widening.
- Test fixtures in `core/src/test/java/…` — historically used shim
  ctors so tests keep compiling as fields widen. **As of CC1 (v1.3.6)
  test code is canonical too.** New test code should build via
  `GuardianConfig.defaults()` + copy-with helpers OR use canonical
  arities directly; do NOT reintroduce shim calls. Verify with
  `python3 scripts/fix_test_ctors.py --verify <files...>` before merge.

## The release-gate recommendation heuristic

- If AA1-style sub-record sweep landed AND all cell case-arm sites are
  canonical: mainline sweep is real.
- If ANY producer at the widened record's OWN boundary (not a
  sub-record boundary) is dropping the field via a shim, **v1.3.x+1
  required** — it's the same defect class the release supposedly
  closed. Shipping it means shipping a lie in the perf notes.
- Trivial-fix threshold: if the surviving surface is <10 call sites
  and the fix is threading `.field()` at each site, v1.3.x+1 is
  cheap. Recommend it.
- Ops-urgency override: if v1.3.x MUST ship, document the operator
  workaround (usually "re-apply setting X after first startup on
  legacy configs"). Never ship without documenting.

## Report shape that has worked

1. **Executive summary** — what the release claimed to close, whether
   it did, headline P0/P1/P2 findings.
2. **Verification table of the claimed sweep** — one row per cell,
   one column per widened record, ✅/❌ status. Shows the sweep is
   real.
3. **Surviving findings by severity** — P0 first, each with file+line
   citations and reproduction reasoning (what operator condition
   triggers the drop).
4. **New gaps or regressions introduced** — usually "None." for a
   pure widening sweep, but check.
5. **Where VG stands vs CP/Ledger now** — the parity delta framing
   the user actually cares about.
6. **Recommendation** — RELEASE-READY or vN.M.P-required — with the
   trivial-fix LOC estimate if the latter.
7. **Bulletized summary at the end** — mirror of the exec summary so
   the user can skim the last screen.
