# NeoForge 26.1.2.93 server-only compatibility patching

## Candidate architecture

For a Minecraft `26.1.2` / NeoForge `26.1.2.93` candidate, inspect the active ModDevGradle root, not an older Architectury/Loom sibling. The verified candidate shape used:

- Java 25 toolchain;
- ModDevGradle `2.0.140`;
- root `build.gradle` with `id "net.neoforged.moddev"`;
- `neoForge { version = neoforge_version }`;
- `neoForge.runs.server { server(); gameDirectory = ... }`;
- `neoForge.mods.<id> { sourceSet sourceSets.main }`;
- `META-INF/neoforge.mods.toml` registering the mod and its Mixin config.

Do not mix the target root with a sibling `neoforge/` subproject that still contains Architectury/Loom and 1.21.1-era dependencies.

## Mechanism selection

Use the smallest supported mechanism:

1. ordinary NeoForge game-bus event/hook;
2. access transformer for visibility-only changes;
3. server/common Mixin for a precise method interception;
4. raw loader/bytecode transformation only if the supported mechanisms cannot express the fix.

The cached NeoForge 26.1.2.93 runtime includes Sponge Mixin `0.17.3+mixin.0.8.7`, MixinExtras `0.5.4`, and access-transformer infrastructure. NeoForge’s own `neoforge.mixins.json` uses Mixin 0.8 format with `minVersion: 0.8` and `injectors.defaultRequire`.

For a server-only Mixin:

- register the JSON in `META-INF/neoforge.mods.toml` via `[[mixins]] config = "..."`;
- keep the JSON `client` array empty;
- list the server/common target in `mixins`, not `client`;
- use `compatibilityLevel: JAVA_25` for this cell;
- verify the exact mapped target class, method descriptor, and injection point against the 26.1.2.93 artifact;
- avoid client-only imports, renderers, screens, keybinds, client dependencies, and new network/registry contracts.

The candidate reviewed had the Mixin resource registered but both arrays empty, and no project access-transformer or custom transformation service. `validateAccessTransformers = true` was enabled in the active root build, but an AT still requires confirming the generated ModDevGradle path/convention before adding one.

## Server-only proof obligations

A metadata `side = "BOTH"` declaration does not itself prove client compatibility. Prove that the candidate:

- initializes only server/common classes on a dedicated server;
- adds no client-only class loading path;
- adds no registry, payload, or protocol contract requiring clients to install it;
- coexists with e4mc and the exact Better MC pack;
- allows an unmodified client to join.

If the defect is not reproduced or the target method is unknown, produce a diagnostic-only candidate first rather than guessing a broad behavioral override or blanket cancellation.

## Verification sequence

Run fresh gates from the exact candidate tree:

```bash
<exact-gradle> --no-daemon --offline clean compileJava jar
unzip -l build/libs/*.jar
<exact-gradle> --no-daemon --offline runServer
```

Inspect the jar for metadata, intended Mixin/AT resources, target classes, and absence of client-only or upstream jars. Inspect dedicated-server logs for successful Mixin application, no `MixinApplyError`, `InvalidInjectionException`, `ClassNotFoundException`, or linkage error, and a normal `Done` startup. Use the exact pack/mod/config stack for the final A/B reproduction and e4mc handshake test. A historical porting note, compile result, or dev boot proves only that particular gate—not behavioral repair or client compatibility.

NeoForge 26.1.2.93’s generated run metadata exposes `compileJava`, `jar`, `runServer`, `prepareServerRun`, `test`, `check`, and a `gameTestServer` launch. Use `RegisterGameTestsEvent` only when the compatibility behavior is deterministic and expressible as a server GameTest.

## Candidate hygiene

Record the repository HEAD and before/after `git status --short --branch`. If the target directory is wholly untracked, report that candidate-boundary limitation; do not normalize, delete, or overwrite unrelated work during inspection. Do not claim a build or runtime test that was not actually executed.
