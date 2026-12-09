# Headless Forge client launch (exact packaged artifact)

Use this when a Forge mod must be exercised on the **real client path** on a headless host. It is the
client-side companion to `direct-packaged-classpath-launch.md` (Fabric server hand-assembly).

This is materially harder than a server launch because Forge uses the JPMS module layer, so the
game jar must NOT be treated as an ordinary classpath entry.

## Why a server boot cannot substitute

`Dist.CLIENT` code — screen/menu factories, client networking, anything behind
`DistExecutor.safeRunWhenOn(Dist.CLIENT, ...)` — never executes on a dedicated server. A mod that
resolves a deferred registry entry during mod construction will pass a server boot and crash every
real client. Never report a Forge JAR as "boot-verified" from a server run; label it
**server-verified only**, or run this gate.

Requires `xvfb-run`, `Xvfb`, and `libGL`. No real GPU or audio device is needed.

## Procedure

### 1. Install a production client instance

Prefer the installed instance over a Gradle `runClient` lane: it matches the user's environment and
avoids the Architectury/Mixin dev-transform stack entirely.

```sh
mkdir -p /tmp/<lane>-client-instance
printf '{"profiles":{},"settings":{},"version":3}' > /tmp/<lane>-client-instance/launcher_profiles.json
java -jar forge-<mc>-<ver>-installer.jar --installClient /tmp/<lane>-client-instance
```

The installer refuses without `launcher_profiles.json` ("There is no minecraft launcher profile").
It downloads the client jar and libraries but **not** `versions/<mc>/<mc>.json`; fetch that plus the
asset index yourself from
`piston-meta.mojang.com/mc/game/version_manifest_v2.json`.

### 2. Resolve classpath, natives, and the launch command

Run `scripts/forge-client-env.py` then `scripts/forge-client-cmd.py` (both in this skill). They
implement steps 3-5 below; read them before changing classpath composition.

Determine the LWJGL version from the **vanilla** json (`libraries[].name` for `org.lwjgl:lwjgl`):
3.2.2 for 1.18.2, 3.3.1 for 1.19.2. Extract natives with `scripts/extract-natives.sh` — the native
jars nest their content under `linux/x64/org/lwjgl/...`, so a plain `unzip -d natives` leaves the
`.so` files buried and LWJGL cannot find them.

### 3. Game jar handling — the module-layer trap

Forge builds the `minecraft` module itself from the game jar it locates via `--fml.mcVersion`. Any
other jar that also exports `net/minecraft/**` collides and aborts the launch:

- The raw `versions/<mc>/<mc>.jar` yields automatic module `_1._18._2`.
- Forge's split `client-*-srg.jar` under `libraries/net/minecraft/client/...` yields module `client`.

Either one produces `java.lang.module.ResolutionException: Modules minecraft and <other> export
package net.minecraft.<pkg> to module <mod>`. Add the derived names to `-DignoreList` (`client`, and
`<mc>.jar` via the `${version_name}` substitution) and keep only Forge infrastructure jars
(`fmlcore`, `fmlloader`, `javafmllanguage`, `lowcodelanguage`, `mclanguage`, `asm*`, `JarJar*`,
`bootstraplauncher`, `securejarhandler`, `eventbus`, `forgespi`, `coremods`, `accesstransformers`)
on `-cp`.

### 4. Classpath hygiene

- **Deduplicate.** Merging vanilla + Forge library lists duplicates entries; the launcher aborts with
  `IllegalStateException: Duplicate key .../java-objc-bridge-1.0.0.jar`.
- **Pin exactly one LWJGL version.** A mix produces
  `[LWJGL] [ERROR] Incompatible Java and native library versions detected` followed by a native
  `SIGSEGV` in `org.lwjgl.system.JNI.invokePP`.
- **`${version_name}` must be substituted with the VANILLA id**, because it feeds the `-DignoreList`
  entry `"${version_name}.jar"` that is meant to exclude the raw game jar.

### 5. Launch and assert on the log

```sh
xvfb-run -a -s "-screen 0 1280x720x24" sh /tmp/<lane>-client-cmd.sh nogui > boot.log 2>&1
```

## Acceptance markers

PASS requires ALL of:

- `Setting user: <name>`
- `Backend library: LWJGL version <v> SNAPSHOT`
- `Forge mod loading, version ...` / `MinecraftForge v... Initialized`
- `Reloading ResourceManager: Default, Mod Resources`
- `textures/atlas/blocks.png-atlas` created (proves the resource reload finished = main menu)
- **zero** `[ERROR]`/`[FATAL]` lines and zero occurrences of the target exception
- process still alive at the end of the observation window

## Benign noise — do not fail on these

- `Failed to open OpenAL device` — no audio device under Xvfb.
- `Could not authorize you against Realms server: ... SignedJWT: 0` — dummy offline token.
- `Shader rendertype_* could not find sampler named Sampler2` — headless GL, cosmetic.
- `Assets URL 'union:...' uses unexpected schema` — Forge union filesystem, cosmetic.
- `Mod file .../fmlcore-*.jar is missing mods.toml file` — Forge internal jars.
- `Configuration file .../fml.toml is not correct. Correcting` — first-run config correction.

## Ordering defects this gate exists to catch

A crash at `DeferredRegister$Entry.get` during `<ModClass>.<init>` is an **ordering bug in the mod**,
not a version conflict. Deferred registries only resolve after the registry phase, so registering a
screen factory from the constructor (typically via `DistExecutor.safeRunWhenOn(Dist.CLIENT, ...)`)
throws `Registry Object not present: <mod>:<entry>`. Fix by declaring the client class as
`@Mod.EventBusSubscriber(modid=..., bus=Mod.EventBusSubscriber.Bus.MOD, value=Dist.CLIENT)` with a
`@SubscribeEvent` `FMLClientSetupEvent` handler that calls `event.enqueueWork(...)`. Match the pattern
already used by sibling registrars in the same project rather than inventing a new one.

## Pitfalls

- **`./gradlew :forge:runClient` is not a usable gate for an Architectury 4.x/6.x lane.** It fails at
  `dev.architectury.transformer.TransformerRuntime` or with
  `ResolutionException: Module <mod> contains package ..., module generated_<hash> exports ...`.
  Use the installed production instance.
- **Reproduce the user's exact client versions.** Read the loader/API versions out of their crash
  report (mod list) and stage those, not only the lane pin. A version mismatch is rarely the root
  cause, but reproducing it removes it as a variable.
- **The `-p` module path is not a workaround for a missing game jar.** Adding the game jar there fails
  with `FindException: Unable to derive module descriptor ... Invalid module name: '1' is not a Java
  identifier`.
- **Do not declare a client crash fixed because the build is green or the server boots.** Only this
  gate, or the user's own successful launch, closes it.
