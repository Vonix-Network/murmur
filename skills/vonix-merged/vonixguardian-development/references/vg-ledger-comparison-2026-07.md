# VonixGuardian vs Ledger comparison notes — 2026-07

Use when WeedMeister asks whether VonixGuardian is “Ledger-complete”, “CoreProtect-class for modded”, or whether Ledger handles modded behavior VG skipped.

## Source verified in session

- Ledger canonical repo: `https://github.com/QuiltServerTools/Ledger.git`
- Checked commit: `d5e76b6 Update modVersion from 1.3.22 to 1.3.23`
- Compared against local VonixGuardian main at `9b7da5a release(1.2.5): harden parity and rollback safety`
- Ledger 1.3.23 source snapshot had ~102 mixins in `src/main/resources/ledger.mixins.json`.
- VG 1.21.1 snapshot had 16 Fabric mixins and 7 NeoForge mixins, plus NeoForge event-bus handlers.

## High-signal conclusion

VonixGuardian is strong as a CoreProtect-style, production-hardened audit/rollback mod, but the Ledger comparison exposed real gaps in **exact world-state fidelity** and **broad behavior hook coverage**. Do not claim “Ledger-complete” until the gaps below are closed and empirically tested.

VG is stronger than Ledger in some safety/ops areas:

- CoreProtect-style action taxonomy and command surface.
- Explicit rollback time filter requirement.
- Bounded rollback planning / scan and mutation caps.
- Rollback batch audit rows and incomplete-batch recovery warnings.
- Modded entity grief flood controls: allowlist, coalescing, fail-closed defaults.
- Attribution resolver that walks rider/owner/tamer/projectile/recent damage/NBT ownership chains.

Ledger is stronger in these concrete implementation areas:

## Priority gaps to patch

### 1. Block state + block entity fidelity — highest priority

Ledger stores old object id, new object id, old/new block-state properties, and block-entity/component NBT. Rollback/restore reconstructs full block state and loads block entity data with `loadWithComponents(...)` / `TagValueInput`.

VG stores `target` + `meta`, but 1.21.1 `WorldMutator#setBlock` still places `block.defaultBlockState()` and has a TODO to parse `targetMeta`. This means rollback may lose exact state for:

- stairs / slabs / facing blocks
- waterlogged blocks
- signs and other block entities
- shulkers/barrels/chests with stateful data
- modded machines or blocks with non-default properties

Patch direction: add a versioned block-state/meta serialization contract and implement parsing in Fabric/Forge/NeoForge mutators; store/load block entity data where rollback requires it.

### 2. Item and entity NBT fidelity — high priority

Ledger stores ItemStack components/NBT and entity NBT. Examples observed:

- `item-drop` rollback removes exact dropped item entity by UUID.
- `item-pick-up` rollback respawns exact item entity from saved NBT.
- `entity-kill` rollback respawns entity from saved NBT and resets volatile state.

VG currently mostly tracks item id/amount and entity type; rollback is often best-effort. Named/enchanted/custom-component items, tamed/named mobs, and modded entities need exact NBT/component capture to match Ledger.

Patch direction: extend `Action.meta`/schema contract or add dedicated columns for item/entity extra data, then update mutators to recreate exact items/entities instead of defaults.

### 3. Hopper and automated inventory movement — high priority for modded servers

VG has `HOPPER_PUSH` and `HOPPER_PULL` action types, but 1.21.1 search found lookup formatting/tests and facade submitters without clear live producers. Fabric comments also state container coverage is chest-only and TODO for barrels/shulkers/hoppers.

Ledger has transport/container mixins for hopper-like movement and broader inventory paths.

Patch direction: wire real hopper/transport producers, add tests for hopper push/pull rollback/restore, and verify on a local server with a simple chest-hopper-chest fixture.

### 4. Container coverage beyond chests — high priority

VG Fabric `ContainerMixin` explicitly says it covers `ChestBlockEntity` and not barrels/shulkers/randomizable containers. NeoForge snapshots via container menus cover more user close events but still need explicit verification for barrel/shulker/modded containers.

Ledger tracks inventories using `AbstractContainerMenu`, `Slot`, locational inventory helpers, compound container handling, and block-entity inventory lookup.

Patch direction: move toward Ledger’s slot/menu/location model or add targeted mixins for barrel, shulker, lectern/bookshelf, and common `WorldlyContainerHolder` paths.

### 5. Behavior hook breadth — medium/high priority

Ledger explicitly hooks many vanilla base behaviors that modded content often subclasses. Check/copy these classes of coverage as needed:

- Frost Walker ice
- falling blocks
- farmland trampling
- cactus/cake/cauldron/candle/campfire
- sponge/wet sponge
- portals
- fill/setblock command effects
- lightning fire
- item frames/armor stands
- ravager/dragon/creeper attribution
- snow golem snow
- silverfish
- jukebox/lectern/chiseled bookshelf/decorated pots
- coral/bamboo/chorus/sugar cane/scaffolding
- doors/trapdoors/buttons/levers/comparators/repeaters/note blocks

Do not blindly add all hooks if they create flood risk; prefer fail-closed defaults + targeted config toggles where the event can be noisy.

### 6. Visual preview UX — lower priority, good polish

Ledger has `/ledger preview rollback|restore`, `/ledger preview apply`, `/ledger preview cancel`, using fake block/entity updates (`ClientboundBlockUpdatePacket`, tracker pairing) before applying.

VG preview is mostly text/count/plan safety. Visual preview is useful but should come after state-fidelity fixes.

## Future Ledger comparison workflow

1. Clone/update Ledger under `/tmp/ledger-review` from `QuiltServerTools/Ledger` and record commit hash.
2. Read these first:
   - `src/main/resources/ledger.mixins.json`
   - `src/main/kotlin/.../registry/ActionRegistry.kt`
   - `src/main/kotlin/.../actionutils/ActionFactory.kt`
   - `src/main/kotlin/.../actions/*ActionType.kt`
   - `src/main/kotlin/.../database/Tables.kt`
   - `docs/parameters.md`, `docs/config.md`, `docs/commands/preview.md`
3. Compare against VG:
   - `core/.../action/ActionType.java`
   - `core/.../storage/Schema.java`
   - `core/.../rollback/RollbackEngine.java`
   - `core/.../query/QueryParser.java`
   - `mc-1.21.1/*/src/main/resources/*mixins.json`
   - `mc-1.21.1/*/.../*WorldMutator.java`
   - `mc-1.21.1/*/.../*Events.java`
4. Report as: `matches`, `VG safer/better`, `Ledger better`, `needs patch`, `needs in-game test`.

## Response discipline

When asked if VG is “100%” or “perfect” after a Ledger/CoreProtect comparison, answer with confidence level and evidence, not absolutes. Use wording like: “CoreProtect-class/release-ready for tested flows, but not Ledger-complete until state/NBT/container/hopper gaps are patched and tested.”
