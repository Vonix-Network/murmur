# Java record schema migration across a multi-loader monorepo

When a Vonix mod's config is modeled as a Java `record` (e.g.
`GuardianConfig.Actions`, `ForkGuardianConfig.Handler`) and you need to add
a field, the change ripples to a **fixed set of edit sites**. Doing the
edit in the wrong order (or forgetting a site) causes a compile break in a
sister cell that CI catches but local `-PbuildProfile=forgeonly` may not.

## The seven sites (every record-field addition)

For a change that adds field `newField` to record `Foo` in `core/`:

1. **Record declaration** — add `newField` to the parameter list and to
   the javadoc.
2. **`defaults()` factory** — pass a sensible default for `newField` at the
   constructor call. Add a one-line comment explaining WHY that default
   (users read this to understand behavior on upgrade).
3. **Validator** — if the field has invariants (non-null, bounds, non-empty,
   element type), add a check in the aggregate validator.
4. **YAML load path** — usually `ConfigLoader` / `GuardianConfigLoader` /
   equivalent SnakeYAML mapper. Ensure the reader tolerates the field being
   ABSENT in old configs (fall back to default). This is the upgrade-safety
   test: a v1.1.3 `guardian.yml` in-place with the new v1.1.4 jar must not
   throw at load time.
5. **YAML dump path** — the writer that materializes `defaults()` to the
   packaged `guardian.yml` template. Verify the new field appears with a
   comment that says what it does.
6. **All producer sites** — every `new Foo(...)` call in the codebase. In a
   Vonix monorepo this includes:
   - `core/src/test/**` — unit-test fixtures.
   - `mc-<ver>/<loader>/src/main/**` — mod-side wiring if the loader ever
     constructs the record directly (rare — usually only `core` does).
   - **Do NOT rely on your memory. Run `grep -rn "new Foo(" --include='*.java'`
     first.** Missed producer sites are the #1 cause of "compiles locally,
     CI fails on the OTHER loader."
7. **All consumer sites (filter/gate handlers)** — every place that reads
   an existing field to decide whether to fire an event now also has the
   opportunity/requirement to read `newField`. For a flag added to gate
   log spam (VG 1.1.4 `logEntityBlockChanges`), the four event-handler
   sister trees (`mc-1.18.2/forge/`, `mc-1.19.2/forge/`, `mc-1.20.1/forge/`,
   `mc-1.21.1/neoforge/`) each need the identical gate at the top of the
   handler. Use `parallel-sister-tree-edits` skill for the fan-out.

## Order that works

Do sites 1 → 2 → 3 first (in `core/`), then confirm `core:compileJava`
passes:
```bash
./gradlew :core:compileJava
```
If this fails, you missed a `defaults()` or validator update. Fix before
touching any sister tree.

Then do sites 4 → 5 (still in `core/`), then 6 (grep-driven), then 7
(parallel across sister trees).

## Upgrade-safety unit test (mandatory)

Add a test in `core/src/test/**` that loads a v(N-1) YAML fixture with the
new jar and asserts the field defaults correctly:

```java
@Test
void loads_prior_version_yaml_with_new_field_defaulted() {
    String priorYaml = readTestResource("configs/v1.1.3-guardian.yml");
    GuardianConfig cfg = ConfigLoader.parse(priorYaml);
    assertThat(cfg.actions().logEntityBlockChanges()).isFalse(); // default
    assertThat(cfg.actions().entityBlockChangeAllowlist()).isEmpty();
}
```

