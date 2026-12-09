# Config-widening pitfall: reload + boot plumbing

**When to use.** Every time you widen `GuardianConfig` (add a new nested record, a new field on an existing subsection, or a new top-level component). The 5-step widening recipe in the main skill covers the on-disk load + validate + per-world merge path, but misses two follow-up integration points that regressed both X1 (`storage.persistNbt`) and X8 (`rollback.explosionSupplementalReach`) in v1.3.1 despite both waves shipping "successfully".

## The regression pattern

Both X1 and X8 followed the compact-canonical null-backfill shortcut correctly:

```java
public record GuardianConfig(..., Storage storage, Rollback rollback, ...) {
    public GuardianConfig {
        if (rollback == null) rollback = Rollback.defaults();
        if (storage == null)  storage  = Storage.defaults();
    }
    ...
    // + backward-compat overload at the pre-widening arity
    public GuardianConfig(..., 9-arg legacy signature ...) {
        this(..., Storage.defaults(), Rollback.defaults(), ...);
    }
}
```

That backward-compat overload is what regressions land on. In v1.3.1 the sequence was:

1. X1 added `storage`. `Guardian.reloadConfig` called `new GuardianConfig(9-arg-legacy-form)` to assemble the `merged` config for hot-swap. The 9-arg overload defaults `storage` to `Storage.defaults()` — persistNbt reverts to `false` on every reload.
2. X8 added `rollback`. Same pattern — reload's `merged` builder dropped it.
3. Boot-time integration: X8's config value is read by `RollbackEngine`'s 4-arg constructor, but `Guardian.boot()` continued to call the 3-arg `new RollbackEngine(dao, mutator, exec)`, which hard-codes `explosionSupplementalReach = MAX_TNT_REACH`. So even a fresh boot ignored the config knob.

Both bugs are silent: the config field validates and lands in memory, `/vg reload` reports success, no ERROR line surfaces. The only symptom is behavioural — `storage.persistNbt=true` in `config.json` produces no NBT rows after a reload, and `rollback.explosionSupplementalReach=32` never has any effect at all.

## Extended checklist (add to the 5-step recipe)

**5.5 — `/vg config set` write path (the third silent-drop site, v1.3.2 round-3 finding).** `mc-*/{fabric,forge,neoforge}/src/main/java/network/vonix/guardian/mc/*/common/GuardianCommands.java` contains two helpers per cell: `withValue(GuardianConfig c, String key, String value)` and `withActions(GuardianConfig c, GuardianConfig.Actions a)`. BOTH construct a new `GuardianConfig` for the mutated field, and BOTH have historically used the pre-widening backward-compat overload — silently defaulting the newly-added section(s).

Flow that regresses:
```
withValue(c, "theme", "dark")
  → new GuardianConfig(c.database(), ..., c.purge(), c.theme())   // 9-arg overload!
  → next.validate()                                                // still passes
  → ConfigLoader.save(path, next)                                  // persists defaults to disk
  → g.reloadConfig(path)                                           // reads back defaults
```

Once `ConfigLoader.save` writes the stripped record to disk, `ConfigLoader.migrateForwardCompat`'s null-backfill guard never fires on the next load (the section is explicitly `Storage.defaults()`, not `null`). The operator's setting is permanently lost the first time they run ANY `/vg config set` command, even one that touches an unrelated field.

**Impact scales with sibling waves.** X1 shipped `storage.persistNbt`. Y1 activated the whole NBT fidelity pipeline off that toggle. Post-Y1, a `/vg config set theme dark` silently disables NBT rollback — the audit finding that promoted this from P2 to P0 in the round-3 audit.

**Fix.** Every wave that widens `GuardianConfig` MUST audit `withValue` and `withActions` in all 8 cells. Options:
1. Rewrite the helpers to the canonical arity (12-arg as of v1.3.2, more later). 8-cell Python recipe territory — the LHS `new GuardianConfig(c.database()` repeats 11 times per file × 8 cells = 88 sites.
2. Delete the backward-compat constructor(s) after fixing the callers — forces compile-time failure on any future regression.
3. Add `case "storage.persistNbt"` / `case "rollback.explosionSupplementalReach"` cases to `withValue` in the same wave that adds the field, so the operator has a supported way to toggle from in-game.

**Z1 (v1.3.3) closed this with option (1) + (3) combined; DO NOT do option (2).** Deleting the backward-compat overloads would force an atomic 8-cell migration for every future widening — exactly the tax the compact-canonical shim was designed to avoid. Instead:

