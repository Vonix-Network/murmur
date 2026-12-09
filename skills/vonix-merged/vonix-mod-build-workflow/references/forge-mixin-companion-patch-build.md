# Forge companion mixin patch: build, refmap, and boot gates

For a small server-side patch mod that mixins into vanilla or an existing pack. The examples below use the
Forge 1.20.1 / `47.x` lane; substitute the exact live loader, Java, and host versions for every other lane.
Companion-mod release rules still apply: `version-pinned-companion-patch-gates.md`.

## 1. Scaffold from the MDK, not from memory

```
https://maven.minecraftforge.net/net/minecraftforge/forge/<mc>-<forge>-mdk.zip
# e.g. 1.20.1-47.4.20 -> forge-1.20.1-47.4.20-mdk.zip
```

1.20.1 compiles on JDK 17 (`C:/Users/Pargon/.jdks/jdk-17.0.20.1+1` on this host). gradlew under git-bash still
needs the split: native `JAVA_HOME`, MSYS `PATH`.

```bash
export JAVA_HOME='C:/Users/Pargon/.jdks/jdk-17.0.20.1+1'
export PATH="/c/Users/Pargon/.jdks/jdk-17.0.20.1+1/bin:$PATH"
./gradlew clean build --no-daemon
```

## 2. Mixin wiring that actually produces a refmap

An `annotationProcessor 'org.spongepowered:mixin:0.8.5:processor'` alone is **not enough**: the compile
succeeds, the jar builds, and **no refmap is packaged**. In dev the mixin then applies fine (names are
already mapped) and in production it silently fails to resolve the target — the worst possible split.
For ForgeGradle 5, a raw `fg.deobf(files(<host-jar>))` dependency can compile while still leaving the
annotation processor without host mappings. Resolve the pinned host through a deobfuscation-capable
coordinate or local Maven publication, then assert the emitted refmap contains the target mapping.
Use the MixinGradle plugin *and* the processor:

```groovy
// settings.gradle -> pluginManagement.repositories
maven { url = 'https://repo.spongepowered.org/repository/maven-public/' }

// build.gradle plugins
id 'org.spongepowered.mixin' version '0.7.+'

mixin {
    add sourceSets.main, "<modid>.refmap.json"
    config "<modid>.mixins.json"
}
dependencies {
    compileOnly 'org.spongepowered:mixin:0.8.5'
    annotationProcessor 'org.spongepowered:mixin:0.8.5:processor'
}
jar {
    manifest { attributes(["MixinConfigs": "<modid>.mixins.json"]) }
}
```

## 3. Gate: the refmap is in the jar and maps to SRG

```bash
unzip -l build/libs/<jar> | grep -i refmap
unzip -p build/libs/<jar> <modid>.refmap.json
```

Expect `"<targetMethod>": "L<owner>;m_XXXXXX_(<desc>)"`. Constructors are not remapped, so a
`<init>` injection needs no refmap entry — only the named method does.

## 4. Gate: a real dedicated-server boot

`./gradlew runServer` (create `run/eula.txt` with `eula=true` and a flat `run/server.properties`) is
the cheapest runtime proof when its co-mod stack is healthy. Run it under the supported Java version,
then grep:

- `Mixing <Mixin> from <modid>.mixins.json into <target class>` — applied, zero patch errors
- the mod's own one-time proof line (see §6)
- `Done (Ns)!` — server reached full startup with the mod loaded
- no `InvalidInjectionException` / `InvalidMixinException` / dependency failure

If the Gradle dev server dies in a co-mod plugin/config before the target can load, do not patch the
co-mod JAR or call the patch unverified. Install a disposable server with the exact Forge installer,
loader version, live host JAR, and live runtime dependencies; run the generated `run.sh` with an explicit
supported Java path and use that as the production-shaped boot gate.

A dev-only `WARN: Reference map '<modid>.refmap.json' ... could not be read` is expected and benign —
dev names are unmapped. Do not "fix" it.

## 5. Force a lazy target and prove the effect path

A server can reach `Done` without ever loading a lazily registered effect or target class. In a
disposable server, use a controlled command or fixture to force the target path: for an effect patch,
force-load the fixture chunk (or place it in a known loaded spawn area), summon a harmless
`LivingEntity`, read back its position, apply the target effect, and read back its active effects through
the server console/RCON. If the position readback or effect response says `No entity was found`, fail the
probe; do not treat the requested selector or echoed command text as proof. Require a positive effect
response and a separate state readback, then run with temporary Mixin debug/export flags when needed and
retain the output or exported transformed class as evidence. For multiple repaired branches, use
separate fixtures and report an unexercised branch as `UNPROVEN`; never infer target behavior from a
clean boot or a Mixin-application line alone. If the target cannot be exercised safely through commands,
build a disposable probe fixture.