Without this, you'll ship a jar that throws `MarkedYAMLException: expected
key 'entityBlockChangeAllowlist'` on every existing server's first boot.

## Why records make this harder than a builder-based config

Records have no field defaults at the language level. The compiler will
NOT flag a `new Foo(a, b, c)` call that's missing the new arg — it'll
flag a compile error, but only in files that call the constructor. If a
sister cell has its own test fixture calling `new Actions(...)` positionally,
that cell's build breaks while `core/` is happy. The grep in step 6 is not
optional.

## The backward-compat overload trap (silent defaults on every reload)

**The single most dangerous pattern this class of change creates.** When
site 6 finds an existing `new Foo(a, b, c, ... nine args)` call and the
record now has 12 components, the *ergonomic* fix is to add a
backward-compat overload:

```java
// GuardianConfig.java — 9-arg overload for legacy callers/tests
public GuardianConfig(Database database, Queue queue, LogFile logFile,
                     Actions actions, Permissions permissions, Lookup lookup,
                     Privacy privacy, Purge purge, String theme) {
    this(database, queue, logFile, actions, permissions, lookup, privacy,
         purge, Storage.defaults(), Rollback.defaults(), theme, "en_us");
}
```

This overload is CORRECT for tests and for GuardianConfigLoader's forward-
compat backfill. It is CATASTROPHIC when a runtime code path — like
`Guardian.reloadConfig` rebuilding a merged config on every `/vg reload` —
silently binds to it. The rebuilt config drops the operator's `storage`,
`rollback`, and `language` values back to `defaults()` every time the
operator reloads. No compile error. No warning. The mismatch only surfaces
in production when someone notices `storage.persistNbt=true` isn't
persisting NBT after a `/vg reload`.

**Rule**: after adding a record field, `grep -rn "new <RecordName>("`
must yield ONLY two acceptable classes of call site:

1. **Canonical** — call passes the full component count. Safe.
2. **Backward-compat overload** — call is one of your intentional
   compatibility surfaces (Gson deserializer, test fixture, legacy
   YAML mapper). Safe.

Any RUNTIME `new <RecordName>(...)` call that binds to the compat overload
by omission — especially in reload/hot-swap/config-merge paths — is a
latent regression. Audit these on every field addition, not just the one
that added the field.

**Concrete audit checklist**:

- `Guardian.reloadConfig` and equivalent per-mod hot-swap methods.
- Any command handler that constructs a config to preview/dry-run.
- Any `applyOverrides(cfg)` / `withHotFieldsFrom(fresh)` helper that
  rebuilds a config from two sources.
- Any migration writer that rewrites config to disk.

VG v1.3.2 Y3 (2026-07-03) is the worked example. X1 (v1.3.1) added
`storage`, X8 added `rollback`, an earlier wave added `language`.
`Guardian.reloadConfig` at line 512 continued to use the 9-arg overload
introduced when the record still had 9 components; the merged config
silently reverted every operator override on every `/vg reload` for two
version bumps. Round-2 perf audit surfaced it. Fix was to switch the call
to canonical 12-arg + add hot list entries for the three sections + add
regression tests pinning survival across reload.

**Regression test template** (attach one per section that could be
silently reverted):

```java
@Test
@DisplayName("<section> survives /vg reload (compat-overload trap guard)")
void reloadPreservesSection(@TempDir Path tmp) throws Exception {
    Path cfgPath = tmp.resolve("config.json");
    GuardianConfig initial = fullCfg(tmp, /*operatorSetValue*/...);
    ConfigLoader.save(cfgPath, initial);
    Guardian g = Guardian.boot(ConfigLoader.load(cfgPath), ...);
    try {
        g.setConfigPath(cfgPath);
        assertThat(g.config().<section>().<field>()).isEqualTo(operatorSetValue);

        // Reload from the same on-disk file — pre-Y3 would revert.
        Guardian.ReloadResult r = g.reloadConfig(cfgPath);

        assertThat(r.errors()).isEmpty();
        assertThat(g.config().<section>().<field>())
            .as("reload must NOT revert <section>.<field> to defaults")
            .isEqualTo(operatorSetValue);
    } finally { g.close(); }
}
```

The `as()` clause is not decoration — it makes the failure diagnosable
without hunting through git history to remember what P0-1 was.

## Hot-swap plumbing for the field (when it's HOT, not restart)

Once you've fixed the compat-overload trap in `reloadConfig` so the field
survives reload, decide whether the runtime engine reading the field
needs a live update:

- **Fields consumed as `config.section().field()` on every use** (e.g.
  `logFile.enabled`, `theme`, `language`): the swap of the volatile
  `this.config` reference IS the hot-swap. Nothing else needed.
- **Fields captured into a `final` field on an engine at boot** (e.g.
  `RollbackEngine.explosionSupplementalReach` was captured at
  construction): the reload path needs to either rebuild the engine OR
  add a setter. Prefer the setter — engine rebuild ripples through hook
  registration, undo stacks, and background workers.
  1. Change the field from `final int` to `volatile int` on the engine.
  2. Add `public void setX(int newValue)` with the same validation the
     constructor performed.
  3. Add `public int getX()` accessor for tests and `/vg status`.
  4. Call `engine.setX(merged.section().field())` from `reloadConfig`
     after the config swap, guarded by a `try/catch` that records to
     the `errs` list.
  5. Add an atomic-publication test that confirms concurrent
     writer + reader observe only writer-set values (never a torn read).
     100k iterations across two threads with an `AtomicInteger`
     bogus-read counter is enough.
- **Fields consumed by a running daemon** (e.g. `AutoPurgeScheduler` reads
  `retentionSeconds` and `runTime` at construction and schedules a
  `ScheduledFuture` from them): add an `applyConfig(GuardianConfig)`
  method that cancels the pending task, mutates volatile fields, and
  reschedules. Same pattern; volatile fields + synchronized applyConfig.
  Do NOT rebuild the scheduler instance — the reload path holding a
  reference to the old one gets stale.

Every field promoted from `final` to `volatile` on an engine or daemon
needs a one-line comment saying why (references the audit finding), so
a future dev doesn't "clean it up" back to `final` and re-open the bug.

**Alternative**: some Vonix mods use a nested `record` + a companion
`Builder` object. Builders survive field additions gracefully because
callers use `.newField(x)` — omitting it takes the default. Consider
migrating to a builder shape when a record has grown past ~10 fields OR
when you're on the second field-addition in a single minor version.
`GuardianConfig.Actions` at 15 fields (2026-07-01, v1.1.4) is at the
threshold; if v1.1.5 needs another field, migrate to a builder first.
