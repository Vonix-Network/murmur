# Registering a modded entity so a client can render it

A server-side entity proof costs nothing and proves nothing about rendering. Two failures only appear
once a real client has the entity in view, and both are silent on the server side.

## 1. No renderer = client crash, not an invisible entity

```
java.lang.NullPointerException: Cannot invoke
  "net.minecraft.client.renderer.entity.EntityRenderer.shouldRender(...)"
  because "entityrenderer" is null
    at EntityRenderDispatcher.shouldRender(EntityRenderDispatcher.java:136)
    at LevelRenderer.renderLevel(LevelRenderer.java:1003)
    at GameRenderer.renderLevel(...)
```

`EntityRenderDispatcher` resolves the renderer for the entity type and dereferences it directly. A type
with no registration therefore has no graceful degradation path — the renderer thread throws and the
client is gone.

Register it on the mod bus, client dist:

```java
@EventBusSubscriber(modid = MyMod.MODID, bus = EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
public final class MyRenderer {
    @SubscribeEvent
    public static void register(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(MyMod.ENTITY.get(), PlaceholderRenderer::new);
    }
}
```

### Placeholder renderer ≠ final model

These are separate deliverables and conflating them is what lets a registered entity ship unrenderable:

| Deliverable | Blocks what | Can be deferred? |
|---|---|---|
| Renderer registration | any client-side proof — engagement, phases, interaction, everything needing eyes on it | **no** |
| Renderer that emits geometry | *seeing* the entity at all — a placeholder that draws nothing is invisible, not partial | **no** |
| Real model + texture | publication / visual acceptance | yes, as a named pre-publish gate |

A minimal placeholder — `EntityRenderer<MyEntity>` subclass, `getTextureLocation` returning any existing
texture, a large `shadowRadius` so the subject is findable in world — is enough to run proofs. Say in the
record that it is a placeholder, and name the model gate separately, or the placeholder quietly becomes
the shipped visual.

### The silent twin: a registered renderer that draws nothing

Registration fixes the crash and can still leave the entity **invisible with no error at all**.
`EntityRenderer.render()` draws the name tag and nothing else — the shadow comes from
`EntityRenderDispatcher`. An override whose body is only `super.render(...)` therefore compiles,
registers, boots, logs cleanly, and renders nothing:

```java
@Override
public void render(T e, float yaw, float pt, PoseStack pose, MultiBufferSource buf, int light) {
    super.render(e, yaw, pt, pose, buf, light);   // <-- invisible entity
}
```

This is the same failure class as the crash and needs its own gate: **the renderer is accepted on a
visual proof, never on "class present + client didn't crash".** Emit real geometry, then verify a
frame with the entity confirmed in view (`scripts/guard-capture.py`).

For 1.21.1 emit line vertices by hand — `ShapeRenderer` and `LevelRenderer.renderLineBox` do not
exist until 1.21.2:

```java
VertexConsumer vc = buffers.getBuffer(RenderType.lines());
Matrix4f m = pose.last().pose();
// per edge: two vertices, colour, and a NORMALISED direction as the normal
vc.addVertex(m, x0, y0, z0).setColor(r, g, b, a).setNormal(nx, ny, nz);
vc.addVertex(m, x1, y1, z1).setColor(r, g, b, a).setNormal(nx, ny, nz);
```

**`RenderType.lines()` requires a normal on every vertex** or the line shader shades it black —
invisible again, and it looks identical to the original bug. Size the box from
`getBbWidth()`/`getBbHeight()` so it tracks the entity's own data rather than a hard-coded scale.

Bytecode check before involving a client — geometry emission is visible as the presence of these calls:

```sh
javap -p -c '<pkg>/<Renderer>$Inner.class' | grep -E 'getBuffer|addVertex|\.render:'
```

A `super.render` invocation and no `addVertex` is the invisible-entity signature.

**Match the model's type bound.** `MobRenderer<T, M>` constrains `M` to the model's own parameter
(`AxolotlModel<T extends Axolotl>`, `CowModel`, ...). Borrowing a vanilla model for an unrelated entity
fails at compile time with `type argument X is not within bounds of type-variable T`. If you need a
stand-in with no model, extend `EntityRenderer` directly and override only `getTextureLocation`.

## 2. Inherit the base class's attribute supplier; override values only

Hand-assembling `AttributeSupplier.builder().add(...)` for a subclass of a mod's entity base produces a
string of failures that each look unrelated:

| Symptom | Cause |
|---|---|
| NPE at `FaunaBase.<init>` → `getAttribute(...).setBaseValue` | base constructor sets an attribute you omitted (`STEP_HEIGHT`) |
| `IllegalArgumentException: Can't find attribute minecraft:generic.scale` on summon | vanilla `Entity.load` → `getViewScale()` reads `SCALE` |
| `Can't find attribute minecraft:generic.gravity` | **another mod's mixin** read it during fall damage |

The third row is the lesson: the attribute set is not knowable from the class you are extending. Other
installed mods read attributes through their own mixins, on paths your test may not have exercised yet
(flight phases, boss-bar engagement). Errors surface one at a time, only for paths already run.

**Find the public baseline factory and chain overrides.** The parent usually publishes one, and it is
almost always the factory that delegates up to `TamableAnimal.createMobAttributes()` /
`Mob.createMobAttributes()`, which carries the complete vanilla set:

```sh
javap -p <Base> | grep -iE 'create\w*Attributes'
# e.g. FaunaBase.createFaunaAttributes() -> TamableAnimal.createMobAttributes() + its own defaults
```

```java
public static AttributeSupplier.Builder createAttributes() {
    return Base.createFaunaAttributes()                  // full vanilla + base set
            .add(Attributes.MAX_HEALTH, 500.0D)          // override only what should differ
            .add(Attributes.ARMOR, 20.0D)
            .add(Attributes.SCALE, 4.0D);
}
```

Confirm the shipped mod's own subclasses take the same route — a concrete species class whose
`setAttributes()` simply returns `<Base>.createFaunaAttributes()` is direct evidence you are on the
baseline the mod itself uses.

## 3. Sizing a base class's abstract surface — enumerate, do not grep

`javap -p <Base> | grep abstract` lists only what that class declares abstract. Everything inherited
from `Animal` / `AgeableMob` / `TamableAnimal` and every unsatisfied interface contract is invisible, so
the real required surface is under-counted — and the compiler then reveals it one error per build.

Use `scripts/enumerate-surface.py <class-internal-name> <jar>...`. It parses class files directly (no
class loading, so no Minecraft/NeoForge runtime required), walks the superclass chain and all
interfaces, and subtracts anything a concrete implementation or interface default already satisfies.

Typical shape of the answer for an entity base: a handful of genuinely required methods, with the
large interface (`AnimalHandle`-style, dozens of abstracts) already ~95% satisfied by the base itself —
which is the opposite of what the grep implies, and changes the estimate for the whole task.

When reporting the surface, split the required methods into **boilerplate** (`return null`, `return false`)
and **behaviour decisions**. A method like a behaviour-model factory or a diet predicate is a design
choice, not filler, and the record should name the chosen value and why.