When launching through `server | tee &`, put the server in its own process group (for example with
`setsid`) and terminate the whole group after the gate. Killing only the pipeline's `$!` can leave the
Java server alive with `session.lock`, making the next run fail for lifecycle state rather than code.

## 6. Make the patch prove its own effect

Application is not effect. Have the patch log once at install with the concrete outcome, e.g.
`repository replaced with soft-value cache (com.google.common.cache.LocalCache)`. That line proves the
state change happened instead of leaving you to infer it from `Mixing ...`.

**An install line is still not proof of suppression for a log filter.** `installed log filter with N
pattern(s)` only proves the filter object was created; the events keep flowing. Gate suppression by
absence, with a probe: emit one line at install that *matches* the configured pattern through the
spammy logger (`[LPP-SELFTEST] <pattern> probe`), then require that string to appear **zero** times in
the boot log. Absence is the only cheap positive evidence.

### log4j2: where a filter actually has to go

`LoggerContext.addFilter(...)` forwards to the **Configuration**, whose filters apply to configuration
logging events, not to `LogEvent`s — it is silently useless for spam and looks successful. Log events
are filtered by `LoggerConfig` filters and by appender filters, so install on both:

```java
LoggerConfig root = ctx.getConfiguration().getRootLogger();
root.addFilter(filter);                                  // catches loggers with no config of their own
for (Appender a : ctx.getConfiguration().getAppenders().values())
    if (a instanceof org.apache.logging.log4j.core.filter.Filterable f) f.addFilter(filter);
ctx.updateLoggers();
```

`Appender` itself has no `addFilter` — only `Filterable` implementations do, so the `instanceof` cast
is required or the build fails to resolve the symbol.

### A flat-world `runServer` cannot gate a spam filter

If the spam source is a pack mod, the dev server never ticks it, so the only observable is your own
install line. State that limit when reporting the gate and confirm suppression on the real pack's
next boot (count matching lines after the install timestamp; expect zero).

## 7. Redirecting a legacy player-only call safely

When a host method obtains a nullable/general `LivingEntity` and immediately casts it to `Player`,
redirect the getter before the cast so a non-player source becomes a safe `null` cast rather than a
`ClassCastException`. Intercept the subsequent player-only helper as well: delegate real players to the
original helper, define an explicit policy for non-player sources, and reject the absent-source case
before the helper dereferences it. Carry the getter classification only for the duration of the host
method (clear it at entry and normal return); a thread-local is appropriate when the host passes the
value through a local variable and no argument is available at the second call site. Preserve the
host's original behavior for valid player inputs and test both null and non-player paths.

## 8. Ships-as-server-mod checkpoints

- `displayTest="IGNORE_SERVER_VERSION"` in `mods.toml`; without it a server-only mod shows clients a
  red X on the multiplayer screen.
- Every patch individually switchable in its own config, defaulted on, so a bad interaction is
  isolated by editing a toml instead of pulling the jar.
- Bump the mod version when behaviour changes (`1.0.0` -> `1.1.0`) and keep `artifacts/<jar>` plus the
  boot log as the gate evidence.

## Pitfalls

- **The MDK `mods.toml` ships `${...}` placeholders, which are not valid TOML.** A file-write tool with
  TOML validation refuses to save it, and a `patch` edit on it fails the same way. Write the file with
  resolved literal values (`modId="..."`, `version="1.1.0"`, `loaderVersion="[47,)"`), which also makes
  Gradle's `processResources` expansion a no-op instead of a second source of truth.
- Do not template `version` twice (gradle.properties *and* mods.toml) — pick one. A jar whose manifest
  says 1.0.0 and `mods.toml` says 1.1.0 fails the "which build is this" question at the worst moment.
- Check the pack's own mixin toggles before writing gating machinery. A one-line existing config key
  (e.g. ModernFix `mixin.perf.dynamic_structure_manager`) often removes the overlap a conditional
  mixin plugin would otherwise be written to solve.
- Delete `run/world`, `run/logs`, and the intermediate `build*.log` files after the gate; keep one
  `artifacts/smoke-test-*.log` as the evidence trail.
- Never treat a host-mod recipe/data error as a patch error without separating it in the report; a
  production-shaped smoke stack may expose unrelated missing optional dependencies, while the patch
  acceptance question is whether its own mixin/dependency gates pass.
