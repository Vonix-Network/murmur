---
name: headless-forge-client-boot-gate
description: Use when verifying Forge mods on the real client path.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: minecraft
---

<!-- provenance: hermes-oro:minecraft/headless-forge-client-boot-gate sha256:f7e1ca723ab83243; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Headless Forge client boot gate

Server-only boot tests do NOT exercise `Dist.CLIENT` code. A mod can boot cleanly on a dedicated server
and still crash on a user's client (e.g. resolving a `DeferredRegister` entry during mod construction,
which only runs on the client via `DistExecutor.safeRunWhenOn(Dist.CLIENT, ...)`). Never report a Forge
jar as "boot-verified" from a server run alone — label it **server-verified only**.

## When to use

Client-only registration, screen/menu factories, client networking, `Dist.CLIENT` guards, or any
change where the owner reports a client crash. Requires `xvfb-run` and `libGL`; no real GPU is needed.

A boot gate is only level 1. Three levels — the report must name which one passed:

| Level | Proves | Cost |
|---|---|---|
| 1 Boot | client starts, mods load, resources reload, main menu reached | minutes |
| 2 Live-state | registry/resource-bound objects exist and are correct after reload | probe mod |
| 3 In-world | the player actually performs the action and nothing breaks | server + scripted client |

"It boots clean" and "I read the bytecode" are never level 3. Levels 2 and 3 have their own
harnesses below; level 3's recipe is `references/in-world-gate-harness.md`.

## Procedure

