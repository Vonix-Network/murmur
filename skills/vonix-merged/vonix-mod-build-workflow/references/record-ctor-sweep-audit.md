# Auditing a completed sub-record canonical-ctor sweep

Companion to `java-record-schema-migration.md`. That reference tells you
how to add a field and how to avoid the backward-compat overload trap in
`reloadConfig`. This reference tells you how to **verify** a claimed
sweep is actually complete across N sister cells — the release-gate
question, not the migration question.

Worked example: **VonixGuardian v1.3.4 AA1** (2026-07-03), Round-4 audit
close-out. Every cell's `/vg config set` switch was reconstructing
`LogFile` via the 4-arg BC shim (dropping `forceSyncOnFlush`, X6) and
`Actions` via the 18-arg shim (dropping W1's 13 CP-parity fields + W4's
`mixinHotEvents`). AA1 claim: 8 LogFile sites + 112 Actions sites (14
arms × 8 cells) fixed. Round-5 job: prove it, find anything missed.

## When to use this reference

Any release-gate audit for a Vonix mod where a prior wave grew a `record`
by ≥1 field AND the mod has a `/vg config set`-style switch (or any
runtime with per-key immutable-record reconstruction). The larger the
record grew and the more case arms in the switch, the more essential
this becomes. Empirically: Actions has 32 components and 15 case arms ×
8 cells = 120 call sites. Manual review of 120 call sites in a diff
reader is a coin flip; you need programmatic verification.

## The audit checklist

### 1. Confirm the canonical shape

Read the record header itself — do NOT infer from the diff:

```bash
grep -nE "public record (Actions|LogFile|Database|...)\b" \
     core/src/main/java/**/GuardianConfig.java
```

Then read the header block to get the definitive ordered field list. This
is the ground truth. Every subsequent check compares against this list.

### 2. Cross-cell parity via normalized-body hash

The strongest evidence that all 8 cells got the same fix is that their
case-arm bodies are byte-identical after normalizing indentation:

```bash
FILES=$(find mc-*/{fabric,forge,neoforge}/src/main \
        -name GuardianCommands.java 2>/dev/null | sort)
for f in $FILES; do
    echo "=== $f ==="
    grep -E 'case "(logFile\.enabled|actions\.)' "$f" \
        | sed 's/^ *//' | md5sum
done
```

Expected: identical MD5 across all 8 cells. Any divergence → sister-tree
regression. Do this BEFORE any deeper structural check — a mismatch here
means you don't need to bother with the rest until parity is restored.

### 3. Programmatic arg-count + position + getter identity

Manual review of a 32-arg constructor is unreliable. Parse the switch
arms and verify each mutation:

```python
# scripts/verify-record-ctor-sweep.py in this skill's scripts/ dir.
# Given: canonical field list (from step 1) and the target file.
# Verify each `new GuardianConfig.Actions(...)` invocation:
#   - has exactly len(canonical) args
#   - has exactly one mutating arg (parseBool/parseInt/parseLong)
#   - the mutating arg's index matches canonical.index(field_from_case_key)
#   - every non-mutating slot at index i references a.<canonical[i]>()
```

This catches three distinct defect classes at once:

- **Wrong arg count** — call binds to a BC-shim, drops fields silently.
- **Wrong mutation position** — the wrong field gets updated (data
  corruption on operator command).
- **Getter identity mismatch** — a slot passes `a.logChat()` when the
  canonical field at that position is `a.logCommands()` (subtle
  field-swap; test coverage often misses this).

The Round-5 verify script for VG AA1 (see
`scripts/verify-record-ctor-sweep.py`) confirmed all 15 Actions arms in
the reference cell had 32 args, correct mutation index, and correct
getter identity for all 31 non-mutating slots. Deploy-blocking checks all
green.

### 4. Adjacent-boundary sweep (what else could be wrong)

The claimed sweep fixed one file per cell. Every OTHER file in the repo
that reconstructs any sub-record must be inspected too — the fix pattern
propagates:

```bash
grep -rn "new GuardianConfig\.\(LogFile\|Actions\|Database\|Hikari\|MigrationTarget\)(" \
     --include="*.java" | \
     grep -v "/build/" | grep -v "/src/test/" | grep -v "GuardianConfig.java"
```

