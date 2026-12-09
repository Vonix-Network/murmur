# VG Release-Gate Cross-Mod Parity Audit — Recipe

Runbook for a Round-N "is VG ready to ship?" audit against CoreProtect (Bukkit)
+ Ledger (Fabric) parity. Answers three questions per wave: (a) did the
targeted fix actually land in code, (b) did it land in every cell it needed to,
(c) did it break anything else. Optimised for read-only inspection — no
gradle build required at gate time (jars in `*/build/libs/*-1.3.N*.jar` are
sufficient evidence of a green build).

## Entry checklist

1. `git log --oneline -5` and `git status` on the base commit named in the
   ticket. Confirm HEAD matches. Working tree must be clean.
2. `grep mod_version gradle.properties` — must match the target version.
3. `find . -name '*1.3.N*.jar' -path '*/build/libs/*'` — expect 4 loader cells
   × {main, `-slim`, `-all`, `-sources`} plus `core-1.3.N.jar` +
   `-javadoc.jar`. Missing jars = build was never green; stop and report.

## Config-plumbing waves (Z1-style / Y3-style)

Symptom: a widened `GuardianConfig` field (storage/rollback/language/…) is
silently dropped by some code path — `/vg config set`, `/vg reload`, or a
loader hook — because that path uses a shorter backward-compat `new
GuardianConfig(...)` overload that defaults the new field.

Verification recipe:

```bash
# Count new-ctor sites per cell — every cell must match
for cell in mc-1.18.2/fabric mc-1.18.2/forge mc-1.19.2/fabric mc-1.19.2/forge \
            mc-1.20.1/fabric mc-1.20.1/forge mc-1.21.1/fabric mc-1.21.1/neoforge; do
  f=$(find $cell/src/main -name GuardianCommands.java 2>/dev/null | head -1)
  [ -n "$f" ] && echo "$cell: $(grep -c 'new GuardianConfig(' $f) sites"
done

# Arity histogram — canonical ctor has 11 commas (12 args)
awk 'BEGIN{RS=";"} /new GuardianConfig\(/{gsub(/\n/," "); n=gsub(/,/,",",$0); \
     printf "commas=%d\n", n}' \
     mc-1.20.1/forge/src/main/java/network/vonix/guardian/mc/v1_20_1/common/GuardianCommands.java \
  | sort | uniq -c
```

Expected histogram after a config-plumbing wave closes:

- `commas=11` — normal 12-arg ctor writes.
- Higher counts are fine — they're inline builders where a sub-record is
  inlined (`new GuardianConfig.LogFile(...)` inside the arg list bumps the
  comma count). What you're hunting for is **`commas < 11`** — that's a 9/10/11-arg
  backward-compat call in the write path.

Also verify the write-path helpers themselves:

- `withActions(GuardianConfig c, Actions a)` body must thread
  `c.storage(), c.rollback(), c.theme(), c.language()`.
- Every `withValue(...)` case must reconstruct with the 12-arg form.
- `Guardian.reloadConfig`'s `merged` construction (currently around line
  527) uses the canonical 12-arg with `fresh.storage()`,
  `fresh.rollback()`, `fresh.language()` for the hot-section fields.

Regression pin lives in `core/src/test/.../ConfigSetPreservesSectionsTest.java`.

## Loader-parity waves (Z2/Z3-style — Forge/NeoForge event-bus fallback)

Symptom: mixin sources compile but never load because there's no
`vg.mixins.json` wiring on that cell → whole action-type category
(BURN/IGNITE/FADE/FORM/SPREAD/LEAVES_DECAY/DISPENSE, or hopper transfers,
or /fill /setblock) is silently missing on that loader.

Fast dormancy check:

```bash
# Forge cells only ever wire ONE mixin (RavagerMixin, retained).
# Anything else under forge/**/mixin/*.java means dormant sources.
find . -path '*/forge/*mixin*' -name '*.java' -not -path '*/build/*' \
  -not -name 'RavagerMixin.java'
# Expected: empty output post-Z2/Z3.

# Confirm no Forge cell ships a mixins.json (Forge Y2+ policy)
find . -path '*/forge/*' -name '*mixin*.json' -not -path '*/build/*'
# Expected: empty output.

# NeoForge + Fabric MUST ship one mixins.json each — sanity
find . -name '*mixin*.json' -not -path '*/build/*'
```

Cross-cell handler-count parity (a wave should land the same handlers on
every Forge cell):