- Keep the backward-compat overloads on `GuardianConfig` (they exist for tests + sibling waves that don't yet know about the new field).
- Rewrite every `withValue` case + `withActions` helper in ALL 8 cells to the canonical arity via the 8-cell Python recipe. Cells are byte-identical for this block (verified with an md5sum sweep on the `readValue..withActions` span extracted via `awk '/private static String readValue\(GuardianConfig/,/private static boolean parseBool/'`), so a single Python script with the same `old_string`/`new_string` handles all 8 in one pass. Z1's script structure that works cleanly: (a) one `OLD_READ_TAIL` → `NEW_READ_TAIL` insert of new `case "storage.persistNbt" / "rollback.explosionSupplementalReach" / "language"` lines before `default -> null;` in `readValue`; (b) one `OLD_THEME_CASE` → `NEW_THEME_CASE` rewrite since `"theme"` is the ONLY `withValue` case ending in `, value);` instead of `, c.theme());`; (c) global `text.replace(", c.theme());", ", c.storage(), c.rollback(), c.theme(), c.language());")` with a `count(OLD_9ARG_TAIL) == 10` sanity check (9 withValue cases + 1 `withActions` helper); (d) `OLD_WITH_TAIL` → `NEW_WITH_TAIL` at the `actions.mixinHotEvents ... default -> null;` boundary to insert the three new `withValue` cases. Post-run verification grep: `grep -rn "new GuardianConfig(c\.database" --include="GuardianCommands.java" mc-1.18.2 mc-1.19.2 mc-1.20.1 mc-1.21.1 | wc -l` = 14 × 8 = 112, and NO line should end in `, c.theme());` — every hit ends in `c.language());` or `, value);` (the `language` case is the sole one ending in `value);` post-fix).
- Add `withValue` + `readValue` cases for the new field(s) in the same commit, so operators get parity coverage for `/vg config get/set <new.field>`.
- Pin with a core-side `ConfigSetPreservesSectionsTest` that mirrors the exact `withTheme(c, value)` / `withActions(c, a)` / `with<NewField>(c, v)` canonical form as a private static helper in the test. Assert that unrelated `withTheme` / `withActions` calls preserve every widened section. This catches ANY future regression to a shorter ctor form at set time (companion to `ReloadPreservesSectionsTest` at reload time).

**Test-side theme trap.** `GuardianConfig.validate()` rejects any theme not in `KNOWN_THEMES` (`aqua/blue/gold/green/purple/red/white`). Tests that call `.validate()` after `withTheme(c, "dark")` FAIL with `theme: must be one of [...]`. Use `"gold"` / `"purple"` in tests that validate; only use unregistered values in tests that assert the widened section survived without calling validate. Discovered on Z1 when `configSetStorageRoundTrip` failed on validate with `got dark`.

Grep to run BEFORE closing the wave:
```bash
search_files pattern='new GuardianConfig\(c\.database\(\)' target=content
# Expect 88 hits pre-fix (11 × 8 cells). If any hit uses < canonical arity, fix it.
```

**5.6 — `Guardian.reloadConfig` `merged` builder.** Grep for `new GuardianConfig(` inside `core/src/main/java/network/vonix/guardian/core/Guardian.java`. If the call passes fewer args than the canonical record has components, you found the trap. Extend to the canonical arity and decide per section:

  - **Pure data / gate-consulted-per-submit** (e.g. `storage.persistNbt`, `theme`, `language`) → HOT — take `fresh.<section>()`.
  - **Held by a `final` field on an engine created at boot** (e.g. `rollback.explosionSupplementalReach` on `RollbackEngine`) → either add a setter / `volatile` swap on the engine (HOT) OR mark restart-required. Do not silently drop.

Update `Guardian.reloadConfig`'s `hot.add(...)` and `restart.add(...)` reporting to match. The `/vg reload` output is the operator's only feedback that the reload noticed the field.

**5.7 — `Guardian.boot()` engine wiring.** Grep for the engine's canonical constructor call in `Guardian.boot()`. If the wave added an overload accepting the new field, it MUST be called from boot. Common pitfalls:

  - `new RollbackEngine(dao, mutator, mainThreadExec)` when a 4-arg form exists → boot ignores the new knob.
  - `new BatchedAsyncWriteQueue(config.queue().maxSize(), ...)` — same shape.
  - `new EntityBlockChangeCoalescer(coalWindow, coalMax)` — already threads through, use as reference.

The rule: **every new config field must have exactly one boot-time reader**. If you can't find it, the field is dead wire.

## Detection recipe (during widening)

Before shipping the wave, run these two greps:

```bash
# Every place the record is constructed under 8 cells + core.
search_files pattern='new GuardianConfig\(' target=content

# Every place the affected engine is constructed.
search_files pattern='new RollbackEngine\(' target=content   # or whatever engine
```

Both greps should light up in `Guardian.java` (boot + reload) plus tests. If either lights up only in tests, boot or reload is dead. If both light up in `Guardian.java` but the reload site's arity is short, the reload path is silently dropping your section.

## Why the compact-canonical null-backfill trick makes this worse

`public GuardianConfig { if (rollback == null) rollback = Rollback.defaults(); }` was designed to skip `ConfigLoader.migrateForwardCompat` for pure-additive records. It works perfectly at load time — a legacy `config.json` deserialises to `rollback=null`, the compact constructor backfills it, and validation passes.

But the same guard makes reload silent: `new GuardianConfig(8-arg-legacy-form)` calls the backward-compat overload, which passes `Rollback.defaults()` explicitly (not `null`). The compact-canonical guard doesn't fire because `rollback != null`. The value is just wrong — it's the default, not `fresh.rollback()`. No test catches this because most tests exercise `ConfigLoader.load` -> `validate`, not `Guardian.reloadConfig`.

**Rule.** The compact-canonical null-backfill trick DOES NOT excuse you from step 5.6. It just hides the smoke.

## Regression test template

Add a `GuardianReloadPreservesWidenedSectionsTest` under `core/src/test/java/network/vonix/guardian/core/` that:

1. Boots a Guardian with a config where the widened field has a **non-default** value (e.g. `storage.persistNbt=true`, `rollback.explosionSupplementalReach=32`).
2. Calls `guardian.reloadConfig(path)` with the same config on disk.
3. Asserts `guardian.config().storage().persistNbt() == true` AND `guardian.config().rollback().explosionSupplementalReach() == 32` post-reload.

This one file covers every future widening. Piggyback new asserts as sections get added.

## Related waves

- v1.3.1 X1 shipped `storage.persistNbt` — reload dropped it (fixed in v1.3.2 Y3). `/vg config set` write path also dropped it (fixed in v1.3.3 Z1).
- v1.3.1 X8 shipped `rollback.explosionSupplementalReach` — reload AND boot dropped it (both fixed in v1.3.2 Y3). `/vg config set` write path also dropped it (fixed in v1.3.3 Z1).
- v1.3.3 Z1 also lifted `language` into `/vg config set` — was silently reset alongside storage/rollback by every `/vg config set` prior. Same three-plumbing-site defect, same fix pattern.
- Historical W4 `actions.mixinHotEvents` — safe because `actions` is passed whole in the merged builder AND `withActions` in the cells uses the canonical Actions record ctor.
- Historical W3-B4 `purge.autoPurgeTime/Seconds` — reload picks up the value in `merged.purge()` but `AutoPurgeScheduler` was constructed once at boot from an immutable snapshot; fixed in v1.3.2 Y3 by adding `applyConfig(GuardianConfig)` on the scheduler and calling it on reload when `!Objects.equals(old.purge(), merged.purge())`.

The AutoPurgeScheduler case was the same class of bug: engine-holds-immutable-copy-at-boot, reload merges into `config` but the engine reads its own snapshot. The Y3 fix pattern: give the engine an `applyConfig(cfg)` method that hot-swaps its internal state, call it from `Guardian.reloadConfig` gated on section inequality. Reusable for any future engine that needs live-config awareness.

## Regression scoreboard for a widening wave

Every widened section has THREE silent-drop sites. Verify all three per section, per wave:

| Site | Verified by |
|---|---|
| `Guardian.reloadConfig` merged builder | `GuardianReloadPreservesWidenedSectionsTest` |
| `Guardian.boot()` engine ctor | Boot with non-default config, assert engine's internal state |
| `/vg config set` write path (`withValue` + `withActions`, 8 cells) | `ConfigSetPreservesWidenedSectionsTest` — set an unrelated field, assert widened section still on disk |

If your wave only added the field but never touched a caller, you have shipped a dead knob. All three sites need touching, or a written justification for skipping (e.g. "restart-required, boot ctor reads it, reload just re-boots the engine on that field's change").
