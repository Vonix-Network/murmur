---
name: neoforge-mixin-compat-mod
description: Ship a standalone mixin compat jar for NeoForge mods.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: minecraft
---

<!-- provenance: hermes-oro:minecraft/neoforge-mixin-compat-mod sha256:9ecd7a2f2a821324; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# NeoForge mixin compat mod (no Gradle, locally verified)

Use when two published NeoForge mods are incompatible and the user needs a distributable drop-in fix: do **not** republish a patched copy of someone else's jar (duplicate `modId` on one instance breaks startup, and pack updates overwrite it). Ship a separate mod that mixins the broken method.

## Prove it is a code incompatibility before building anything

A compat jar is containment for a defect in someone else's code. If the crash is actually bad *data*, the jar hides the symptom while the broken producer keeps emitting it — and you will have shipped a permanent resident where a one-file config edit was the whole answer. Rule out the data causes first:

1. **A generated config pool naming ids that no longer exist.** Many mods materialise a registry snapshot into config JSON at runtime (`config/<mod>/modular/*/effects.json`, and equivalent mob/item/block pools). A dependency update that removes or renames entries leaves that pool stale, and the consumer calls a codec `load()` that returns `null` for an unresolvable id, storing the null. Procedure: the `minecraft-runtime-bug-investigation` skill, `references/generated-config-pool-crashes.md`.
2. **Saved entity/item NBT holding an id from a mod version that is gone.** Decide whether the crashing object was built at spawn or loaded from disk; the second needs the saved data repaired too.

Only when no data cause survives that audit is a mixin jar the answer. Even then, describe it as what it is: a workaround with an explicit deletion condition, not a repair. The missing null-check still belongs to that mod's author — report it upstream rather than letting the shim become permanent.

## Scope the blast radius before building

