# VG v1.2.5 loader/event/mixin parity review notes (2026-07)

Use this when asked to independently review or harden VonixGuardian loader parity across Fabric / Forge / NeoForge cells.

## Review pattern that worked

1. Establish repo state first:
   - `git rev-parse --short HEAD`
   - `git describe --tags --always --dirty`
   - `git status --short`
   - `git diff --name-status v1.2.4..HEAD -- mc-* core/src/main/java/network/vonix/guardian/core/Guardian.java core/src/main/java/network/vonix/guardian/core/queue/EntityBlockChangeCoalescer.java`
2. Inspect the active wiring surfaces, not just class presence:
   - Loader event classes: `*Events.java`
   - Loader mixin bridge classes: `*MixinBridge.java`
   - Mixin configs: `*.mixins.json`, `META-INF/*mods.toml`, `[[mixins]]` blocks
   - Per-cell `GuardianCommands.java`
   - `SourceTagger.java`, `EntitySentinel.java`, `VanillaGrieferSet`, and `Guardian.submitEntityChangeBlock`
3. For natural block events, compare **actual mutation capture** vs **tick-head observation**. Compile success is not enough; mixins can compile while logging false positives.
4. Run validation in scoped profiles, never aggregate `-PbuildProfile=all`:
   - `./gradlew -PbuildProfile=coreonly :core:test --rerun-tasks`
   - Fabric cells one profile at a time: `mc1182`, `mc1192`, `mc1201`, `mc1211`
   - Forge/NeoForge matrix with `-PbuildProfile=forgeonly ... -x test`

## Durable findings from the v1.2.5 review

### NeoForge 1.21.1 natural-block mixins: check for false-positive hot-path logging

NeoForge 1.21.1 now has active mixin registration:

- `mc-1.21.1/neoforge/src/main/resources/META-INF/neoforge.mods.toml` contains `[[mixins]] config = "vg-neoforge.mixins.json"`.
- `mc-1.21.1/neoforge/src/main/resources/vg-neoforge.mixins.json` enables Bucket, Dispenser, Fire, Ice, Leaves, MilkBucket, and SpreadingSnowyDirt mixins.

Pitfall: some NeoForge natural-block mixins log at method `HEAD` instead of wrapping/verifying an actual mutation. Examples seen in v1.2.5:

- `FireBlockMixin` logs `fireBurn` at `FireBlock#tick` `HEAD`, which records a burn on tick even if no block was removed. Fabric uses redirects around `removeBlock` / `setBlock` and only logs after success.
- `SpreadingSnowyDirtBlockMixin` logs `blockSpread` at `randomTick` `HEAD` for the source block. Fabric redirects `setBlockAndUpdate` and logs only when a target block actually changes.
- `LeavesBlockMixin` on NeoForge logs at tick head after checking persistent/distance, while Fabric redirects `removeBlock` and logs only when removal succeeds.

Review rule: for each natural block action (`BURN`, `IGNITE`, `FADE`, `FORM`, `SPREAD`, `DISPENSE`, `LEAVES_DECAY`), verify that the mixin observes the actual world mutation and records the affected block position/state. Head-of-tick logging is a hot-path flood and false-audit risk.

### Fabric entity-change flood: prefilter before expensive attribution

Forge/NeoForge `LivingDestroyBlockEvent` handlers prefilter the source entity through `VanillaGrieferSet.shouldRecord(...)` before resolving attribution. Fabric `FabricMixinBridge.livingDestroyBlock(...)` in v1.2.5 resolves attribution first and relies on `Guardian.submitEntityChangeBlock(...)` to gate/coalesce later.

Core submitter is correct as a safety backstop: it uses `sourceTag` / `actorName`, `VanillaGrieferSet`, and `EntityBlockChangeCoalescer`. But for Fabric high-volume entity-change floods, add a loader-side allowlist prefilter before `FabricBootstrap.resolver.resolve(...)` to avoid doing expensive owner/rider/NBT/damage-history attribution work for events that will be denied.

### Forge 1.18.2 / 1.19.2 / 1.20.1 mixin class presence is not registration

Forge cells had mixin classes such as `FireBlockMixin`, `SpreadingSnowyDirtBlockMixin`, `IceBlockMixin`, `LeavesBlockMixin`, and `DispenserBlockMixin`, but no Forge-side `*mixins.json` or `MixinConfigs` wiring was found in the reviewed v1.2.5 tree. Comments in `ForgeEvents.java` still said those handlers were intentionally unwired pending a mixin wave.

Review rule: do not count a mixin as live unless both are true:

1. The mixin class exists and targets the right mapped method signature for that MC cell.
2. The loader metadata actually registers the config (`*.mixins.json` and `mods.toml`/equivalent).

### Command wiring checklist

Per-cell `GuardianCommands.register(...)` is the canonical tree. Confirm:

- `/vg` root plus `/co` and `/guardian` redirects.
- rollback/restore/near/undo/status/reload/config/teleport/give/migrate-db subcommands are present as expected.
- Loader events handle cold-start registration ordering; Forge/NeoForge defer pending command dispatchers until Guardian boot when needed.

## Evidence from the session

Validation commands that passed during review:

```bash
./gradlew -PbuildProfile=coreonly :core:test --rerun-tasks

./gradlew -PbuildProfile=mc1182 :mc-1.18.2:fabric:build -x test
./gradlew -PbuildProfile=mc1192 :mc-1.19.2:fabric:build -x test
./gradlew -PbuildProfile=mc1201 :mc-1.20.1:fabric:build -x test
./gradlew -PbuildProfile=mc1211 :mc-1.21.1:fabric:build -x test

./gradlew -PbuildProfile=forgeonly \
  :mc-1.18.2:forge:build \
  :mc-1.19.2:forge:build \
  :mc-1.20.1:forge:build \
  :mc-1.21.1:neoforge:build \
  -x test
```

Core tests included explicit coverage for entity-change attribution policy, coalescer cap behavior, event gate source blacklist behavior, rollback expansion parity, and command specs. Compile/build passing did not eliminate the semantic mixin concerns above.