```bash
for cell in mc-1.18.2/forge mc-1.19.2/forge mc-1.20.1/forge; do
  f=$cell/src/main/java/network/vonix/guardian/mc/*/forge/ForgeEvents.java
  echo -n "$cell @SubscribeEvent count: "; grep -c '@SubscribeEvent' $f
done
# All three cells MUST report the same count.
```

Then per action type, verify the `submitBurn/submitIgnite/submitFade/…` call
exists in each cell's `ForgeEvents.java` (search inside `classifyAndSubmit`
for natural-block waves). If any submit method is missing on one Forge cell
but present on the other two → cell-drift bug, block the release.

## Reload / concurrency waves (Z4-style)

Two specific invariants to spot-check in `core/src/main/java/network/vonix/guardian/core/Guardian.java`:

1. **Gate-before-config swap order.** The last two writes at the end of
   `reloadConfig` must be, in order:
   ```java
   this.gate = localGate;
   this.config = merged;
   ```
   Reverse order = "submitter reads new config with old hook chain" bug.
   The Z4 close-out is at ~line 723-724 with a rationale block just above.

2. **AutoPurgeScheduler `scheduleGen` stamp.** In
   `core/src/main/java/network/vonix/guardian/core/purge/AutoPurgeScheduler.java`:
   - Field `long scheduleGen` declared.
   - Incremented under `synchronized(this)` inside `scheduleAt(...)`.
   - `runScheduled()` captures `myGen` under the monitor at run entry;
     re-checks in the `finally` block; skips its own `scheduleAt` when
     `scheduleGen != myGen` (means `applyConfig` already installed a fresh
     next-run task).

Regression pins: `ReloadSwapOrderTest`, `AutoPurgeSchedulerNoDoubleScheduleTest`,
`ReloadRebuildsAutoPurgeTest`.

## Version-API pitfalls (auditors WILL mis-flag these)

**Do not report as a defect:**

- `WorldTickEvent` on 1.18.2 Forge vs `LevelTickEvent` on 1.19.2+ Forge.
  Forge renamed the event between MC 1.18 and 1.19; both are correct per
  their target API surface. `mc-1.18.2/forge/.../ForgeEvents.java` will use
  `net.minecraftforge.event.TickEvent.WorldTickEvent` and access `ev.world`;
  1.19.2 + 1.20.1 use `TickEvent.LevelTickEvent` and `ev.level`. Semantic
  parity, NOT a Z-wave defect.
- Forge cells having NO `vg.mixins.json`. Post-Y2/Z2/Z3 that's by design —
  everything routes through the event bus.
- Forge cells missing DISPENSE coverage. That's an acknowledged gap
  documented at `ForgeEvents.java` around the `classifyAndSubmit` region
  and in `docs/PERF-NOTES-1.3.3.md` § Z2. `DispenserBlock#dispenseFrom` is a
  private static funnel without a companion Forge event; Fabric + NeoForge
  cover it via their wired mixin.

## Cross-mod parity target table (post-1.3.3 baseline)

| Surface                | CoreProtect | Ledger | VG Fabric+NeoForge | VG Forge |
|------------------------|-------------|--------|--------------------|----------|
| Block break/place      | ✓           | ✓      | ✓                  | ✓        |
| Container transactions | ✓           | ✓      | ✓                  | ✓        |
| BURN / IGNITE          | ✓           | ✓      | ✓ mixin            | ✓ Z2     |
| FADE / FORM / SPREAD   | ✓           | ✓      | ✓ mixin            | ✓ Z2     |
| LEAVES_DECAY           | ✓           | ✓      | ✓ mixin            | ✓ Z2     |
| DISPENSE               | ✓           | ✓      | ✓ mixin            | **gap**  |
| Hopper push/pull       | ✓           | ✓      | ✓ mixin            | ✓ Z3 tick|
| /fill /setblock        | ✓           | ✓      | ✓ mixin            | ✓ Z3 cmd |
| Chat / commands        | ✓           | ✓      | ✓                  | ✓        |
| Explosions             | ✓           | ✓      | ✓                  | ✓        |

Anything new that a future audit adds should append here as a row, not
create a new table.

## Reporting shape

Executive summary → per-wave closure (Z-wave name, one-line status, code
citations `file:line`, regression-test pin) → surviving P0/P1/P2/P3 with
recommendation on each → new-gap check → cross-mod parity table refresh →
RELEASE-READY / v1.3.N+1-required verdict.

Cite `file:line` for every closure claim. "Grep says the string is there"
without a line number is not audit evidence.