For each hit, classify:

- **Canonical (full arg count, threads every field)** — safe. E.g.
  `PerWorldConfigStore.merge` at 32 args for AA1.
- **BC-shim usage intentional and documented** — safe. E.g.
  `MigrateDbCommand:92` uses `Database(6-arg)` for one-shot migration
  destination materialisation; commit body explicitly whitelists it.
- **BC-shim usage in runtime code path** — DEFECT. Runtime binding to a
  shim silently reverts operator overrides (the trap from the sister
  reference). File a P0 / P1 immediately.

Special-case: some records only expose ONE field via `/vg config set`
(e.g. `Storage(persistNbt)`, `Rollback(explosionSupplementalReach)`).
These have no threading concern — a single-field record's canonical
ctor IS the reconstruction. Note it in the report and move on.

### 5. Backfill paths (records that grow across versions)

If the record grew across ≥2 versions (e.g. `Database` grew
`migrationTarget` at v1.3.0 then `hikari` at v1.3.1 X6), any
`ConfigLoader` backfill path that reconstructs the record when the
newest field is null must be inspected:

```
if (work.database() != null && work.database().hikari() == null) {
    // reconstructs Database with defaults
}
```

Verify the backfill correctly defaults ALL fields added after the
missing-field version. In VG's case: any config missing `hikari` (X6)
predates `rollback` (X8), so `Rollback.defaults()` in the outer
`GuardianConfig` reconstruction is provably correct. Log this reasoning
in the audit report — reviewers should not have to re-derive it.

### 6. Test-coverage evidence

The sweep should ship with a regression test that pins the canonical
shape by mirroring the fixed code (`withLogFileEnabled` /
`withActionsLogBlocks`). Look for the test file, read its assertions,
confirm it exercises the specific field(s) that were dropped by the
prior BC shim. VG AA1 shipped
`ConfigSetPreservesSubRecordFieldsTest.java` — 20 tests, mirrors the
exact cell code, catches future regression to a shorter shim.

No such test in the diff → P2 finding: sweep is correct today but
unprotected against future regression. Recommend adding one before RC.

## Report shape

A release-gate audit report needs three sections:

1. **Executive summary** — one paragraph. RELEASE-READY / v1.X.(Y+1)-required.
   Verdict up top; evidence follows.
2. **Verified closure** — bullet each Round-(N-1) P0/P1 with the specific
   check that closed it (MD5 identity, arg-count parse, adjacent-boundary
   sweep result). Include line numbers.
3. **New findings (P0/P1)** — explicitly list adjacent boundaries reviewed
   AND CLEARED (not just defects found). A "none" section reassures the
   release manager that you looked. Include the intentional BC-shim
   whitelist with justification.
4. **Regressions introduced** — perf + async + test-coverage delta. If
   the sweep changed ~17 getters/arm to ~31 getters/arm and `/vg config
   set` is a one-shot operator command, say so and dismiss the perf
   concern with reasoning. If concurrency surface didn't change, say so.

Do NOT include implementation code in the audit report. It's a
verification artifact, not a diff. Line-number citations only.

## What NOT to do

- **Don't trust the commit body's count without verifying.** VG AA1's
  body claimed "14 arms × 8 cells" but the switch has 15 case arms per
  cell — the already-canonical W4 `actions.mixinHotEvents` arm was
  omitted from the count. Not a defect but a signal to re-derive
  everything from source, not from the changelog.
- **Don't rely on a single regex sweep.** The 6-line
  `grep -rn "new GuardianConfig\..*("` above catches everything but
  produces massive output. Pipe through `grep -v` filters generously
  (`/build/`, `/src/test/`, the record file itself) to keep the
  signal-to-noise usable.
- **Don't confuse "sweep is complete" with "no other defects."** The
  audit MUST expand to adjacent sub-records (Hikari inside Database,
  MigrationTarget inside Database, Storage, Rollback) even if they
  weren't part of the claimed fix. That's the "surviving sub-record
  boundaries" question the release gate is really asking.
