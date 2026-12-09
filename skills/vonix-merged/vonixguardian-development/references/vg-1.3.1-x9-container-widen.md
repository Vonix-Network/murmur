# v1.3.1 X9 — Container coverage widening (Ledger parity)

Reusable notes from the X9 wave that widened fabric container coverage
beyond `ChestBlockEntity`. Load this whenever a wave targets a
`BaseContainerBlockEntity` subtype (barrel, shulker, hopper, furnace,
brewing stand, dispenser, dropper) or any other mixin scope-widening task.

## The 8-cell aspirational spec vs 4-cell reality

Every VG mixin-scope wave will list "8 cells" in the spec. For any mixin
that duplicates coverage the forge event bus already provides, the real
scope is **4 fabric cells only**:

- Forge 1.18.2/1.19.2/1.20.1 uses `PlayerContainerEvent.Open/Close` in
  `ForgeEvents.java`. The handler gates on `be instanceof Container` —
  meaning EVERY `BaseContainerBlockEntity` subtype (barrels, shulkers,
  hoppers via RC, furnaces, brewing stands, chests, ender chests, modded
  BEs implementing `Container`) is already covered at the player-event
  layer. Adding a forge mixin would double-log.
- NeoForge 1.21.1 uses `PlayerContainerEvent.Open/Close` (neoforge
  package) in `NeoForgeEvents.java`. Same shape.
- Fabric 1.18.2/1.19.2/1.20.1/1.21.1 has no equivalent player-container
  event — Fabric mixins ARE the coverage. This is where widening matters.

**Rule of thumb:** grep `mc-*/forge/src/main/java/**/ForgeEvents.java`
for the event name your wave targets before assuming forge/neoforge
cells need parallel mixin work. Container events, block-place, block-
break, entity-interact, item-toss/pickup, craft events all already
exist on the forge event bus.

Waves that DO need all 8 cells: block-behavior interception that can't
be observed from an event (natural block ticks — Fire, Ice, Leaves,
SpreadingSnowyDirt, ConcretePowder), player-block interactions that
forge events don't cover with sufficient fidelity (piston chains,
explosion inner mechanics), or item-usage that must run inside the item
class itself (BucketItem on NeoForge where FillBucketEvent was removed).

## Spongepowered pitfall: silent no-op on abstract-superclass mixin

Task spec said "widen `@Mixin(ChestBlockEntity.class)` to
`@Mixin(BaseContainerBlockEntity.class)`". Compiled fine. Would have
silently failed at runtime.

Reason: `startOpen(Player)` and `stopOpen(Player)` are declared on the
`net.minecraft.world.Container` interface as `default` no-ops.
`BaseContainerBlockEntity` does NOT override them — only concrete
subclasses `ChestBlockEntity`, `BarrelBlockEntity`,
`ShulkerBoxBlockEntity` override them. `@Inject(method="startOpen(...)")`
against `BaseContainerBlockEntity.class` finds no method with that
descriptor on the target class and, with `require = 0`, silently binds
zero handlers. Tests pass, `:core:build` passes, but no logging fires at
runtime.

**Verification recipe before widening any mixin scope:**

```bash
# Extract MC classes from any built neoforge merged jar
cd /tmp && mkdir -p vgcheck && cd vgcheck
python3 -c "
import zipfile
jar='/tmp/vg-*-wt/mc-1.21.1/neoforge/build/moddev/artifacts/neoforge-*-merged.jar'
import glob; jar = glob.glob(jar)[0]
targets = ['BaseContainerBlockEntity', 'ChestBlockEntity',
           'BarrelBlockEntity', 'ShulkerBoxBlockEntity']
with zipfile.ZipFile(jar) as z:
    for t in targets:
        with open(t+'.class','wb') as f:
            f.write(z.read('net/minecraft/world/level/block/entity/'+t+'.class'))
"
# Check whether the method you want to inject on is declared on the
# abstract superclass or only on the concrete subclasses:
for f in *.class; do
  echo "=== $f ==="
  javap -p $f | grep -E "startOpen|stopOpen|extends"
done
```

If `javap` shows the method only on subclasses, `@Mixin({SubA.class,
SubB.class, ...})` is the correct target list, NOT `@Mixin(Abstract.class)`.

The 1.18.2 MC jar is available at
`/tmp/vg-*-wt/.gradle/loom-cache/minecraftMaven/net/minecraft/minecraft-merged-*/1.18.2-loom.mappings.*.jar`
via a similar dance — use it to sanity-check that a method exists on
older MC versions before writing an 8-cell mixin.

## Ledger's `BaseContainerBlockEntityMixin` is a marker, not an open/close hook

Easy to misread. Ledger's file at
`src/main/java/com/github/quiltservertools/ledger/mixin/BaseContainerBlockEntityMixin.java`
is 23 lines: `@Mixin(BaseContainerBlockEntity.class)` +
`implements LocationalInventory` + `public BlockPos getLocation() { return
this.worldPosition; }`. That's the entire class.

