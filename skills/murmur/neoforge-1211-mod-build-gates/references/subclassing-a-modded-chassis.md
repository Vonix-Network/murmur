# Subclassing a modded entity chassis (FaunaBase and friends)

Extending another mod's entity base class to add a creature — typically a boss that must not
participate in that mod's species system. Two procedures here, each learned the expensive way.

---

## 1. Enumerate the inherited abstract surface before scoping

**`javap <Base> | grep abstract` undercounts.** It lists only what `<Base>` itself declares
abstract. Everything inherited from superclasses and every unsatisfied interface contract is
invisible, so the compiler reveals the missing ones **one error at a time**:

```
error: RedDeathEntity is not abstract and does not override abstract method isFood(ItemStack) in Animal
error: ... does not override abstract method getBreedOffspring(ServerLevel,AgeableMob) in AgeableMob
error: ... does not override abstract method nature() in AnimalHandle
```

Three compile rounds to discover three methods — and no way to know if more remain. Plan for a
third of the work and discover double it.

**Use `scripts/enumerate-surface.py`** (in this skill) — it parses class files directly, walks the
superclass chain and all interfaces, and prints what a direct subclass must implement grouped by
declaring type:

```sh
python3 scripts/enumerate-surface.py net/magister/liberanimalium/chassis/FaunaBase \
    mods/faunaengine-<ver>.jar <mc-artifact>.jar
```

Real result for a modded creature chassis: **35 types walked, 129 abstract methods reachable,
123 already satisfied, 6 still required.** That "123 satisfied" is the part a grep hides — it is
why the surface is usually far smaller than the interface list suggests.

Do **not** try to enumerate via reflection. Loading the class drags in the whole mod + Minecraft
runtime and dies on transitive deps halfway through:

```
NoClassDefFoundError: com/mojang/brigadier/Message
NoClassDefFoundError: cpw/mods/modlauncher/api/IncompatibleEnvironmentException
NoClassDefFoundError: it/unimi/dsi/fastutil/objects/Object2DoubleMap
```

A classpath long enough to satisfy those exceeds the argv limit, and `-cp @argfile` needs the
gradle cache trimmed to the jars that actually matter. Bytecode parsing needs none of it.

## 2. Build the attribute supplier from the target's own baseline

Hand-assembling `AttributeSupplier` crashes at summon, one missing attribute at a time:

```
Exception loading entity: NullPointerException: Cannot invoke
  "AttributeInstance.setBaseValue(double)" because the return value of
  "FaunaBase.getAttribute(Holder)" is null
```

```
IllegalArgumentException: Can't find attribute minecraft:generic.scale
IllegalArgumentException: Can't find attribute minecraft:generic.gravity
```

Each of those was a separate failed summon.

**Errors only reveal attributes on paths already exercised.** The `SCALE` miss surfaced on load
(`Entity.load` → `getViewScale`); the `GRAVITY` miss surfaced from a **third-party Apotheosis
mixin** reading it during fall damage. An error-driven list can never anticipate a reader that
lives in someone else's mod and only runs under a condition you did not exercise.

**Find the target's public baseline and override from it.** A modded chassis usually exposes one,
and checking a concrete entity's `createAttributes()`/`setAttributes()` bytecode shows it does
nothing but delegate:

```java
typical concrete entity:  NightfuryEntity.setAttributes() -> DragonBase.createFaunaAttributes()
the baseline itself:      FaunaBase.createFaunaAttributes()
                            -> TamableAnimal.createMobAttributes()   // full vanilla set
                            -> + MAX_HEALTH, ATTACK_DAMAGE, ...      // the mod's own additions
```

```java
public static AttributeSupplier.Builder createAttributes() {
    return FaunaBase.createFaunaAttributes()      // complete vanilla set + mod additions
            .add(Attributes.ARMOR, 20.0D)         // override only what this creature changes
            .add(Attributes.SCALE, 4.0D);
}
```

**Do not put `MAX_HEALTH` in the supplier on a stat-sheet chassis.** A chassis that derives stats
from a species JSON applies them *after* the supplier: `FaunaStatSheet.applyToEntity()` overwrites
max health from `body.weight` + the weight-plan row, so a literal here is **dead code that reads as
a live tuning knob**. It survives review precisely because it looks authoritative — and a later
reader will "fix" the wrong thing when the observed HP differs from it. Set health in the species
JSON instead; it is a data value, so tuning costs a file edit rather than a rebuild.

Corollary for gate design: the derived value is **spawn-variant**, so assert a range, not a point.
A chassis deriving health from weight produced 132–168 across summons of one species — a gate
pinned to an exact number fails intermittently on correct code. Read the live max with
`attribute <target> minecraft:generic.max_health get` and assert it falls inside the observed band.

Two properties make this correct rather than merely convenient: it carries gravity/scale/
step-height *and* the mod's own additions, so no reader anywhere in the stack can miss one; and
it is byte-for-byte the shape the mod's own creatures use.

