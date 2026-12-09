# Missing particle-definition crashes (Minecraft)

Use when a client crashes with `Exception while adding particle` and
`NullPointerException: Cannot invoke "java.util.List.size()" because "this.sprites" is null`
at `ParticleEngine$MutableSpriteSet.get` via `TextureSheetParticle.pickSprite`.

## The cause is almost never the factory

A handoff will usually blame the mod's `ParticleProvider` — "it builds the particle without a
populated sprite set". Verify before building anything, because the factory is usually correct
and the real defect is a **missing asset**.

Vanilla (`ParticleEngine`):

1. `registerSpriteSet(type, registration)` creates an **empty** `MutableSpriteSet` whose
   `sprites` field is `null`, keyed by the particle type's registry id.
2. On each resource reload, vanilla lists `assets/<ns>/particles/*.json` and calls
   `spriteSet.rebind(list)` **only for ids that have a file**.
3. A registered type with no file never gets `rebind` → `sprites` stays `null` forever.
4. `MutableSpriteSet.get(int,int)` reads `this.sprites.size()` → NPE. The provider is simply
   the first caller to ask.

Verify in one pass:

```bash
# registered but undescribed?
unzip -l mod.jar | grep -c 'assets/<ns>/particles/'      # definition files
unzip -l mod.jar | grep -c '<suspect_particle>.json'     # usually 0
# is the factory really the same as the working sibling?
unzip -p mod.jar 'path/To/Provider$Factory.class' | sha256sum   # compare across versions
```

`javap -p -c` the factory: if it stores the `SpriteSet` argument into a field and calls
`pickSprite(spriteSet)`, it is correct. Byte-identical class hashes across every affected
version also prove no release fixed it — a stronger statement than "the changelog is silent".

## The fix is an asset, not a mixin

Ship the missing definition in your own jar under the *target mod's* namespace:

`src/main/resources/assets/<ns>/particles/<particle>.json` → `{"textures":["<ns>:<texture>"]}`

Pick an existing texture the sibling particle already uses (check `unzip -l | grep
textures/particle/<name>.png`). It is one file, has no bytecode surface to break on a mod
update, cannot fail to apply, and fixes the NPE for **every** spawner rather than one call site.

Reject these:

- **A null-check on the sprite set.** `if (spriteSet == null) return null` never fires — the set
  is non-null, just empty. Test what the code does, not what the prose says: a guard that only
  checks for null is dead code here.
- **Populating sprites from the factory.** Impossible: `MutableSpriteSet` is package-private, its
  field is private, and `rebind` is the only writer.

A **boundness-probing guard is a legitimate second layer**, and worth adding once the asset fix
is in place — but only a probe that actually dereferences the list:

```java
static boolean isBound(SpriteSet set) {
    if (set == null) return false;
    try { return set.get(RandomSource.create()) != null; } catch (RuntimeException e) { return false; }
}
```

`return null` from a provider is tolerated by vanilla (`ParticleEngine.makeParticle` skips the
particle), so the guard degrades a crash to one missing particle. It covers what the asset cannot:
another resource pack overriding the definition, a later mod replacing it, or the asset stripped
from a repack. State plainly in the README that the mod does this — a guard that hides a particle
is a behaviour, not just an implementation detail, and owners accept it more readily than they
discover it.

## Why a whole server can appear unaffected while one player crash-loops

If nothing in the owning mod spawns the type (check its own addParticle call sites), the crash
needs a foreign spawner — commonly a randomly generated dimension whose ambient biome particle
was rolled from a weighted pool of all registered particles. That explains client-only,
dimension-specific, join crash-looping with no server crash report. It also means the bug is
rare and seed-specific, so "I couldn't reproduce it" is not evidence.

## Proving it without reproducing the dimension

Reflect straight at the object that throws. `ParticleEngine.spriteSets` is
`Map<ResourceLocation, MutableSpriteSet>`; find the field by checking
`f.getGenericType().getTypeName().contains("MutableSpriteSet")` (name lookup can pick the
sibling `providers` map and yield a confusing `ClassCastException` to a provider type).

