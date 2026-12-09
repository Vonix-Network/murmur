# CoreProtect/Ledger next-update parity + optimization audit

Use this reference when WeedMeister asks to make VonixGuardian match CoreProtect/Ledger behavior, harden rollback, or optimize modded grief logging under real server load.

## Reference discipline

- CoreProtect source is the semantic target: `/root/staging/coreprotect-ref/CoreProtect`.
- Ledger source is the Fabric/mixin reference: `/root/staging/ledger-ref/Ledger`.
- Both references are LGPL; VG is MIT. Study behavior, action taxonomies, hook maps, and smoke scenarios only. Do not copy code.
- Treat VG as a modded-world protection/grief logger/lookup/rollback system, not merely a Bukkit clone.

## Audit lessons from 2026-07 next-update pass

### 1. Rollback reachability: keep plan and engine in sync

A real defect appeared where `RollbackEngine` had mutation code for expanded action families, but `RollbackPlan.isRollbackable()` still skipped those actions. Future work must pin both sides together.

Best-practice pattern:

- Put the canonical action allow/refuse decision in one place: `RollbackEngine.isRollbackable(ActionType)`.
- Make `RollbackPlan.isRollbackable(Action)` delegate to it.
- Add a regression test like `RollbackExpansionParityTest.engineAndPlanRollbackableContractsStayInSync()`.
- Test both:
  - admitted/mutated actions: `BURN`, `IGNITE`, `FADE`, `FORM`, `SPREAD`, `LEAVES_DECAY`, `BUCKET_EMPTY`, `BUCKET_FILL`, `ENTITY_CHANGE_BLOCK`, `HOPPER_PUSH`, `HOPPER_PULL`, `STRUCTURE_GROW`, `PORTAL_CREATE`
  - intentionally audit-only/unsafe actions: `DISPENSE`, pistons until source state is tracked, inventory/craft, entity spawn/interact, hanging place/break until remove-entity API exists, chunk populate, click, chat/command/sign/session/username.

Target test command:

```bash
./gradlew -PbuildProfile=coreonly :core:test --tests 'network.vonix.guardian.core.rollback.RollbackExpansionParityTest'
```

### 2. QueryFilter copy hazards: preserve new record fields

When `QueryFilter` grows, every positional `new QueryFilter(...)` copy must preserve the new field. The next-update pass found `RollbackEngine.withRolledBack(...)` dropped `worldEditPlayer`, which would break `r:#we` rollback/restore selection filters.

Required regression pattern:

```java
RollbackPlan rollback = engine.plan(weFilter, RollbackResult.Mode.ROLLBACK, null);
RollbackPlan restore = engine.plan(weFilter, RollbackResult.Mode.RESTORE, null);
assertThat(rollback.originalFilter().worldEditPlayer()).isEqualTo(worldEditPlayer);
assertThat(restore.originalFilter().worldEditPlayer()).isEqualTo(worldEditPlayer);
```

Also check `PurgeEngine.olderThan(...)`, `QueryFilter.withDefaultWorld(...)`, and any future copy helpers when adding fields.

### 3. NeoForge mixin resources must be declared explicitly

Finding: 1.21.1 NeoForge mixin classes existed, but no mixin config was present in resources and `neoforge.mods.toml` did not declare it. Source-present mixins do nothing unless the loader sees the config.

Fix pattern:

- Add `mc-1.21.1/neoforge/src/main/resources/vg-neoforge.mixins.json` with package `network.vonix.guardian.mc.v1_21_1.neoforge.mixin` and every intended mixin class.
- Add to `META-INF/neoforge.mods.toml`:

```toml
[[mixins]]
config = "vg-neoforge.mixins.json"
```

Verification:

```bash
./gradlew -PbuildProfile=mc1211 :mc-1.21.1:neoforge:processResources :mc-1.21.1:neoforge:compileJava -x test
./gradlew -PbuildProfile=mc1211 :mc-1.21.1:neoforge:build -x test
```

Runtime smoke still needed for actual mixin application: boot 1.21.1 NeoForge server and verify burn/ignite/fade/spread/leaves/dispense paths insert rows.

### 4. Coalescers must be hard-capped, not best-effort only

A modded server can produce high-cardinality fresh entity-block events inside the coalesce window. If eviction only removes expired keys, the map can exceed `maxTracked` despite being described as bounded.

Best-practice behavior:

- If `size >= maxEntries`, evict expired entries.
- If nothing was evicted and size is still at cap, fail closed: drop the new event and increment a `capDrops` metric.
- Expose `capDrops` through `/vg status` so operators can see when high-cardinality modded entity grief is being sacrificed for heap safety.

Regression test:

```java
EntityBlockChangeCoalescer c = new EntityBlockChangeCoalescer(60_000L, 32);
for (int i = 0; i < 320; i++) c.shouldLog("dragon-" + i, "world", i, 64, i);
assertThat(c.size()).isLessThanOrEqualTo(32);
assertThat(c.capDrops()).isGreaterThan(0L);
```

### 5. `/vg status` is the diagnostic surface

When adding flood controls or optimization counters, surface them in `GuardianStatus`, not as steady-state WARN spam. Coalescer status should include:

- `active`
- `suppressed`
- `passed`
- `evictions`
- `capDrops`

Add a status test that boots `Guardian`, submits repeated and high-cardinality entity-change events, and asserts the rendered report contains the new metric labels.

### 6. Remaining parity risks before claiming “100%”

Do not present build success as full behavior proof. Remaining classes of work need live or GameTest proof:

- Fabric lacks full CoreProtect block-state coverage: fire burn/ignite, ice/fade, block form/spread, leaves decay, dispense.
- Large rollback planning still materializes all matching actions and enqueues all mutation batches. Needs cap/streaming/progress/cancel for real grief-scale rollback.
- Fabric vs Forge/NeoForge modded entity attribution policy is inconsistent: Fabric can resolve and pass player-attributed modded entity grief before allowlist gating; Forge/NeoForge gate by entity type first. Align deliberately and test flood behavior.
- Explosion rollback fidelity is weaker if only a capped coordinate string is stored; CoreProtect/Ledger-style per-block old-state capture should be considered for reliable restore.
- Container/hopper/automated transport coverage remains weaker than CoreProtect/Ledger until hopper push/pull and non-player transport are live-captured and tested.
- Hanging entity and entity-interaction fidelity needs remove/restore APIs before it can be considered rollback-complete.

## Quick verification bundle used during the pass

```bash
./gradlew -PbuildProfile=coreonly :core:test \
  --tests 'network.vonix.guardian.core.diagnostics.GuardianStatusTest' \
  --tests 'network.vonix.guardian.core.rollback.RollbackExpansionParityTest' \
  --tests 'network.vonix.guardian.core.rollback.RollbackPlanTest.planPreservesWorldEditPlayerWhenNormalizingRolledBackState' \
  --tests 'network.vonix.guardian.core.queue.EntityBlockChangeCoalescerTest'

./gradlew -PbuildProfile=coreonly :core:build
./gradlew -PbuildProfile=mc1211 :mc-1.21.1:neoforge:build -x test
```

Known non-blocking output: core javadoc currently emits pre-existing unresolved-link warnings; do not treat those as failures unless the task is specifically documentation hygiene.