**Override only the differing values.** Re-picking attributes individually drifts back into a
hand-built list and re-opens the same hole. If the baseline turns out to lack something the mod's
*own* creatures also lack, that is a finding about the target, not something to paper over.

## 4. Register a renderer, or the client crashes on sight

Registering an `EntityType` without registering an `EntityRenderer` for it does not degrade —
it hard-crashes the client the first frame the entity is in view:

```
java.lang.NullPointerException: Cannot invoke
  "net.minecraft.client.renderer.entity.EntityRenderer.shouldRender(...)"
  because "entityrenderer" is null
    at EntityRenderDispatcher.shouldRender(EntityRenderDispatcher.java:136)
    at LevelRenderer.renderLevel(LevelRenderer.java:1003)
```

The type, attributes and AI can all be perfect and every server-side gate will pass; the crash
only appears once a player can see the entity. So a mod that adds an entity is not gate-complete
until a **client** has rendered it.

**Renderer registration is minimum-for-existence and is a different thing from the model.**
Conflating the two is what leaves a registered entity unrenderable: a plan that says "the real
model is a later art task" leaves nothing registered at all, because a model deliverable feels
like it covers the renderer. It does not — without a registration the entity cannot exist in a
client world, which means no client-side proof of any behaviour can run either.

Ship a deliberately minimal placeholder renderer so mechanics can be proven and gate the art
separately:

```java
@EventBusSubscriber(modid = MODID, bus = EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
public final class MyRenderer {
    @SubscribeEvent
    public static void register(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(MY_ENTITY.get(), PlaceholderRenderer::new);
    }

    // Bare EntityRenderer: no model, no animation, just a non-null renderer.
    static final class PlaceholderRenderer extends EntityRenderer<MyEntity> {
        PlaceholderRenderer(EntityRendererProvider.Context ctx) {
            super(ctx);
            this.shadowRadius = 4.0f;   // makes a TITANIC hitbox findable in-world
        }
        @Override public ResourceLocation getTextureLocation(MyEntity e) { return PLACEHOLDER; }
    }
}
```

A `MobRenderer` subclass needs a model whose type variable accepts your entity
(`AxolotlModel<RedDeathEntity>` does not compile — it is bound to `Axolotl`), so reach for a bare
`EntityRenderer` unless you actually own a model.

Two properties to keep: the registration lives under `Dist.CLIENT` so it is inert on a dedicated
server (deploying the same jar to both sides is then safe), and the art task stays a **named
pre-publish gate** rather than being silently absorbed.

## 5. Two flags that look contradictory and are not

`FaunaProfile.eats` and `Animal.isFood` gate different things; do not "fix" one to match the
other.

- `eats` is read **once**, in the chassis's component-lookup method: for the `Gullet` type it
  returns `Optional.empty()` when `eats` is false. It gates whether the hunger component resolves
  at all — i.e. whether the creature has feeding state.
- `isFood(ItemStack)` is vanilla `Animal`'s breeding/food-item contract, consulted by feeding and
  breeding interactions.

So a non-tameable boss legitimately has `eats(true)` **and** `isFood() -> false`: it has real
hunger state and forages via its own behaviour model, while nothing a player holds is food for it
(no hand-feeding, no tame route, no breed route). Trace which flag a behaviour actually reads
before declaring a contradiction.

Related settled cases worth copying:

- `getBreedOffspring` returning `null` is the parent mod's **own** contract — `javap` a BoD dragon
  and the body is literally `aconst_null; areturn` because that mod has no breeding path. Match
  the parent's precedent rather than inventing behaviour.
- A nature/behaviour model is a real design surface, not boilerplate. Build it from the target's
  named presets where they exist (`Natures.unrideable()`) and subtract what is wrong for the
  creature (`without("flee")` for an apex boss that must not be kited out of its arena).

## 6. `tick()` is not guaranteed to be your per-tick hook on a modded chassis

A per-tick side effect written in an `@Override public void tick()` (a boss bar, a heartbeat
log, a proximity scan) can compile, load, and pass every static check while never running —
proving nothing at all. Symptom shape: the same class produced markers earlier in the session
and later produced none for a freshly-summoned instance, with the entity demonstrably alive and
moving (it was teleported and summoned by command in the same window).

Before relying on `tick()`, check whether the chassis actually dispatches through it:

```sh
javap -p <chassis class> | grep -E '\btick\(|aiStep|baseTick|serverTick'
```

A chassis that drives its own component loop (`serverTick()` on registered components,
`aiStep`, or a dispatcher field) may never call a subclass `tick()`. The reliable hooks are the
ones the loader events give you, or a component the chassis *does* iterate.

**Consequence for gate design:** a marker-based proof that passes once has not proven the hook
is wired — it may have run on an instance created by a different path. Re-assert the marker on a
**freshly summoned** entity in the same run as the transition you are proving, and treat "no
marker, entity definitely alive" as an implementation defect to diagnose, never as harness noise.
