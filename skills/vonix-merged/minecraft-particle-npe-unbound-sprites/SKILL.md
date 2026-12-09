---
name: minecraft-particle-npe-unbound-sprites
description: Use for MC 'Exception while adding particle' NPE crashes.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: minecraft
---

<!-- provenance: hermes-oro:minecraft/minecraft-particle-npe-unbound-sprites sha256:c4ae42517b442792; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Particle NPE: unbound sprite sets

Recognise and fix the most common modded-particle client crash without guessing.

## When to Use

- A client crash report contains `Exception while adding particle` or
  `NullPointerException: Cannot invoke "java.util.List.size()" because "this.sprites" is null`.
- The stack trace passes through `ParticleEngine$MutableSpriteSet.get` and
  `TextureSheetParticle.pickSprite` into a mod's `ParticleProvider.createParticle`.
- Players crash-loop on join in one specific biome or mod dimension while others are fine.
- You are writing a fork or patch that must make an unbound particle type harmless.

## Signature

```
Exception while adding particle
java.lang.NullPointerException: Cannot invoke "java.util.List.size()" because "this.sprites" is null
  at net.minecraft.client.particle.ParticleEngine$MutableSpriteSet.get
  via TextureSheetParticle.pickSprite
  from <mod>.SomeParticle$SomeFactory.createParticle(...)
```

Client-only. No server crash report. Frequently re-fires on **every join** while the player stays put.

## The mechanism (memorise this before theorising)

1. `ParticleEngine.registerSpriteSet(type, registration)` creates an **empty** `MutableSpriteSet`
   (`private List sprites` = `null`) and registers the provider against it.
2. On resource reload, vanilla lists `assets/<ns>/particles/*.json` and calls
   `spriteSets.get(id).rebind(list)` for each.
3. **A registered type with no JSON never gets `rebind`**, so `sprites` stays `null` forever.
4. `MutableSpriteSet.get(int,int)` then dereferences `this.sprites.size()` → NPE.

So the crash almost always means **a missing particle-definition asset**, not a broken factory.
The factory in the stack trace is usually correct and often byte-identical to a healthy sibling.

## Diagnose in five minutes

```bash
# 1. Enumerate: registered types vs definition JSONs. A mismatch names the culprit.
unzip -l mod.jar | grep 'assets/.*/particles/' | wc -l      # JSONs
# types: grep the mod's registry class for register("name", ...)
grep -oE 'register\("[a-z0-9_]+"' .../ACParticleRegistry.java | sed 's/register("//;s/"//'

# 2. Prove the factory is innocent: compare its class hash across versions.
#    Identical hash across all releases = upstream never touched it, so no upgrade fixes it.
unzip -p mod.jar 'path/SomeParticle$SomeFactory.class' | sha256sum

# 3. Confirm the throwing line (line numbers in crash reports are often the
#    enclosing statement, not the call):
javap -p -c -l 'SomeParticle$SomeFactory.class' | grep -A12 LineNumberTable
```

Do **not** accept "the factory forgets to populate the sprite set" as a root cause without step 1.
`MutableSpriteSet` is package-private with a private field and no public setter except `rebind` —
a factory physically **cannot** populate it. That alone refutes the theory.

## Who spawns it (and why it's only some players)

Check whether the mod spawns the type at all:

```bash
grep -rn 'THE_PARTICLE.get()' src/ | grep -i addparticle
```

If only the registry/provider lines match, the mod never spawns it — a **foreign** spawner does.
Common culprits: dimension/worldgen mods that assign randomised ambient particles per biome from a
weighted list of all registered mod particles (e.g. Infinite Dimensions
`config/infinity/modular/<ns>/particles.json`). The roll is seeded per biome, so one dimension
crash-loops while others are fine — which explains "only this player, only this dimension" tickets.

Ambient spawn path: `ClientLevel.doAnimateTick` → `getBiome(pos).getAmbientParticle()` →
`LevelRenderer.addParticle` wraps any throw in `CrashReport.forThrowable(..., "Exception while adding particle")`.

## Fix

**Root cause (required):** add `assets/<ns>/particles/<type>.json`:

```json
{ "textures": [ "<ns>:<existing_sprite>" ] }
```

Reuse the sprite a sibling particle already uses unless the effect needs its own art. Verify the
texture exists in `assets/<ns>/textures/particle/`.

**Defence in depth (optional, add it):** guard the factory before constructing the particle:

```java
if (!hasBoundSprites(spriteSet)) {
    return null;   // ParticleEngine.makeParticle tolerates null: the particle is skipped
}
```

```java
private static boolean hasBoundSprites(SpriteSet set) {
    if (set == null) return false;
    try {
        return set.get(RandomSource.create()) != null;   // NOT get(0,0): that is /0 on a 1-sprite set
    } catch (RuntimeException e) {
        return false;
    }
}
```