Ledger's per-slot logging happens elsewhere:

- `AbstractContainerMenuMixin` — hooks `clicked`, `doClick`, `removed`,
  captures per-slot deltas across the whole menu lifecycle.
- `SlotMixin` — casts each slot's inventory to `LocationalInventory` to
  recover the on-world position for the insert/remove callback.
- `CompoundContainerMixin` — teaches `CompoundContainer` (double
  chests) how to route a slot back to the correct half-chest
  `BaseContainerBlockEntity`.

**When a VG task says "mirror Ledger's `BaseContainerBlockEntityMixin`":**
that means the marker interface, not an open/close hook. Open/close is
VG's own `FabricMixinBridge.containerOpen/Close` snapshot-diff pattern
(inherited from CoreProtect). Both can coexist — the marker enables
future slot-level parity work without conflicting with the snapshot-
diff path.

## VG marker method naming convention

Method names on VG's mixin-added interfaces MUST use the `vg$` prefix,
even though Ledger uses no prefix. Rationale: modded BEs may declare
their own `getLocation()` and inserting an unprefixed `getLocation()`
via mixin can clash. Every other VG mixin uses `vg$` (see
`FireBlockMixin.vg$submitBurn`, `ContainerMixin.vg$onStartOpen`, etc.);
this preserves consistency and grep-ability.

```java
public interface LocationalInventory {
    @NotNull
    BlockPos vg$getLocation();  // NOT getLocation() — clash risk with modded BEs
}
```

## Fabric mixin JSON registration

New mixin classes MUST be added to each fabric cell's
`src/main/resources/vg.mixins.json` under `mixins[]`. Class name only,
no package (the JSON's `package` field prefixes it). Idempotent Python
recipe:

```python
import json
p = 'mc-1.20.1/fabric/src/main/resources/vg.mixins.json'
d = json.load(open(p))
if 'BaseContainerBlockEntityMixin' not in d['mixins']:
    idx = d['mixins'].index('ContainerMixin')  # insert near sibling
    d['mixins'].insert(idx+1, 'BaseContainerBlockEntityMixin')
with open(p, 'w') as f:
    json.dump(d, f, indent=2); f.write('\n')
```

NeoForge's mixin config is registered in
`mc-1.21.1/neoforge/src/main/resources/META-INF/neoforge.mods.toml`
under `[[mixins]] config = "vg-neoforge.mixins.json"` and the list
lives in `vg-neoforge.mixins.json` (same shape as fabric's json).

Forge cells 1.18.2/1.19.2/1.20.1 currently have NO mixin JSON on
disk — their mixin classes (Fire/Ice/Leaves/SpreadingSnowyDirt/
Dispenser) exist as source but the loader integration path isn't
wired in this repo. Do not add fabric-style mixin JSONs to forge
cells without also verifying the loader picks them up; the safer
path is always the forge event bus.

## Regression test pattern for mixin-scope widens

Pure-Java tests in `core/` can't exercise mixins (needs MC classloader
+ mixin runtime). Two-track regression pattern:

1. **Pure-Java model of the diff pipeline** —
   `ContainerOpenCloseDiffTest` models `FabricMixinBridge.containerOpen`
   / `containerClose` with a `Bridge` class + a minimal `Container`
   interface, exercises the widened subtypes (chest/barrel/shulker
   each as a `BaseContainer` subclass), asserts per-slot delta shape.
   Doesn't prove the mixin fires, but proves the downstream diff
   pipeline handles the widened inputs correctly.

2. **Structural assertion on mixin JSON + source** —
   `FabricContainerMixinRegistrationTest` walks all 4 fabric cells,
   asserts `vg.mixins.json` registers both `ContainerMixin` and
   `BaseContainerBlockEntityMixin`, and asserts the widened
   `@Mixin({Chest, Barrel, Shulker})` target list is present in
   `ContainerMixin.java`. This guards against a silent revert to
   pre-widening scope.

The structural test uses `assumeTrue(repoRoot != null)` so it degrades
gracefully when run against packaged core sources without the parent
repo (e.g. IDE-only test runs, published-artifact test runs).

## Cross-reference

- Ledger BaseContainerBlockEntityMixin: `/root/staging/ledger-ref/Ledger/src/main/java/com/github/quiltservertools/ledger/mixin/BaseContainerBlockEntityMixin.java` (lines 12–22)
- Ledger AbstractContainerMenuMixin: same tree, `AbstractContainerMenuMixin.java` (full lifecycle)
- Ledger LocationalInventory kt: `src/main/kotlin/com/github/quiltservertools/ledger/actionutils/LocationalInventory.kt`
- VG forge event-bus container coverage: `mc-1.20.1/forge/src/main/java/network/vonix/guardian/mc/v1_20_1/forge/ForgeEvents.java` around line 717 (`onContainerOpen`)
- VG neoforge equivalent: `mc-1.21.1/neoforge/src/main/java/network/vonix/guardian/mc/v1_21_1/neoforge/NeoForgeEvents.java` line 693