1. **Name the two parties from the stack, and label the rest as plumbing.** Only two mods are in an incompatibility: the one whose code references a symbol, and the one that removed it. Everything else in the trace is dispatch (`ServerLifecycleHooks.handleServerStopping`, Forgified Fabric API lifecycle events, a jarjared helper inside the failing jar, that mod's own required library). Do not let the bystanders widen the fix or the project name.
2. **Check the other party is really unmaintained before proposing a drop-in fix.** Read the latest file list on both the CurseForge and the upstream release API and the repo's `pushed_at` / open issue tracker. "This MC lane is finished" (the maintainer moved to a newer Minecraft scheme) is NOT the same as "the project is abandoned" — the first means nothing will be backported for your version, the second means nobody will ever fix it. Which mod is dead decides who the fix belongs to and whether a compat mod is justified at all.
3. **Never claim the pair is the only affected one unless you scanned every jar.** One stack trace proves one consumer. If the count matters (naming a public project, telling pack authors), either scan every jar in the pack for the removed symbol and say so, or state the limit plainly: "no other consumer surfaced".

Release-side naming and listing rules live in `curseforge-publishing` — name the project after the mod that is broken, not the one that broke it.

## Build without the MDK

1. Install a real server first (`java -jar neoforge-<ver>-installer.jar --installServer <dir>`); the `libraries/` tree holds everything needed to compile:
   - Mixin: `libraries/net/fabricmc/sponge-mixin/*/sponge-mixin-*.jar`
   - `net.neoforged.fml.common.Mod`: `libraries/net/neoforged/fancymodloader/loader/*/loader-*.jar`
   - `org.objectweb.asm.tree.ClassNode` (`IMixinConfigPlugin`): `libraries/org/ow2/asm/asm-tree/*`
   - `org.slf4j`: `libraries/org/slf4j/slf4j-api/*`
2. `javac -proc:none` — otherwise the Mixin annotation processor aborts with `Mixin target <class> could not be found` when the target jar is not on the compile classpath.
3. Jar layout: `META-INF/neoforge.mods.toml` (with `[[mixins]] config=`), `<modid>.mixins.json`, `pack.mcmeta`, empty `<modid>.refmap.json` (`{"mappings":{},"data":{"searge":{},"named:intermediary":{}}}`), classes.
4. Target another mod's class with `@Mixin(targets = "...", remap = false)` and `remap = false` on the injector; no refmap entries are needed for non-Minecraft targets.

## Non-obvious rules that decide pass/fail

- **Never `Class.forName` the mixin target** in `IMixinConfigPlugin.onLoad` (or a `@Mod` constructor) to decide whether to apply. Loading the target early throws `MixinTargetAlreadyLoadedException` at PREPARE and kills startup. Detect with `classLoader.getResourceAsStream("path/To/Target.class")` instead.
- Prefer `@Inject(at = @At("HEAD"), cancellable = true, require = 0)` + `cir.setReturnValue(...)` over `@Overwrite`: a renamed method then no-ops instead of failing mixin application and breaking boot.
- Re-implement the target logic with **reflection only** (no symbolic reference to classes that may be missing), so no linkage error is possible and any failure degrades to a safe default. Never return `null` to a caller that immediately calls `.equals(...)` on the result.
- In `neoforge.mods.toml` declare the broken mod `type = "optional"`, `ordering = "AFTER"` so the compat mod is inert in packs that lack it.
- `"injectors": {"defaultRequire": 0}` keeps a future signature change non-fatal.
- **A collection holding a null element must be cleaned at ingress, not at one accessor.** Consumers of the same backing list do not share one accessor: `PotionContents.customEffects()` returns `Lists.transform(field, ...)` while `getAllEffects()` hands back the raw field when no base value is set, so a guard on the accessor alone leaves that path throwing. Hook the canonical constructor (`@ModifyVariable` on the record's list parameter, `argsOnly = true`) so every consumer *and* codec deserialisation sees the clean value, and keep a HEAD guard on the accessor as a second net. Preserve copy semantics that the replaced transform provided, and return the original list untouched when it has no nulls so sane callers see no behaviour change.

## Missing-symbol variant: add the removed method back

Sometimes nothing needs overriding — the addon calls a member the dependency *removed*. Then the fix is to merge that one member back, not to rewrite call sites.

1. **Enumerate the real missing surface with a javap diff, never from one stack frame.** One `NoSuchMethodError` proves one call site. Run `scripts/apidiff.py <javap> <dependency.jar> <addon.jar>` — it indexes the dependency (`javap -p -s`, batched, with a superclass/interface walk) and greps every `Methodref`/`Fieldref` in the addon's `javap -c -p` output, so an inherited member is not reported as missing. Trust `MISSING_METHODS`; treat `MISSING_FIELDS` as a lead only, because field descriptor text differs between javap builds — confirm each with `javap -p` and drop the ones the class visibly declares.
2. **Recover the old semantics from bytecode before writing anything.** `javap -p -c` the removed method in the *previous* dependency version, then `javap -c` the same logic in the new version to see where it went. A 1.21.1 mod-lane refactor very often moves the identical body onto a new data object (e.g. `AbilityData.isRankModifierUnlocked(String)` → `AbilityRankModifierData.isUnlocked()`); when the bytecode matches, delegation is provably behaviour-preserving and you write ~5 lines of real logic.
3. **Merge, don't shadow.** A plain method (no `@Unique`, no `@Shadow`) declared in a mixin class is merged into the target class — that is the mechanism for re-adding a removed member. `@Unique` will *not* work: it stays unique to the mixin and the caller still fails. `require = 0` / `defaultRequire: 0` keeps a future reshuffle non-fatal.
4. **Ship a boot-visible self-test.** In the `@Mod`, on `FMLLoadCompleteEvent`, do `targetClass.getDeclaredMethod(name, argTypes)` and assert the descriptor and `public`/return shape, and log one line (`PRESENT`/`MISSING`). That single line is the acceptance gate — it proves the merge landed on the transformed class, which is exactly what the crash lacked.
5. **Guard the collision.** Merging a method errors out at class load if a future dependency version re-adds it. Declare the dependency `ordering = "AFTER"` with a bounded `versionRange`, and state in the jar description and release notes when the jar must be deleted.
6. Keep the method body reflective and degrade to a safe default; set a permanent "unavailable" flag only for resolution failures (`NoSuchMethod`/`IllegalAccess`/`LinkageError`), never for a transient per-call exception, or one odd call silently disables the fix.

## Local testbed rules

- Build and boot the verification instance **on the operator's workstation**, not the production VPS (a 1.6 GB web VPS cannot host a NeoForge server and the owner requires local-only testing).
- Resolve the minimal mod set by modId from Modrinth, following `required` deps from each jar's `META-INF/neoforge.mods.toml`; jarinjar deps (Ars Nouveau → geckolib/curios, OctoLib → architectury) only surface as `Missing or unsupported mandatory dependencies` at boot, so expect one extra round-trip per missing lib.
- Flat world, `view-distance=4`, `-Xms512M -Xmx1400M` boots a 1.21.1 NeoForge test instance in ~1 GB and ~40 s, which makes a two-run A/B (probe jar with `"mixins": []` as the control, real jar as the fix) cheap. The probe shares the same classes, so the only difference is mixin application.
- On Windows, `javac -cp` separates entries with `;`, not `:` — a `:`-joined classpath silently compiles nothing and jars an empty tree.

## Verify on a real server (mandatory before publishing)

1. `--installServer`, then `eula=true`, minimal `server.properties` (`online-mode=false`, `view-distance=6`), `user_jvm_args.txt` with `-Xms1G -Xmx3G`.
2. Install the exact failing pair plus the compat jar. Confirm the broken mod's own dependency chain is satisfied or it fails for an unrelated reason.
3. **Reproduce first (control run):** start with `terminal(background=true, pty=true)`, poll the log for `Done (`, then stop with `process_manage(action="submit", data="stop")` — a bare newline via `write` is not delivered on Windows PTYs. Expect a crash report and a JVM still alive after `All dimensions are saved` (that is the hang).
4. **Fixed run:** same sequence + compat jar. Pass = no `crash-reports/` entry, zero occurrences of the original error, the target code path visibly continues (e.g. its own caught network error), and the process status becomes `exited`.
5. **Inert run:** remove the broken mod, confirm boot + clean stop with no mixin errors.

## Pitfalls

- Mods that gate on config can silently skip the buggy code: if a `Pack ID`/endpoint config is empty the code returns early and the crash never appears. Read the config and populate it before concluding "does not reproduce".
- Mods depending on `toni/lib/*` need TxniLib in the test instance.
- Windows keeps freshly written jars locked for a few seconds (Defender). Build to a new filename rather than `rm`/`os.replace` on the old one.
- Record sha256 of the exact delivered jar, and keep sources + run logs after deleting the multi-hundred-MB JDK/server.
- The compatibility level in the mixin config must match the JDK the jar is compiled with (`JAVA_21` for a 1.21.1/NeoForge 21.1 lane); a mismatch is reported as a mixin error at boot, not as a compile error.
- Keep the mod's own jar free of any compile-time dependency on either published mod: compile against stubs for the missing classes and against the installed server's `libraries/` jars for the platform APIs, so the shipped jar links only against NeoForge and the JDK.
