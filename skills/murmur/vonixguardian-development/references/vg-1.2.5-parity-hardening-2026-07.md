# VG 1.2.5 parity hardening notes (2026-07)

Session class: VonixGuardian CoreProtect/Ledger-class parity hardening across Fabric/Forge/NeoForge cells.

## Durable implementation lessons

### Fabric parity means real mixin implementations, not JSON wiring

When closing Fabric parity gaps, verify both:

1. `vg.mixins.json` includes the mixin class names for every MC cell.
2. The corresponding `*Mixin.java` and bridge methods exist and compile in every Fabric cell.

For fire/fade/spread/leaves/dispense/form parity, the durable pattern was:

- Add `FireBlockMixin`, `IceBlockMixin`, `LeavesBlockMixin`, `SpreadingSnowyDirtBlockMixin`, `DispenserBlockMixin`, and `ConcretePowderBlockMixin` across `mc-1.18.2`, `mc-1.19.2`, `mc-1.20.1`, `mc-1.21.1` Fabric cells.
- Keep Fabric mixins thin: capture old/new block state at the injection point, then delegate to `FabricMixinBridge`.
- For FORM/concrete powder, do not forget this is a distinct CoreProtect-style action from SPREAD/FADE.
- Verify with per-profile compile tasks, not aggregate Fabric builds.

### NeoForge mixins: avoid direct core refs during mixin bootstrap

A previous NeoForge `1.21.1` mixin declaration crashed at runtime even though compile passed. The working hardening pattern:

- Keep mixin classes free of direct `core` references during mixin load.
- Delegate from mixins into a loader-local `NeoForgeMixinBridge`.
- Have the bridge check `VonixGuardianNeoForge.guardian()` / initialized state before submitting actions.
- Add the dev-run runtime classpath entries needed for smoke (`additionalRuntimeClasspath project(':core')` plus shaded runtime libs) so `runServer` exercises the same bridge path.
- Always run a live NeoForge `1.21.1` smoke after re-enabling mixin config. Compile is not enough. PASS signal is server log reaching `Done (...)!` and `VonixGuardian bootstrap complete` without `MixinInitialisationError`, `InvalidMixinException`, or `NoClassDefFoundError`.

### Large rollback: bounded planner, not post-query filtering

Large rollbacks must not call DAO once and materialize all matches in memory. The durable shape:

- Add `RollbackOptions` with `pageSize`, `maxScannedRows`, `maxMutations`, `BooleanSupplier cancel`, and `Consumer<RollbackProgress>`.
- Page the DAO with a normalized `rolledBack` filter.
- Accumulate into a `RollbackPlan.Builder` that dedupes/filters incrementally.
- Throw a typed cap exception before dispatch if mutation/scan limits are exceeded.
- Publish progress after each page and before mutation dispatch.
- Wire command UX to show cap/cancel/progress, not just fail silently.
- Pin with tests for page planning, cap overflow, cancellation before DAO fetch, and progress callback order.

### Attribution policy: player credit does not bypass entity-source allowlist

For modded entity block changes, the safe policy is fail-closed and loader-neutral:

- Resolver may credit a player UUID/name when a modded entity was caused by a player/projectile/rider chain.
- The persisted action source/sentinel must still describe the entity source (`#mob:<registry-id>`), not just the credited player.
- Core `Guardian.submitEntityChangeBlock` should apply `VanillaGrieferSet.shouldRecord(...)` to the source sentinel even when actor UUID is a real player.
- Remove coarse `#modded:<namespace>` sentinels; preserve full registry ids as `#mob:<namespace:path>` so allowlists can be specific.
- Add tests that a player-attributed modded entity change is dropped by default and recorded only when the modded entity is explicitly configured or log-all is enabled.

### Explosion fidelity: store rollback-restorable entries

Audit-only coordinate strings are insufficient for rollback. Explosion producers should store target ids as entries shaped:

```text
x:y:z=old_block_id[,x:y:z=old_block_id|optional_meta]
```

The rollback parser restores each old block on rollback and clears each block on restore. Avoid `x:y:z`-only formats; a quick static check can search for old producers that append only coordinates.

### Container snapshot fidelity: bound memory in every loader cell

Container diff snapshots can retain full `ItemStack` copies for large modded inventories. Every loader cell should bound this state:

- Per-player/container snapshots have a TTL.
- There is a global snapshot cap.
- There is a per-container slot cap for mega containers.
- Cleanup runs on open/close, and over-cap entries are dropped/evicted fail-closed.

Do this in Fabric and Forge/NeoForge cells; do not leave Fabric bounded and Forge unbounded.

### Hanging and entity interaction fidelity

- Entity right-click interactions are audit-only `ENTITY_INTERACT` rows. Wire Fabric `UseEntityCallback` and Forge/NeoForge `EntityInteract` consistently behind `actions.logInteractions`.
- Hanging place/break is rollback-relevant. Add `WorldMutator.removeEntity(...)` and loader overrides to remove one matching entity near the recorded block position. Rollback of `HANGING_PLACE` removes; rollback of `HANGING_BREAK` respawns; restore inverses those.
- Keep generic `ENTITY_INTERACT` non-rollbackable because most interactions have no reversible world state.

## Verification matrix used

Run after this class of change:

```bash
./gradlew -PbuildProfile=coreonly :core:test \
  --tests 'network.vonix.guardian.core.rollback.RollbackEngineTest' \
  --tests 'network.vonix.guardian.core.rollback.RollbackPlanTest' \
  --tests 'network.vonix.guardian.core.rollback.RollbackExpansionParityTest'

./gradlew -PbuildProfile=coreonly :core:build

./gradlew -PbuildProfile=mc1182 :mc-1.18.2:fabric:compileJava :mc-1.18.2:forge:compileJava -x test
./gradlew -PbuildProfile=mc1192 :mc-1.19.2:fabric:compileJava :mc-1.19.2:forge:compileJava -x test
./gradlew -PbuildProfile=mc1201 :mc-1.20.1:fabric:compileJava :mc-1.20.1:forge:compileJava -x test
./gradlew -PbuildProfile=mc1211 :mc-1.21.1:fabric:compileJava :mc-1.21.1:neoforge:compileJava -x test
```

For NeoForge mixin changes, additionally run:

```bash
./gradlew -PbuildProfile=mc1211 :mc-1.21.1:neoforge:runServer --console=plain
```

Stop once the log reaches `Done (...)!` and `VonixGuardian bootstrap complete`, then terminate the dev server. Treat mixin/bootstrap exceptions as release blockers.

## Pitfalls

- A green compile is not proof that NeoForge mixins boot.
- A mixin JSON entry without a real bridge path is not parity.
- Player-attributed modded entity changes are still modded entity actions; do not let player UUID credit bypass source gating.
- Entity interaction logging is audit-only; don't make generic interaction rollbackable.
- Hanging entity place/break is not generic interaction; it needs rollback/restore support.
- Do not leave behavior implemented in only one MC cell. Cross-check all 8 cells and every new loader-local helper.
