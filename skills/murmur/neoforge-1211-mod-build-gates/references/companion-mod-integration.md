# Building companion mods against an All-Rights-Reserved target

Proving the gap exists, proving the access exists, and not re-teaching a mod's own systems.
Applies when writing an add-on for a mod you do not own (a dragon mod, a worldgen mod, any ARR
project you must depend on at runtime and never bundle).

---

## 1. Prove the gap exists before writing code

Read the jar you are extending. Three cheap probes decide whether the feature is worth building:

```sh
unzip -p mods/<target>.jar META-INF/neoforge.mods.toml | grep -E 'modId|versionRange'   # deps + ranges
unzip -l mods/<target>.jar | grep -E 'recipe/|worldgen/|blockstates/'                    # what it ships
python3 -c "import zipfile,json;z=zipfile.ZipFile('mods/<target>.jar');d=json.loads(z.read('assets/<ns>/lang/en_us.json'));print([k for k in d if 'armor' in k.lower()])"
```

- **Gap real → build it, and only the missing half.** A target mod shipping a material item with
  **zero recipes and zero ore generation** is a genuine gap: the add-on supplies the world source
  and the processing recipe, referencing the target's existing item.
- **Already shipped → do not build it, even when the name sounds absent.** A "care/feeding"
  companion dies when the target already has a food taxonomy (`isFavoriteFood` / `isSpecialFood` /
  `isGeneralFood` / `isDislikedFood`), grooming as a taming act, and hunger states. A "spawn
  arbitration" companion dies when the second mod it arbitrated between is no longer in the pack.
  Check the *capability*, not the absence of a keyword in the name.
- **Dragon survivability is usually already complete.** Collapse-instead-of-death (an
  `incapacitation` config, default on), a part-wound system, and `collapsed`/`wounded` states are
  common; armour is often modelled as a *stat* (`stat.con.tip` → "Health, armor and healing")
  rather than an item. A "heal/protect the creature" item on top of that re-teaches the mod. If
  survivability feels weak, that is a playtest finding, not a licence to invent a buff item.

**Never re-register an item the target mod already defines.** Reference it instead
(`"item": "<target_mod>:<item>"` in recipe JSON) so the target stays sole owner — a duplicate id
splits every recipe and tag that names either.

## 2. An inventory with no equipment slot means the item is not buildable

Check the target's equipment architecture before designing an equipment mod. A dragon mod's
inventory can be a fixed `SimpleContainer` with a hardcoded slot count (17 is real: slot 0
saddle-only via a `mayPlace` override, slots 1–16 storage) and **no armour slot at all**, under a
licence that forbids extension.

When that is the case, equippable gear for that creature is not buildable. Reframe to an item the
*player* wears — a Curios slot, for instance. **Curios attaches slots to players only**; it cannot
add equipment slots to an arbitrary entity. Do not reach for a mixin into the target's menu class
to force a slot: that is an ARR-GUI liability on every upstream update and usually collapses two
distinct slots into one.

The rider-gear reframe is usually the better design anyway — check the source material before
assuming the creature wears plate at all.

## 3. A published interface is not a usable extension point

A mod can ship a well-designed extension interface while the only way to attach one is
unreachable:

```java
public interface RoostModule { String id(); default void onHeartbeat(...) {...} ... }
protected final void addModule(RoostModule m);   // protected final, called only from the owner's own ctor
```

Implementing that interface compiles cleanly and yields a class **nothing ever instantiates**.

**Before designing around any extension seam, `javap` the container and confirm the attach call is
reachable** — public, or wired through a registry / service loader / factory you can register
into. `protected final` plus construction only inside the owner's own subclass constructor means
the seam is decorative. The feature then needs a mixin (the thing you were avoiding) or a
different design.

## 4. Count the write API, not the read API

A subsystem can expose a rich read surface (`occupants()`, `holds()`, `slots()`, `freeSlots()`,
`blocks()`, `placedBy()`) and almost no writes — perhaps `setPlacedBy`/`setFootprint` and nothing
that can suspend, invalidate or gate state. Reads make integration look easy while every behaviour
change the feature actually needs is out of reach.