`get(int,int)` computes `age*(size-1)/lifetime` — it divides by zero for a zero lifetime and is
meaningless for a single sprite. `get(RandomSource)` is the only safe probe. Place the guard
**before** the particle constructor so nothing is allocated.

## Verify on the real client, not by reading code

Server boot proves nothing here — the bug is client-only. Use a throwaway NeoForge mod that runs
after resource reload and reflects the live `ParticleEngine`:

- `Field spriteSets` / `Field providers` on `ParticleEngine` are private → `setAccessible(true)`.
  **Select the field by its generic type, not by being the first `Map` on the class:**
  `f.getGenericType().getTypeName().contains("MutableSpriteSet")`. Taking the first
  `Map<ResourceLocation, …>` field picks the **providers** map and throws a confusing
  `ClassCastException` naming a provider class, which reads like a broken mod rather than a bad
  probe.
- For the type under test, read `MutableSpriteSet.sprites` reflectively: `null` = unbound = the bug.
- Compare against a healthy sibling type; the contrast is the proof.
- To prove the guard: rebuild the factory via its `SpriteSet` constructor with a fresh unbound
  `MutableSpriteSet` and call `createParticle`. Patched returns `null`; unpatched proceeds and throws.
- Run it headless: `xvfb-run -a ./gradlew runClient`, grep for your marker lines.

### Prove it with a paired control, not a single pass

The acceptance gate is **two runs with one variable changed**: build with the definition asset
absent and require the reported NPE; restore it and require a bound sprite. A single passing run
proves only that *something* is bound — it cannot distinguish your fix from an unrelated rebuild.
Two ways this silently produces a false PASS, both of which happened:

- The dev run loaded `build/resources/main`, which still held the asset after it was deleted from
  `build/libs` — see the pitfall below.
- The probe used `get(int,int)`, whose `ArithmeticException` at lifetime 0 looks like "unbound" but
  is not. Use `get(RandomSource)`.

State in the evidence which single variable was changed between the two runs.

See `headless-forge-client-boot-gate` for harness details.

## Pitfalls

- **NeoForge 1.21.1 loads mixin configs from `neoforge.mods.toml`, not the jar manifest.** A
  `MixinConfigs` manifest attribute alone is silently ignored — the plugin never runs, the mixin
  never applies, and nothing errors. Declare `[[mixins]]\nconfig = "<modid>.mixins.json"` in
  `META-INF/neoforge.mods.toml` and assert the injected method is present (reflect on the target
  class for a method whose name contains your handler name) rather than assuming it applied.
- **A guard mixin on the factory may never load.** Resource reload can populate sprite sets
  without ever loading `SomeParticle$SomeFactory` (providers are registered lazily), so absence
  of a `Mixing … into …` line proves nothing. `Class.forName` the target in a client-tick probe
  first, then inspect it.
- **`-D` on `gradlew` never reaches the forked game JVM.** Add
  `jvmArgument "-Dflag=${project.property('flag')}"` to the `runs.client` block and pass
  `-Pflag=true`. `--args` also fights the run config's own program arguments; use
  `programArgument`.
- **Dev runs load `build/resources/main`, not `build/libs/*.jar`.** Overwriting the jar does not
  change a dev run, and `processResources` re-copies from `src` every run — so a "control" run
  with the asset moved out of the built tree still passes. To make a true control, move the file
  out of `src/main/resources` **and** `rm -rf build/resources`.
- **JRE vs JDK.** A NeoForge build fails at `createMinecraftArtifacts` with
  `IllegalArgumentException: error: release version 21 not supported` when `JAVA_HOME` points at a
  **JRE**. Check `$JAVA_HOME/bin/javac` exists; Gradle may have auto-downloaded a real JDK under
  `~/.gradle/jdks/` — point `JAVA_HOME` there.
- **Hard-coded dev paths.** Upstream `deploy` tasks sometimes hard-code an author's instance path
  (e.g. `D:/instances/...`), making `build` die with `URISyntaxException` on any other host.
  Wire it to a Gradle property with a clean skip; it is build ergonomics, not a mod change.
- **Line numbers mislead.** The crash frame's line may be the enclosing statement. Resolve via
  `javap -c -l` bytecode offsets before "fixing" the wrong line.
- **Don't accept "no changelog mentions it" as proof no fix exists.** Compare class hashes and asset
  inventories across releases instead — that is decisive.
- **A `null` level in a probe** makes healthy factories throw `Cannot read field "random" because
  "world" is null`. That is your harness, not the bug; don't report it as a finding.
- **Keep mod id and dependency ranges identical** when shipping a fix as a fork — that is what makes
  it a drop-in jar swap instead of a pack migration.
- **Verify the source tree reproduces the released jar** before forking (compare every entry hash).
  Repos frequently sit several unshipped commits past the release tag.