Then probe with `spriteSet.get(RandomSource.create())`. Do **not** probe with `get(int,int)`:
its bytecode is `sprites.get(age * (sprites.size()-1) / lifetime)` — meaningless for a single
sprite and an `ArithmeticException` at `lifetime == 0`, which a naive `catch (Throwable)` will
report as "unbound" on a perfectly healthy set. `get(RandomSource)` only dereferences the list,
so an NPE from it genuinely means unbound.

Run a **paired gate**: build with the asset removed, expect the NPE; restore it, expect the
sprite. One variable changed is the proof — but only if the control really changed the variable;
see the harness traps below.

### Test-harness traps that waste a long time

- **`-D` on `gradlew` never reaches the forked game JVM.** Add
  `jvmArgument "-Dflag=${project.property('flag')}"` to the `runs.client` block and pass
  `-Pflag=true`. Likewise `--args` fights the run config's own program arguments; add them with
  `programArgument` instead.
- **Dev runs load `build/resources/main`, not `build/libs/*.jar`.** Overwriting the jar does not
  change what a dev run uses; `processResources` re-copies from `src` every run. To make a true
  control, move the file out of `src/main/resources` *and* `rm -rf build/resources`. Deleting only
  from `build/` produces a **false PASS** — the control run silently regenerates the asset and the
  bug looks absent. Confirm the control by `find src build -name '<asset>' | wc -l` returning 0
  immediately before the run, not by what you deleted.
- **A guard mixin may never apply because the target class never loads.** Mods register particle
  providers lazily, so the factory is not necessarily loaded at resource-reload time and absence
  of a `Mixing … into …` line proves nothing. `Class.forName` the target in an enabled probe,
  then scan `getDeclaredMethods()` for your injected handler name before claiming the guard is
  active. Report `GUARD=PASS` / `GUARD=ABSENT` explicitly rather than assuming.
- **NeoForge 1.21.x reads mixin configs from `neoforge.mods.toml`, not the jar manifest.** A
  `MixinConfigs` manifest attribute alone is silently ignored: the plugin never runs, the mixin
  never applies, and nothing errors. Declare `[[mixins]]` with `config = "<modid>.mixins.json"` in
  `META-INF/neoforge.mods.toml`, and keep the manifest entry too if you like — it costs nothing.
- Headless client works with `xvfb-run -a -s "-screen 0 1280x720x24"`; LWJGL runs on Mesa
  llvmpipe with no GPU.
- A Minecraft client needs a **JDK**, not a JRE. A JRE-only `java-21` fails NeoForm with
  `error: release version 21 not supported`; check `<jdk>/bin/javac` exists, and reuse a full JDK
  from `~/.gradle/jdks/` if present.
- Post-processing shader warnings from other mods (`Failed to load shader …: File not found`)
  can be non-fatal WARNs; check whether the log actually ends there before chasing them.
- ModDevGradle resolves NeoForge from `https://maven.neoforged.net/releases/` and needs it in
  `pluginManagement.repositories`; the ForgeGradle era also needed
  `repo.spongepowered.org/repository/maven-public/` for mixingradle.

## Client-only companion hygiene

For a fix that must never affect a server: `@Mod(dist = Dist.CLIENT)`, `side = "CLIENT"` on
dependencies, target mod as `compileOnly` + `optional`. Prove it by booting a dedicated server
with the jar in `mods/`: it should load the mod file, log nothing from it, and reach `Done`. Also
prove a patched client joins a server that does **not** have the jar, and that the client starts
with the target mod absent.

Gate the mixin plugin on `FMLEnvironment.dist == Dist.CLIENT` and return early otherwise. A plugin
that logs "guard enabled" on a dedicated server is lying to whoever reads that log; silence is the
correct output when there is nothing to patch.
