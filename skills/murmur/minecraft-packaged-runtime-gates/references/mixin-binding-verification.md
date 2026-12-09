# Mixin binding verification — prove injections actually APPLY

Compiling is not binding. A `@Mixin` whose target descriptor, callback type, or
parameter list is wrong compiles cleanly and fails only during class
transformation at server start — or silently does nothing at all. Treat binding
as a gate separate from compiling.

## Rule 0: `require = 0` hides coverage loss

`require = 0` turns "the target method no longer exists" from a loud boot failure
into **silent loss of functionality**. For an audit/rollback mod this is the worst
possible outcome: an unbound injection means the action is never recorded, so a
later rollback silently cannot restore it. Nothing errors, nothing logs, and the
server looks healthy.

- Prefer `require = 1` (or omit `require`, which defaults to 1) whenever the
target genuinely exists on that lane.
- Reserve `require = 0` for a target *legitimately absent on some lanes*, and then
document in a Javadoc note which lanes bind and which do not.
- A high `require = 0` count on a **shipped** lane is a live-data-integrity
  finding, not a style note — unlogged actions may already exist in production.

```bash
# count soft-required injections per lane; each is a potential silent gap
for lane in mc-1.18.2 mc-1.19.2 mc-1.20.1 mc-1.21.1 mc-26.1.2; do
  n=$(grep -rn 'require *= *0' $lane --include=*.java | wc -l)
  t=$(grep -rn '@Inject\|@Redirect' $lane --include=*.java | wc -l)
  echo "$lane: require=0 -> $n / total injections -> $t"
done
```

## Two failure classes (both compile fine)

1. **Callback type mismatch.** A non-void target (`Z`, `I`, `J`, `F`, `D`, or an
   object return) requires `CallbackInfoReturnable<T>`; only a `void` target takes
   `CallbackInfo`. `require` does not legalise this — Mixin throws
   `InvalidInjectionException: CallbackInfoReturnable is required!`. Constructors
   (`<init>`) are void and correctly keep `CallbackInfo`.
2. **Descriptor arity/order drift.** Vanilla signatures *insert and reorder*
   parameters across MC versions, not just rename them. A handler carrying the
   older parameter list fails with
   `Invalid descriptor ... Expected (...) but found (...)`.

## Procedure

1. Locate the real mapped Minecraft classes for the exact lane:
   - ModDevGradle/NeoForge:
     `libraries/net/neoforged/minecraft-server-patched/<ver>/minecraft-server-patched-<ver>.jar`
   - NeoDev cache: `~/.gradle/caches/neoformruntime/artifacts/minecraft_<ver>_server.jar`
     — **this is a bundler wrapper**; the real classes are nested inside
     `META-INF/versions/<ver>/server-<ver>.jar`. Extract both layers, or the
     class lookup fails and you will wrongly conclude the method is missing.
   - Fabric: the mapped/deobf server jar produced by Loom.
2. Dump the actual target with `javap -p` (`-s` for descriptors):
   ```bash
   javap -p net/minecraft/world/level/block/TntBlock.class | grep -iE 'prime|explode'
   ```
3. Compare each injection: target present? void vs non-void → correct callback
   class? parameter list identical and in order?
4. Boot and require readiness plus zero `MixinApplyError` /
   `InvalidInjectionException`. Because a `require = 0` failure produces NO
   error, also assert *positive* evidence: the mod's own online line and the
   feature actually firing.

## Audit the whole cell after any apply failure

Mixin apply failures abort startup, so fixing only the first reported mixin
reveals the next one on the following boot — one full boot cycle per defect,
with the cell looking "nearly working" while several independent defects remain.
After fixing any apply failure, audit **every** injection in the cell against
bytecode before re-booting.

## Worker boot claims are claims

Re-run the boot yourself against the **exact artifact hash** and quote readiness
from your own log. A repair changes the artifact digest, which invalidates every
prior boot finding for the new hash; re-establish them rather than inheriting.

## Parallel loader cells: copied common trees drift

When several loader cells are built in parallel off one base, each worker tends to
create its own `mc-<ver>/common`. Those copies drift silently. Run `diff -rq`
before consolidating and treat any *semantic* divergence — not comment wording or
import style — as a real parity defect: the same in-game action would be logged
differently per loader.

## Environment traps that look like code defects

- **Fabric's server bundler rewrites the vanilla server jar at startup.** On slow
  network storage it exceeds its internal timeout and reports
  `Error invoking MC server bundler: java.util.concurrent.TimeoutException`. This
  is a **storage** failure — check write throughput and run Fabric boot tests on
  local disk before blaming the artifact.
- **Fabric mods declaring `fabric-api`** in `fabric.mod.json` refuse to load
  unless Fabric API is staged in `mods/`. Match the API build to the MC version.
- **26.x Minecraft ships official names at runtime**, so Loom rejects
  `officialMojangMappings()` as a remap source and the lane is non-remapping (no
  `modImplementation`) — a toolchain-model change from every earlier Fabric lane.
- **Startup order hides later defects.** A crash in mixin A aborts before mixin B
  is transformed, so B's breakage is invisible until A is fixed. Do not read "one
  error" as "one defect".