First prove the job is real — grep the entire subsystem package for the verbs the feature needs:

```sh
for c in <pkg>/*.class; do javap -p "$c" | grep -icE 'upkeep|feed|maintain|cost|decay|hunger'; done
```

Zero hits proves the *job* exists (no upkeep system, for instance). Then prove you can act on it:
is there a public setter for the state you must change? An unfindable setter means you cannot do it
without intercepting that mod's tick path.

**Report both findings together.** "The gap exists but the access does not" is a
retire-or-accept-a-mixin decision for the owner, stated with the cost — not a licence to build a
weaker version that does not do what the scope says. A lesser variant (a player-side chore next to
the system, rather than a change *to* the system) is the re-teach mistake in a new costume.

## 5. An abstract override can demand a value from a closed enum

Extending a target's entity base class can be blocked by an abstract method whose return type is a
`final enum` the target owns — a species registry is the common shape:

```java
// target
public abstract class DragonBase extends FaunaBase {
    public abstract DragonType getDragonType();      // must be implemented
}
public final class DragonType extends Enum<DragonType> {  // exactly N values, no sentinel
    public static final DragonType NIGHTFURY; ...
}
```

A companion cannot add a constant to a `final enum` without editing the target, and returning an
existing constant to satisfy the compiler is **data corruption, not a workaround**: the new mob
would report as that species in every `getDragonType()` switch, in the target's field guide, and
in its advancement triggers. Returning `null` usually NPEs because the enum is dereferenced for
entity-type lookup.

**Check the abstract surface of the base class before planning a subclass.** If every viable
extension point routes through a closed enum, subclass the *grandparent* chassis instead
(`FaunaBase`) and implement only what it genuinely requires. That trades inherited convenience for
correctness — the creature deliberately does not participate in the species system (not tameable,
not in the collection arc), so it should not pretend to be a species.

Two costs to state before choosing that route, because both are larger than they look:

- **The grandparent's required surface is unknown until you `javap` it**, and it is usually more
  than the subclass you were copying (`buildProfile()`, `registerSpeciesComponents(...)` and
  friends). That is real code against an ARR API you can only read from the jar.
- **You lose the target's renderer and model path.** Its creature models are proprietary assets you
  may not ship, so a "reuse their model, different behaviour" plan collapses into authoring a new
  model — which is a separate art task, not a coding task. If the design's fidelity bar depends on
  that model, say so and route it, rather than shipping composition-of-vanilla-geometry against a
  "matches the source material" acceptance criterion.

## 6. One sink per mod keeps the portfolio legible

When several companions share a material, give each a distinct consumption: one supplies it, one
consumes it for gear, another consumes a different resource entirely. Two mods competing for the
same material as an upkeep cost makes the economy unreadable to a player and doubles the balance
surface. A second sink is a v2 question, never something to add because the material already
exists.

## 7. Licences and what "using the API" means

- **Implementing a published interface is normal usage**, equivalent to implementing a loader API.
  It is *not* the same as a mixin that mutates the target's classes. Say which one a design needs.
- **ARR restricts redistributing or modifying the target's code.** A companion depends on the
target at runtime and never bundles it. That posture is fine; shipping their textures or code is not.
- **Publishable-only art is a standing owner rule:** never ship palette-shifted or traced third-party
  textures.

## 8. Prefer no-mixin integration where the seam allows it

For an add-on to an ARR mod, prefer NeoForge events + attachments + vanilla attributes over mixins:
`FinalizeSpawnEvent` (variant assignment), `Attributes.SCALE`, child-spawn event (breeding
inheritance), biome modifiers (spawns), `TamableAnimal` interop. The jar then stays standalone,
publishable, and survives upstream updates. Take the mixin only when the seam genuinely does not
exist, and record the decision with its maintenance cost.