1. **Install a production client instance** (matches the user's real path better than `runClient`):
   ```sh
   mkdir -p /tmp/<lane>-client-instance
   printf '{"profiles":{},"settings":{},"version":3}' > /tmp/<lane>-client-instance/launcher_profiles.json
   java -jar forge-<mc>-<ver>-installer.jar --installClient /tmp/<lane>-client-instance
   ```
   The installer fails without `launcher_profiles.json` ("you need to run the launcher first").
   Fetch the vanilla version json separately from `piston-meta.mojang.com/mc/game/version_manifest_v2.json`
   (the installer only downloads the client jar, not `versions/<mc>/<mc>.json`) plus the asset index.

2. **Resolve classpath from BOTH version jsons** (forge `inheritsFrom` vanilla), downloading missing
   libraries from each entry's `downloads.artifact.url`.

3. **Classpath hygiene — these four mistakes each produce a hard boot failure:**
   - **Deduplicate the classpath.** Merging vanilla+forge libs duplicates entries
     (`Duplicate key .../java-objc-bridge-1.0.0.jar`).
   - **Pin one LWJGL version.** Merging pulls both 3.2.1 and 3.2.2; a mix causes
     `Incompatible Java and native library versions detected` then a SIGSEGV in `org.lwjgl.system.JNI`.
     Keep 3.2.2 for 1.18.2 and extract ONLY matching `*-natives-linux.jar`.
   - **Do NOT put the raw `versions/<mc>/<mc>.jar` on `-cp`.** It yields automatic module `_1._18._2`
     and collides with Forge's `minecraft` module (`ResolutionException: Module minecraft contains
     package net.minecraft.data, module _1._18._2 exports ...`).
   - **Do NOT put Forge's split `client-*-srg.jar` on `-cp` either** — it yields module `client` and
     collides the same way. Forge's `BootstrapLauncher` builds the `minecraft` module itself from the
     game jar it locates via `--fml.mcVersion`; list `client` and `<mc>.jar` in `-DignoreList` and keep
     only Forge infrastructure jars (`fmlcore`, `fmlloader`, `javafmllanguage`, asm, `JarJar*`, \u2026) on `-cp`.

4. **JVM args** come from the forge version json's `arguments.jvm`, with placeholder substitution:
   `${library_directory}`, `${classpath_separator}`, `${natives_directory}`, `${classpath}`.
   Substitute `${version_name}` with the **vanilla** id so the `-DignoreList` entry
   `"${version_name}.jar"` matches the game jar.

5. **Add module flags the launcher normally supplies** (missing them fails at
   `UnionFileSystem.<clinit>` with `InaccessibleObjectException` on `MethodHandles$Lookup.IMPL_LOOKUP`):
   ```
   --add-opens java.base/java.lang.invoke=ALL-UNNAMED
   --add-opens java.base/java.lang=ALL-UNNAMED
   --add-opens java.base/java.util=ALL-UNNAMED
   --add-opens java.base/java.nio=ALL-UNNAMED
   ```
   plus the json's own `--add-modules ALL-MODULE-PATH --add-opens/-add-exports ...=cpw.mods.securejarhandler`.

6. **Launch headless and assert on the log:**
   ```sh
   xvfb-run -a -s "-screen 0 1280x720x24" sh /tmp/<lane>-client-cmd.sh nogui > boot.log 2>&1
   ```

## Live-state probe harness (assert on runtime objects, not on the log)

A boot gate proves the client *starts*. To prove a fix actually works you need runtime objects — the
live registry entry, the sprite set, the provider — after the resource reload has run. Build a
throwaway probe mod and drive it from a real `runClient`.

**The in-JVM probe mod is the first choice for reading live client state, not the last resort.**
Attaching a debugger (JDWP/JDI) looks cheaper because it needs no build, but it cannot invoke methods
on a running thread, and its failure modes arrive one at a time — a session disappears into instrument
archaeology before a single measurement exists. Reach for the debugger only when you cannot build
against the jar, and time-box it. See `references/live-client-state-probe.md` for the deciding table,
the JDI field-read recipes that do work, and the positive-control round trip.

Recipe (NeoForge 1.21.x, ModDevGradle):

1. **Own mod, own mod id, `dist = Dist.CLIENT`.** It is scaffolding, never shipped: give it a name
   that says so (`<thing>_verify`) and keep it out of the release repo.
2. **Fire after resources are loaded, not at mod construction.** `ClientTickEvent.Post` with a
   once-only flag and an early return while `Minecraft.getInstance().particleEngine == null` is the
   simple reliable hook. Registries and resource-bound state are not ready earlier.
3. **Reach private state by reflection, not by re-implementation.** `Field f =
   Target.class.getDeclaredField("someMap"); f.setAccessible(true);` is exact; a hand-written
   re-implementation of the class under test can be wrong in precisely the way you are trying to
   detect. Proving the NPE from vanilla's *own* `MutableSpriteSet` bytecode is far stronger evidence
   than reproducing it in your own mock.
4. **Emit greppable markers and hard-exit.** Print `PROBE_RESULT <key>=<value>` lines plus a begin/end
   pair, then `Runtime.getRuntime().halt(0)` from a short-lived thread. The run becomes deterministic
   and you never wait on a GUI that has no way to close itself.
5. **Always probe a healthy control alongside the suspect.** One broken value proves nothing; the same
   measurement returning healthy for an unaffected sibling is what identifies the variable.

Run it headless and assert on the markers:

```sh
xvfb-run -a -s "-screen 0 1280x720x24" ./gradlew runClient --no-daemon 2>&1 \
  | tee probe.log | grep -E 'PROBE_|BUILD'
```

Template: `templates/LiveStateProbe.java` — a starter probe with the hook, the reflection helpers, the
marker/exit pattern and a control-vs-suspect loop. Copy it and change the target.

You do not need Gradle to run one. Compiling a single class with `javac` against the production
instance's own jars and dropping it into `instance/mods` is the cheap path — classpath caveat, minimal
`neoforge.mods.toml`/`pack.mcmeta`, and the "delete the jar from `mods/` afterwards" rule are in
`references/live-client-state-probe.md`.

References: `references/in-world-gate-harness.md` — RCON driver, window capture, scene freezing,
worldgen/biome/tag verification (needs a real player; `forceload` will not do it) and the
calibration-first measurement method. `references/live-client-state-probe.md` — probe mod vs
debugger attach, JDI field-read recipes, and the positive-control round trip.
`scripts/measure_camera_roll.py` — calibrated horizon-tilt roll measurement with a `--calibrate`
self-test. `scripts/enumerate-surface.py` — bytecode-only enumeration of what an abstract class
actually requires a subclass to implement (walks the superclass chain and every interface; no class
loading, so no Minecraft runtime needed).
`references/modded-entity-client-registration.md` — registering an entity so a client can render it,
and inheriting a mod base class's own attribute supplier.
`scripts/guard-capture.py` — guarded frame capture for "is this entity actually drawn": asserts
player alive, target in the view cone, frame not a loading/death screen, then reports matched pixels
split into boss-bar zone vs body. Refuses rather than reporting an uninterpretable number.
`scripts/scan-generation.py` — decompress region files and search chunk palettes for a mod's block
ids, to prove a structure/feature was written into naturally generated terrain rather than merely
configured. Reports chunks scanned, chunks hit, and per-chunk palette hits.

## Registering a new entity so a client can look at it

A server-side entity proof passes with no client ever existing, then the client crashes the moment
the entity is in view:

```
NullPointerException: Cannot invoke "EntityRenderer.shouldRender(...)"
  because "entityrenderer" is null
    at EntityRendererDispatcher.shouldRender
    at LevelRenderer.renderLevel
```

**Registering an `EntityType` without an `EntityRenderer` is an unrenderable entity, not a partial
one.** `EntityRenderDispatcher` looks the renderer up, gets `null`, and dereferences it — so the whole
client dies, taking every other in-world proof with it. A placeholder renderer (any minimal
`EntityRenderer` subclass with `getTextureLocation`; a large `shadowRadius` makes it findable) is
**minimum-for-existence**, and is a different deliverable from the real model. Do not conflate them:
the model can be a later gate on a different pipeline, the renderer cannot be deferred past the first
client-side proof.

Same shape for attributes: **inherit the base class's own published supplier, override values only.**
Hand-assembling an `AttributeSupplier` for a subclass of a mod's entity base is a trap — the parent
constructor and other mods' mixins read attributes you will not guess:

- `STEP_HEIGHT` and `SCALE` are read during construction and entity load; absent → NPE or
  `Can't find attribute minecraft:generic.scale` on summon.
- `GRAVITY` was read by an unrelated mod's fall-damage mixin — a reader no attribute-by-attribute list
  could anticipate.
- Compiler/runtime errors reveal gaps **one at a time, only on paths already exercised**, so a boss
  with unflown flight phases and unreached engagement will surface its next missing attribute later.

Find the public baseline factory on the parent (`javap -p <Base> | grep -iE 'createAttributes|create\w+Attributes'`;
the one that calls `TamableAnimal.createMobAttributes()` / `Mob.createMobAttributes()` carries the full
vanilla set), then chain `.add(...)` overrides for the handful of values that should differ. See
`references/modded-entity-client-registration.md`.

### A registered renderer that draws nothing is an invisible entity, not a fixed one

The missing-renderer crash above is only half the defect class. The other half produces **no crash at
all**: `EntityRenderer.render()` draws the name tag and nothing else — the shadow comes from
`EntityRenderDispatcher`, not from the renderer. So an override that only delegates to
`super.render(...)` compiles, registers, boots, logs nothing, and renders **nothing**. The entity is
fully invisible in play while every log line says the client is healthy.

**"Renderer class present in the jar + client did not crash" only ever proves non-crashing.** It is
not evidence of drawing. A renderer is accepted on a **visual** proof — a captured frame with the
entity confirmed in view — exactly as a quest or a GUI is.

For 1.21.1 emit the geometry by hand; do not reach for a helper that is not in the API yet:

- `ShapeRenderer` and `LevelRenderer.renderLineBox`/`renderVoxelShape` do not exist in 1.21.1 (added
  in 1.21.2). Writing against them fails to compile, or worse, you assume they exist because an
  obfuscated vanilla jar hid the answer (see the pitfall).
- Use `buffers.getBuffer(RenderType.lines())` plus, per edge, two
  `vc.addVertex(matrix, x, y, z).setColor(r, g, b, a).setNormal(nx, ny, nz)` calls.
- **`RenderType.lines()` requires a normal on every vertex** or the line shader shades it black —
  an invisible-again box that looks like the original bug. Normalise the edge direction.
- Size the silhouette from `entity.getBbWidth()` / `getBbHeight()` so it tracks the entity's data
  (species chassis, scale attributes) instead of a hard-coded size.

Confirm geometry is actually emitted before touching a client — a `super`-only render or an empty
override is visible in the bytecode as the absence of these calls:

```sh
javap -p -c '<pkg>/<Renderer>$Inner.class' | grep -E 'getBuffer|addVertex|\.render:'
```

Keep the placeholder honest in the source: it is minimum-for-existence, and the real model is a
separate pre-publish gate. Do not let "the placeholder is fine" quietly become "visibility is
optional" — for a private test the bar is that the thing is *visible*.

## Proving an entity is actually drawn (frustum guard)

A pixel count over a captured frame is worthless without guards, and every unguarded attempt
produces a confident wrong answer. The two that bit hardest:

- **Minecraft yaw 0 faces +Z (south).** A target placed at `-Z` requires yaw 180. Guessing puts the
  entity behind the camera and yields a perfectly clean blank frame that reads as "not rendering".
- **A dead or unspawned player captures a death screen**, which still draws the entity's boss bar —
  so the frame has colour from the boss and no world, and the count swings wildly between runs.

So the capture script must **refuse to capture** unless every precondition holds, then classify what
it counted. Assert, in order:

1. the player entity exists and `Health > 0` (a death screen is not a view);
2. the target entity exists;
3. the angle between the player's look vector and the direction to the entity is under ~45 deg —
   compute it from `Rotation` + `Pos`, do not assume the summon direction;
4. the frame has more than a few hundred distinct colours (loading and death screens are flat);
5. split the matched pixels into the **boss-bar zone (top ~32 rows) versus the body**. A bar is a
   couple of rows spanning the width; a rendered silhouette spans hundreds of rows with structured
   left/right extents. Quoting the total without that split converts the boss bar into a false PASS.

`scripts/guard-capture.py` implements this: entity id, colour, thresholds and window resolution are
arguments, and it exits non-zero rather than printing a number it cannot stand behind. Measure the
colour from the renderer's own constants so the match is principled rather than "some red".

Corroborate the numeric result with a vision read of the same frame before reporting a pass — pixels
prove *something* of that colour was drawn, not that it looks like the intended thing.

**Vision is a candidate interpretation, never the finding.** A model asked to describe a Minecraft
frame confidently names the wrong blocks and the wrong environment: a dry modded cavern lit by
`glow_crystal` was reported as "submerged deep ocean, prismarine and sea lanterns, ocean monument",
and a thin streak of surrounding ocean was reported as "the entrance shaft". Both were plausible
readings of the same pixels. Treat the vision description as a hypothesis to check, and confirm
composition (air vs water vs which mod's blocks) with block-level RCON sampling:

```
execute if block <x> <y> <z> minecraft:air         # per cell, across the volume
```

That sampling is authoritative and cheap. A sampled `air=66 water=0` over a 105-cell grid settles a
"is the cavern flooded?" question that a screenshot cannot, because underwater fog and biome tint are
rendered, not stored.

## Proving two mixins can coexist (runtime export)

Two mods both patching `Camera#setup` does not establish a conflict — and a method-name intersection
does not establish one either. Export the **actually woven** class and read the injections:

```sh
# add to the launch command, then boot once
-Dmixin.debug.export=true
# woven output lands in <gameDir>/.mixin.out/class/<pkg>/<Class>.class
javap -p -v <gameDir>/.mixin.out/class/net/minecraft/client/Camera.class | grep -E 'handler\$'
```

The exported class lists every applied handler as `handler$<priority>$<modid>$<name>`, so a single
`grep` proves both mixins weaved. Then settle coexistence **before** the live test by reading each
handler's disassembly (`javap -p -c`):

- both handlers present → both applied, no injection failure
- each handler starts with an `instanceof` guard and returns early when it fails
- **zero `CallbackInfo.cancel()` calls in either mixin** → neither suppresses the other, so injection
  order is irrelevant and cannot matter
- the guards test classes from mutually exclusive hierarchies → one target object cannot satisfy both
- neither jar references the other's package root at all
  (`unzip -l A.jar | grep -c <B_package_root>` → 0 each way)

Those together make the conflict **structurally impossible**, which is a stronger and more honest
claim than "the ride looked fine". If any of them fails, fall through to the in-world gate — a shared
guard over overlapping type hierarchies is precisely the case that only a live test can settle.

## In-world behavioural gate

Level 3: drive a real client into a world and make the player perform the action. Needs a dedicated
server on the same pinned mod set plus a scripted client.

1. **Server**: `<installer> --installServer <dir>`, copy the same `mods/`, `eula=true`, and enable
   RCON (`enable-rcon=true`, `rcon.port`, `rcon.password`). Set `allow-flight=true` and
   `max-tick-time=-1` so the harness cannot manufacture a false failure.
2. **Drive it over RCON** — summon, teleport, mount, read entity NBT. A ~40-line socket client is
   enough (length-prefixed packets; type 3 auth, type 2 command); no dependency needed.
   `references/in-world-gate-harness.md` has one.
   **Mount the way a player mounts:** teleport the player onto the mount first, then `ride ... mount`.
   From a few blocks away the command reports `started riding` and silently no-ops. A server-side
   mount also *bypasses the mod's consent path* (taming, bonding, `canBeTameRidden`), yielding a
   mounted-but-inert entity that reads as a mod defect. If the mod gates riding, also exercise the
   real interaction — a creative-mode right-click frequently auto-tames — before concluding anything.
3. **Send the client straight into the world**: append `--quickPlayMultiplayer <host:port>` to the
   launch command, and write `options.txt` containing `onboardAccessibility:false` so the first-run
   dialog cannot block a headless run.
4. **Make the test non-fatal**: `gamemode creative`, `effect give <p> resistance`/`slow_falling`, a
   stone platform at the test altitude, `gamerule doImmediateRespawn true`, kill stray mobs, and
   freeze `doDaylightCycle`/`doMobSpawning`/`doWeatherCycle`. A death screen and a drifting scene are
   the two biggest sources of a false reading.
5. **Measure, do not eyeball** — capture the game window and read the property under test
   numerically, calibrating the instrument first (next section).

## Writing the evidence file

A gate that produces a number but no durable artifact gets re-litigated. Write one markdown evidence
file per gate and structure it so a reader can audit without re-running anything:

1. **Verdict line first**, naming the level and any OPEN item.
2. **Pinned candidate table** — exact versions and filenames for every mod plus loader/MC, and the
   sources (catalog + file id) they came from.
3. **Per-level log markers** quoted verbatim, with the error tally stated as a count (`0 ERROR, 0
   FATAL`) rather than "clean".
4. **Structural proof** where it exists — the woven-class handler dump, the jar non-reference counts.
5. **Measurement tables** with the raw per-condition values, not just the summary statistic.
6. **Harness bugs you found and fixed**, each with the wrong predicate and the corrected one. A reader
   needs to know which earlier results an instrument bug invalidated.
7. **Retractions** — any number you previously reported and are now withdrawing, named explicitly.
8. **What this does NOT cover** — the adjacent questions the gate did not answer, so a later session
   does not inherit an overclaim.

Section 8 is not boilerplate. A gate report that lists its own boundary is what lets the owner close a
decision; one that implies total coverage forces them to re-open it.

## Acceptance markers

Level 1 PASS requires ALL of:
- `Backend library: LWJGL version <v> SNAPSHOT`
- `Forge mod loading, version ...` / `MinecraftForge v... Initialized`
- `Reloading ResourceManager: Default, Mod Resources`
- `textures/atlas/blocks.png-atlas` created (proves the resource reload completed = main menu)
- **zero** `[ERROR]`/`[FATAL]` lines and zero occurrences of the target exception
- the process stays alive for the observation window

Level 3 PASS requires ALL of:
- the action reports success in the command response (`Summoned new X`, `started riding X`)
- the authoritative server state agrees (`RootEntity`/`RootVehicle` id equals the expected id)
- the player stays connected for the whole observation window with health intact
- the measured property is inside its expected band, against a **calibrated** instrument
- zero `[ERROR]` in either log and the client process alive at the end

## Benign noise — do not fail on these

- `Failed to open OpenAL device` / sound engine errors — no audio device under Xvfb.
- `Could not authorize you against Realms server: ... SignedJWT: 0` — dummy offline token.
- `Assets URL 'union:...' uses unexpected schema` — Forge union filesystem, cosmetic.
- `Mod file .../fmlcore-*.jar is missing mods.toml file` — Forge internal jars.
- `Reference map '...refmap.json' could not be read` — dev-env only, harmless in production.

## Pitfalls

- **`./gradlew :forge:runClient` (Architectury dev harness) is unreliable** — it fails with
  `dev.architectury.transformer.TransformerRuntime` class-not-found or
  `ResolutionException: Module veco contains package ..., module generated_<hash> exports ...`.
  Use the installed production instance instead; it also matches the user's environment.
  **ModDevGradle is the exception**: a plain `./gradlew runClient` on a ModDevGradle project
  (`net.neoforged.moddev`) starts a real client headlessly and is the cheapest probe harness there is.
  Do not generalise the Architectury failure to every `runClient`.
- **A `-D` passed to `./gradlew` does not reach the forked game JVM.** `./gradlew runClient
  -Dsome.flag=true` sets the *Gradle* JVM's property; the game runs in its own process and never sees
  it, so a feature gated on that flag silently stays off and you conclude the feature is broken. Wire
  such flags as Grenle/Gradle build properties (`-Pflag=true`, read via `project.findProperty`) or add
  them to the run config's `systemProperty`.
- **`createMinecraftArtifacts` failing with `error: release version 21 not supported` is a JRE, not a
  code problem.** The NeoForm pipeline compiles Minecraft and needs `javac`. Check `$JAVA_HOME/bin/javac`
  exists before blaming the project; when only a JRE is installed Gradle may auto-download a real JDK
  under `~/.gradle/jdks/`, so point `JAVA_HOME` at that path rather than at a system `java-21-*` that
  ships no compiler.
- **A `Permission denied` on `./gradlew` after `git clone` is a lost exec bit, not a broken wrapper.**
  `chmod +x gradlew`. If the repo tracks modes and you do not want the chmod in the diff, set
  `git config core.fileMode false` so a host-specific mode change does not pollute the candidate.
- **A wrapper that cannot find its own main class means the wrapper directory is misplaced.**
  `Could not find or load main class org.gradle.wrapper.GradleWrapperMain` is what you get when
  `gradle-wrapper.jar` sits at `wrapper/` instead of `gradle/wrapper/`. Copy the whole `gradle/`
  directory, not just its contents.
- A client crash at `DeferredRegister$Entry.get` during `<ModClass>.<init>` is an **ordering bug in the
  mod**, not a version conflict. Fix by moving the registration into `FMLClientSetupEvent`
  (`@Mod.EventBusSubscriber(modid=..., bus=MOD, value=Dist.CLIENT)` + `event.enqueueWork(...)`),
  after the registry phase has fired.
- **A frame-difference metric cannot measure camera or view instability.** Mean absolute pixel
difference between frames reports the *ridden entity's idle animation* as instability. Prove which
one you are measuring by toggling the suspect mod's own feature (its turbulence / camera-shake /
roll config): if the number does not move, the metric is reading animation and the conclusion is
invalid. Measure a geometric property of the scene instead — horizon tilt for camera roll — and
calibrate it before trusting it.
- **Calibrate any image-derived measurement against a known perturbation before reporting a number.**
Rotate a real captured frame through known angles and check the detector recovers them; carry the
recovered offset into the reported figures. An uncalibrated fit reported 15 deg of roll on a level
camera — the fit was finding scenery, not the horizon. A residual of tens of pixels on a 480px frame
means the detector failed, not that the phenomenon is large.
- **A capture of the X root is not the game frame.** Resolve `DISPLAY` (and `XAUTHORITY`) from the
live client's `/proc/<pid>/environ`, not from the first `Xvfb` in the process list — stale displays
from earlier runs stay alive. Then capture the window itself
(`xdotool search --name Minecraft` → `import -window <wid>`); root captures pad the game with black
borders and mismatched size.
- **`sed -i` that appends a `server.properties` key creates a duplicate, and Minecraft reads the
first.** `allow-flight=false` near the top silently defeats an appended `allow-flight=true`. Dedupe
by key in a small script rather than appending, and re-read the file to confirm one occurrence.
- **`/ride` needs the `mount` subcommand, an adjacent player, and it bypasses the mod's consent path.**
`ride <player> mount <entity>` / `ride <player> dismount`; the bare form returns
`Incorrect argument for command`, easy to mistake for a mod rejecting the mount. From more than a
couple of blocks away it returns `started riding` and then silently no-ops — teleport the player onto
the mount first (`execute as <mount> run tp <player> ~ ~ ~`). And because the command skips the mod's
own taming/bonding gate, the result can be mounted-but-inert; when a mod gates riding on taming,
exercise the real interaction too before blaming the mod.
- **A mount check that greps for `RootVehicle` is inverted.** `data get entity <p> RootVehicle` prints
a large NBT dump on success, and the failure string is `Found no elements matching RootVehicle` — so
`"RootVehicle" in output` is true exactly when the mount FAILED. Match the expected mod-namespaced id
instead (`re.search(r"<ns>:", out)`). One inverted predicate can manufacture an entire run of false
"mount failed" results that look like a mod defect.
- **Prove the instrument is live before trusting a single number from it.** Read the same field in two
states that must differ (at rest vs mid-action) and require the value to actually move; a field that
`/data get` prints happily may be a stored default rather than live state. Then repeat one input
across trials: an instrument returning three different answers for identical input (0.00, +7.68,
−0.725) or saturating at a clamp (−90.000) cannot establish any curve — withdraw the earlier reading
rather than reporting the most convenient one, and say the criterion is OPEN.
- **A binary "step distance" threshold mislabels fast travel as a teleport.** A high-speed mount
legitimately covers many blocks between samples. Record position with wall-clock timestamps and
compute blocks/second: continuous 20–30 b/s is flight, while one isolated spike between ordinary
samples is a teleport. Do not tune a jump threshold before you have the velocity distribution.
- **A field can be live and still be the wrong field for the state you are in.** One float may be
written on only one of two mutually exclusive code paths (climb vs level flight, ridden vs ridden-by-
other), so a perfectly stable read of `0.000` means you are on the branch that never assigns it — not
that the feature is broken. Find the write sites before interpreting the value:
`javap -p -c <Class> | grep -E 'putfield|putstatic'` and read which branch reaches each, then check
the branch predicate on the live object (a nullable engine/component field is usually the switch).
Reporting "the camera never rolls" off such a read is an instrument error, not a finding.
- **Read a mod's shipped config default from a config file the mod generated itself, before you edit
it.** Not the docs, not a wiki, not your own modified copy — launch once clean, then read the generated
file. The default is a design input (does steering also roll the vehicle? does the mechanic exist at
all out of the box?), so get it from the artefact. Corollary: any config you flip to *isolate* a
measurement must be restored, and the shipped behaviour then confirmed in its own run — a result
obtained under a non-default config does not describe what players get.
- **A mod's own config comment is a claim, and the setting can be reachable yet do nothing you can
measure.** Read the default from the generated file (the rule above), then confirm at runtime that the
value reached the process and that flipping it changed the behaviour under test. A setting read back as
the new value, with the measured quantity unchanged in both runs, means the setting does not control
that quantity — report the observed behaviour and the config comment's promise separately rather than
resolving the contradiction in the comment's favour. Quest text and player docs must follow the
measurement, not the comment.
- **Network-synced `EntityDataAccessor` fields are invisible to `/data get`.** Values registered via
`defineSynchedData` (bank angle, flight pitch, visual state) live in the client's synced copy, so a
server-side RCON harness reads `Found no elements matching <field>` and wrongly concludes the feature
is absent. Confirm the declaration with `javap` (look for `EntityDataAccessor`) before reporting it
missing; reading it needs the client-side probe harness above.
- **`forceload` may or may not make a position queryable — measure it, do not assume.** Its effect on
generation is version- and timing-dependent: on 1.21.1 NeoForge `forceload add` printed `Marked N
chunks` and the same position answered `execute if biome <pos> <biome>` with `Test passed` within
~12 s, while earlier runs on another build kept answering `That position is not loaded`
indefinitely. Poll `execute if block <pos> <block>` (or `if biome`) for a bounded window and treat
`That position is not loaded` as **unknown**, never as a tag miss or a negative finding. For
worldgen *presence* the authoritative read is a region-file scan of generated chunks
(`scripts/scan-generation.py`), not a probe of one position. And never long-haul teleport the client
into heavy worldgen, which times it out and voids the run.
- **`/locate` legitimately takes ~40 s, and an impatient RCON drain reads an empty reply.** A low
  spacing/separation structure set makes the command scan for tens of seconds; a drain that closes
  after a second or two returns an empty string, which reads exactly like "structure not found".
  Hold the socket and drain 40–60 s for this command, corroborate with the server's own
  `Locating element` log line, and only then conclude anything. Both
  `locate structure <ns:id>` and `locate structure #<ns>:<tag>` are worth running — the tag form
  also proves the structure carries the tag you think it does.
- **A zero result on a fresh world is a precondition failure, not a finding.** Spawn rules gate on
`world_age.min_days`, an active-time window, player distance and world caps; day 0 + spectating +
a-short-wait cannot spawn anything by construction. State the preconditions your rig cannot satisfy
rather than reporting the zero as a negative.
- **Every agent-run measurement needs a positive control that must be true.** Test the case you already
know the answer to (a vanilla biome against a tag you know contains it, a healthy sibling, a stored
value written and read back) before believing any 0/N. Twice in one session a negative only became
interpretable after the control passed — and one honest "0/10" turned into "1/1 confirmed" once the
chunk was actually loaded.
- **`javap` ships with a JDK, not a JRE.** If the `JAVA_HOME` you launch with has no `javap`, borrow
it from any other installed JDK on the host (`ls /usr/lib/jvm/*/bin/javap`) — do not conclude the
class cannot be inspected.
- **The vanilla client jar is obfuscated, so it silently answers "no" to every API question.**
`unzip -l versions/<mc>/<mc>.jar | grep <SomeClass>` returns 0 and `javap` on the extracted entry
prints nothing, because class and member names are scrambled — that is an instrument failure, not
proof the class is absent. It hides real absences (a helper added in a later MC version) behind the
same silence as real presences. Confirm an API against the build classpath (the compiler is the
authority) or the NeoForge `*-userdev.jar` (`joined.lzma`), and confirm an *absence* by writing the
call and letting the build reject it — not by grepping the obfuscated jar.
- **An RCON reader that does not drain misaligns every subsequent response.** A single `recv` per
command leaves surplus packets queued, so each reply arrives attached to the *previous* command and the
whole timeline shifts by one — which reads as engagement never firing, or as a pass that is really the
response to something else. Drain until timeout after auth and after every command, and take the last
complete packet:
```python
s.settimeout(0.4)
def drain():
    outs = []
    while True:
        try:
            ln = struct.unpack("<i", s.recv(4))[0]
            p = b""
            while len(p) < ln:
                p += s.recv(ln - len(p))
            outs.append(p[8:-2].decode("utf8", "replace"))
        except socket.timeout:
            return outs
```
  Positive transition markers (printed by the mod under test) are the trustworthy read; a boolean the
  harness computes can be wrong while the marker is unambiguous.
- **A port answering does not prove which build is live.** Confirm the deployed jar is the one you
  rebuilt before counting any result: compare the jar's mtime against the server process start time
  (`ps -eo pid,lstart`), and grep the deployed jar for a string only the new build contains. A process
  that started before the jar was staged still holds the old classes in memory, and a stale older
  process from an earlier attempt can be resident without owning the port — check `ss -ltnp` for the
  actual owner.
- **Do not read a mid-boot client log as a failure.** A poll taken while the client is still loading
  shows a short log that ends mid-mixin-initialisation and no join line; that is not a crash. Before
  calling a launch failed, confirm against the server's own `joined the game` line and check that the
  log is still growing between polls. An exit code alone says nothing — a clean session torn down by
  the harness exits non-zero too.
- **The client needs the pack's mods, including the client-only ones the server excluded.** A client
  with an empty `mods/` joins far enough to be rejected on channel mismatch
  (`Channel [<ns>:<chan>] failed to connect: This channel is missing on the client side, but required
  on the server!`, then `Client disconnected with reason: Incompatible client!`) — and the mods that
  must be present are precisely the ones removed from the server for being client-only. Copy the
  server set, then add back every `side = "client"` jar.
- **A probe that returns the same answer at every depth is a dead probe, not a uniform world.**
  `execute if block X Y Z <block> run say W` returns an EMPTY string over RCON — only the bare
  `execute if block ...` form answers `Test passed` / `Test failed`. A crater-width script built on the
  `run say` form therefore classified every sample as "solid" and confidently reported "radius 2..2 at
  every depth" — a perfectly uniform result that reads like a finding and is an artifact. Any probe
  must pass a **self-test against known states** before its numbers count (water at the ocean surface,
  air in open sky, air inside a known cavern), and a suspiciously uniform read is the signal to run
  that self-test rather than to report the number.
- **A control inside the thing under test is not a control.** A crater-rim measurement used a "control
  ring" at radius 40 to find undisturbed seabed, but the structure declared `cavern_radius: 70` — so
  the ring sampled the structure's own cavern, returning seabed at two bearings and open water at the
  other two. Put the control outside the full declared footprint, and treat inconsistent control
  readings as a bad control rather than as terrain irregularity.
- **A screenshot read alone files false defects; block-level reads are authoritative.** Vision described
  a dry, lit Hidden World cavern as "submerged, prismarine and sea lanterns, an Ocean Monument" — the
  fog read as water and the custom palette read as vanilla blocks. RCON sampling of the same volume
  returned `air=66 water=0`, i.e. dry and breathable. Use screenshots to judge appearance (does it read
  like the intended art), and block/state queries to judge fact. Never let a vision description
  overturn a block-level measurement, and never let a block measurement claim an aesthetic verdict.
- **One process can own several ports, so freeing a port can kill an unrelated service.** A dedicated
  server holds both the game port (25565) and the RCON port; `kill -9` on the pid found via
  `ss -ltnp | grep <port>` to clear a *different* port took the whole playtest server down, and the
  background task then reported `exit 137` — which reads exactly like an OOM kill. Before killing for a
  port, print every port that pid owns (`ss -ltnp | grep "pid=<pid>"`) and confirm what the process
  actually is. After an unexplained `exit 137`, check `dmesg`/`journalctl` for OOM evidence and available
  memory (`free -m`) *before* hypothesising a crash: no OOM record plus healthy memory means something
  killed it deliberately — often a `kill` you issued yourself from a cleanup command whose blast radius
  you did not check. Same class as the jar-staleness rule: the action you took is part of the evidence.
- **An edit to source is not a change to the shipping artifact.** Removing a dead constant, fixing a
  renderer, correcting a config — any of these verified by grepping the source tree leaves the built
  jar untouched, and the jar is what runs. A "fixed" dead value was reported gone from a clean source
  grep while the deployed jar still carried it in bytecode; the fix lands only when the rebuilt
  artifact is verified. Grep the *jar* (`javap -p -c` on the extracted class, or a string unique to the
  new build) and re-run the behavioural proof on the rebuilt artifact before claiming the defect closed.
  Corollary: a proof that ran on an earlier jar does not transfer — restate the jar hash it ran
  against, and treat the old hash as superseded.
- **Identical per-class pixel counts across different camera positions mean the classifier is reading
  the HUD, not the scene.** Three frames captured from three different positions returned exactly the
  same `crystal_glow 3544` and `bright_neutral 13841` — the frames were genuinely fresh (differing
  hashes), so the counts were real, and still meaningless: the matched content was the sky gradient and
  UI chrome, which do not move when the camera does. Two guards: crop the HUD and boss-bar rows before
  classifying, and require the class counts to **change** between two frames that must differ (before
  and after moving the camera, or with and without the subject). An invariant count across a moving
  viewpoint cannot describe the world.
- **`/locate` returns the structure's placement origin, not the feature's centre.** For a structure
  built from a large template plus a procedural volume, the blocks can sit 40–50 blocks from the
  located coordinate; probing the anchor column and finding no palette blocks is not a missing
  structure. Locate once to prove the generator placed it, then scan the footprint (or use the
  region-file scan) to find the actual geometry, and derive the offset before framing any visual.
- **A palette block's absence at the surface is expected, not a defect.** Structure content lives where
  the structure's design puts it — cavern blocks in the cavern, while the connection between surface
  and cavern is a water or air column. Confirm the connection separately by walking one column
  top-to-bottom (`execute if block` at descending y) before concluding an entrance is missing.
- **`pgrep -f <pattern>` matches the shell running it, so "is the client alive?" self-reports true.**
  `pgrep -f BootstrapLauncher` (and the same pattern inside a `$(...)` in the command you are typing)
  returns a pid for your own process. A liveness check built this way said "client IS running" when no
  client existed, and the next assumption — that a disconnect was the client dying — was built on it.
  Establish liveness by scanning `/proc/<pid>/cmdline` for the JVM's main class **and** corroborating
  with the server's own `list` output.
- **Run one client at a time.** Overlapping launches leave earlier processes resident, so a join or a
  crash cannot be traced to the build you think you are testing, and the forensics collapse into
  guesswork. Kill the previous client (by pid, from `/proc`), confirm zero are left, then launch — and
  record which log belongs to which attempt (`client_run<N>.log`) so a join line always has one owner.
- Confirm the client jar version **on the user's own crash report** matches the harness; mismatch
  (e.g. Architectury 4.12.94 vs a 4.11.93 lane pin) is worth reproducing, but is rarely the cause.
