# Authoring a companion patch against a pinned third-party build

When you write a new mixin (companion/overlay) to bound or repair behaviour inside a third-party
mod, **pin and inspect the exact installed version of that mod** — not the mod at large, not
"latest", not a different game dist's build. Target the version the server actually loads.

## Procedure

1. **Pull the installed jar and read its declared identity.** Compare the `mods.toml` `version`
   string and mod ID against the filename; they can differ.
2. **Enumerate the real target methods from bytecode**, not from docs or a source guess:
   ```bash
   python3 -c "import zipfile; zipfile.ZipFile('<mod>.jar').extractall('/tmp/x')"
   javap -p -classpath /tmp/x <fully.qualified.TargetClass>        # signatures
   javap -p -c -classpath /tmp/x <fully.qualified.TargetClass>     # find the loop
   ```
   Confirm the exact method name, descriptor, and access (`protected` still needs a mixin
   `@Inject`/`@Redirect` with the right flags). Read the *branch structure* in `-c` to locate the
   unbounded loop or expensive call you intend to bound — the crash stack names the class, not the
   loop.
3. **Never target a synthetic lambda by name.** A failing expression inside a lambda body names a
   compiler-generated method (`lambda$place$3`) that no author wrote and any recompile may renumber;
   an injection bound to that name silently stops applying on the next upstream build. Guard at the
   enclosing named method (`@At("HEAD")` + `cancellable = true`) instead — stable, reviewer-visible,
   and it covers every unguarded access in the method at once. If the expression indexes two
   collections, guard both: they fail identically whichever is empty.
4. **Check the target jar's mixin/class layout before choosing an injection point.** Note any
   `mixins.json`, plugin classes, or accessors already present (a published `*Accessor`/`*Invoker`
   interface is the safest hook), and whether it already ships a mixin on a vanilla class you plan
   to touch.
5. **Match the exact game+loader+Java lane.** A 1.20.1 Forge companion needs the 1.20.1 ForgeGradle
   + Mixin toolchain and Java 17; do not build it with a NeoForge/26.x `moddev` project because a
   similar 1.20.1-shaped fix exists. Scaffold from an existing Forge-1.20.1 mixin project in the
   workspace rather than from a differently-versioned sibling.
6. **State the pair you are pinned to** in the artifact and report: companion version + exact
   upstream mod version/coordinates. A fix authored against 1.7.4 is not valid for 1.9.0 without
   re-inspecting that version's bytecode.

Prefer a companion mod over editing or re-shipping the third-party jar. Leave upstream version bumps
to the pack owner unless the owner names the upstream route. The companion survives an upstream
update only if the pinned signatures still match, so re-verify on the new version when it lands.

## Refmap and build gates

The refmap pipeline — plugin plus annotation processor, `MixinConfigs` manifest attribute,
`unzip -p <jar> mixins.<id>.refmap.json` showing an SRG name with descriptor, and the boot-gate
greps — lives in `minecraft-modding` / `references/mixin-build-pipeline.md`. Two rules that are not
obvious from the wiring:

- **Run `clean` before believing a refmap result.** A tree that earlier built without the annotation
  processor leaves `compileJava` UP-TO-DATE, so adding the processor still ships a jar with no
  refmap. `./gradlew clean build`, then look inside the jar.
- **A companion repo's `libs/` is gitignored.** A fresh clone fails on
  `Could not find local:<mod>:<version>_mapped_official_<mc>`; copy those exact jars from the live
  server's `/mods`, keeping the filenames the build expects, and treat them as build inputs rather
  than artifacts to commit.
- **Removing a mixin from a companion means removing it from the test tree too.** Verification
  fixtures reimplement the feature's API shape (config `overwrite(...)` arities, plugin predicate
  names, expected mixin counts), so a source-only removal compiles `compileJava` fine and then fails
  at `compileTestJava`. Grep the whole tree for the removed names before rebuilding. A jar present
  after a failed build is a partial tree, not a release candidate; gate on a green build, then
  re-read the jar.

## `remap = false` when the target has no SRG mapping — and then declare no refmap

A Forge compat shim is a method Forge adds to a vanilla class that Mojang's mappings never knew
about. It has **no SRG name to remap to**, so the annotation processor cannot bind an injection to
it by name:

```
error: Unable to locate obfuscation mapping for @Redirect target getArmorResource
warning: Unable to locate method mapping for @At(INVOKE.<target>) '...SuperpositionHandler;getCurioStack(...)'
```

Those two messages are the *same* defect, not two: the named method and the use-site target are
both absent from the mapping set. Set `remap = false` on the injector **and** the `@At` target:

```java
@Redirect(method = "getArmorResource",
          at = @At(value = "INVOKE", target = "Lcom/example/Helper;getThing(...)...;"),
          remap = false, require = 0)
```

**Diagnose it from mappings, not by guessing.** The composite mapping file the build already
produced is authoritative:

```bash
grep -n "getArmorResource" build/createMcpToSrg/output.tsrg     # absent == Forge-added, needs remap = false
awk '/^net\/minecraft\/client\/renderer\/entity\/layers\/HumanoidArmorLayer /{f=1} f&&/^\t[a-zA-Z]/{print} /HumanoidArmorLayer\$1 /{f=0}' \
  build/createMcpToSrg/output.tsrg
```

The listing shows what actually maps (`getArmorLocation (…) ResourceLocation; m_117080_`) versus
what does not. Any target absent from that file — Forge additions and all mod code — takes
`remap = false`.

**Then drop the `refmap` key entirely.** A config whose every target is `remap = false` produces an
empty refmap (`{"mappings": {}, "data": {}}`), and a declared refmap that resolves to nothing aborts
the run with a misleading message:

```
MixinInitialisationError: Error initialising mixin config <mod>.mixins.json
Caused by: IllegalArgumentException: The specified resource '<mod>.mixins.json' was invalid or could not be read
```

That reads like a malformed JSON config but means *the declared refmap is missing or unusable*.
Delete the `refmap` line from `*.mixins.json`; do not add a Gradle `processResources` copy of the
generated refmap to satisfy it, because the annotation processor writes to `build/tmp/compileJava`
and that refmap is empty for this kind of config anyway.

## Injecting into an instruction another mod adds — priority, and the silent no-bind

When the call you want to redirect does **not exist in the vanilla method body** but only appears
after another mod's mixin has injected into it, two conditions decide whether anything binds:

- **Priority must be higher than that mod's**, because higher-priority mixins apply later and
execute their injection pass against the already-transformed body. Use a priority above the default
1000 (2000 was sufficient against a mod injecting at `@At("RETURN")`), and say in the class
javadoc why, so a future reader does not "tidy" it back to default.
- **`require = 0` makes a non-binding redirect completely silent.** Combined with the priority
question, this is the trap: a run can pass mixin preparation while your redirect never matched a
single instruction. Never report such a guard as working from preparation logs alone — see the
parent skill's completion-versus-binding distinction.

## Pin the host jar inside the build, not only in prose

Add a Gradle task that reads the host jar's name **and** SHA-256 and throws unless both match the
build you inspected, and make `compileJava` depend on it:

```groovy
tasks.register('verifyHostPin') {
    doLast {
        if (hostJar.name != '<exact-filename>.jar') {
            throw new GradleException("unrecognised host jar: ${hostJar.name}")
        }
        def digest = java.security.MessageDigest.getInstance('SHA-256')
        hostJar.withInputStream { input ->
            byte[] b = new byte[65536]; int r
            while ((r = input.read(b)) != -1) { digest.update(b, 0, r) }
        }
        def hash = digest.digest().collect { String.format('%02x', it) }.join()
        if (hash != '<sha256>') { throw new GradleException("host pin hash mismatch: ${hash}") }
        logger.lifecycle("host pin OK: ${hostJar} (${hostJar.length()} bytes, sha256 ${hash})")
    }
}
tasks.named('compileJava') { dependsOn 'verifyHostPin' }
```

A companion authored against one host build must not silently compile against another; the filename
is a claim, the hash is the identity.

## Prove the guard with a probe that ships no guard

See the parent skill's "Prove a guard with a probe mod that contains no guard" — a separate throwaway
mod that constructs the real target input, calls the real production method, and shows
`threw=true` without the companion and `threw=false` with it, plus an unchanged normal-path output in
both runs.
