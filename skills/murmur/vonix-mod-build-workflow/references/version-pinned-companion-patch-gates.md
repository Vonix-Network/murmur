# Version-pinned companion patch mods — pre-build and boot gates

A *companion patch* mod mixin-redirects or isolates a defect in another mod (the
**host mod**) and declares a narrow dependency range on it. This class of mod fails
in a way that compile-green and unit tests cannot catch: the range is satisfied at
build time against the version you read from source, but violated at runtime against
the version actually installed on the server.

## The failure signature (recognize it instantly)

NeoForge/Forge aborts FML at startup with the whole server failing to boot — no
world load, no crash report (it dies *before* the game starts):

```
[main/ERROR] [net.neoforged.fml.loading.ModSorter/LOADING]: Missing or unsupported mandatory dependencies:
	Mod ID: '<hostmod>', Requested by: '<patchmod>',
	Expected range: '[6.2.1,6.2.2)', Actual version: '6.2.2'
[main/ERROR] [net.neoforged.fml.startup.Entrypoint/]: Failed to start FML:
	net.neoforged.fml.ModLoadingException: Loading errors encountered
```

Two things to read correctly here:

- The log prints `Found N mod requirements (M mandatory)` and then
  `Found 1 mod requirements missing`. **The sort aborts on the FIRST missing
  dependency it reports** — the logged error is the whole story for that run, and it
  does not tell you whether any *other* mod in the set also has an unsatisfied range.
  After fixing one, expect to possibly find the next.
- The `CancellationException` / "error occurred scanning file jar(...)" lines that
  flood the tail afterwards are **downstream noise from the loader tearing itself
  down**, not additional faults. Never report them as separate problems.

A narrow range written as `[6.2.1,6.2.2)` excludes `6.2.2` — an upper bound with an
exclusive `)` is the top cause of this class of bug, because the pack upstream-bumped
one patch version past the pin.

## Pre-build gate: resolve the host mod's LIVE version first

Before building the patch, prove which host-mod version is actually deployed. Ranked
by authority:

1. **The target server's boot log** — the resolved-mod block lists every loaded mod
   with its exact version (`YUNG's Cave Biomes 26.1.2-NeoForge-4.1.1 (yungscavebiomes)`).
   This is game-attested.
2. **`files/list?directory=%2Fmods`** — the jar filenames on disk. Cheap, and usually
   version-bearing, but a filename is a claim by whoever named the file.
3. **Not** the pack changelog, the version string the owner states, or the dependency
   range in your own repo. All three are history, not state.

Check the range *before* building and state which tier proved it. If the live version
sits outside the declared range, that is the finding — report it before spending a
build cycle.

## Sequence when the range is wrong

1. **Do not simply widen the range.** Widening makes the dependency resolve; it does
   not make the mixin apply. The patch exists because it targets a specific method/
   call site in the host mod, and the newer host version may have refactored or removed
   it. With `defaultRequire: 1`, a mixin that cannot find its target is a HARD crash —
   so an unverified widen can convert a clean dependency reject into a worse,
   later-stage failure.
2. **Confirm the target still exists in the new host version** before or alongside the
   widen — extract the class from the host jar and confirm the target method and
   descriptor are still present (see the `javap` probe in
   `release-cut-and-jar-fix-verification.md` §3 — it works against any mod jar).
   `javap -p -c <extracted-class>` is the fast, authoritative check; it prints the
   method signature and every `invokevirtual` with the target descriptor. A
   constant-pool string scan is not a substitute — it finds the *name* `hasPermission`
   without proving the INVOKE site and descriptor the mixin `@At` matches on.
   When the target survives unchanged, **probe every version you intend the range to
   cover, not just the one you are running.** Downloading the adjacent releases and
   diffing the injection offset is what justifies a wide range over a re-pin to the
   single live version, and it is cheap: same class, same grep.
3. **Prefer a range that covers the whole compatible line over a pin to one patch
   version** once the target is proven stable across that line. A pin to the exact
   live version re-breaks on the pack's next upstream bump, which is precisely how
   this class of failure recurs; a range ending at the next major/minor closes it.
   State the probed versions in the release notes as the coverage evidence.
3. **Ask whether the patch is still needed at all.** If upstream fixed the defect in
   the version the pack now runs, the correct move is to DROP the patch jar, not to
   widen it. A patch whose reason-for-being is gone is pure boot risk. Raise this
   explicitly rather than assuming the patch must keep shipping.
4. **Re-cut with a version bump** so the artifact is distinguishable from the failing
   one — the old jar is already in people's hands.
5. **Gate the fix on a real boot, not on the build.** Compile-green + unit tests green
   prove compilation and injector wiring only. The acceptance gate is the server
   reaching `running` with the patch jar loaded and no dependency/mixin error in the
   boot log.
## Standing rule

A companion patch is a *runtime* artifact keyed to a *runtime* version. Never treat
"the range in my repo says it matches" as evidence that it matches the pack. The
server's own boot log is the only authority on which version is loaded, and the only
gate that proves the patch works is a boot that reaches `done`.

## Building a Java-25 lane: provision the JDK, do not fight the toolchain resolver

A NeoForge 26.1 / Java 25 lane pins `toolchain.languageVersion = JavaLanguageVersion.of(25)`
and emits classfile major **69**. The build needs a real JDK 25 — a JDK 17 `JAVA_HOME`
cannot compile it even though Gradle itself starts fine.

- **`foojay-resolver-convention` 0.8.0 is incompatible with a Gradle 9.2 wrapper.**
  Toolchain auto-provisioning dies at configuration time with
  `java.lang.NoSuchFieldError: IBM_SEMERU` from
  `org.gradle.toolchains.foojay.DistributionsKt.<clinit>`, before any task runs.
  Lowering the JDK or editing the plugin version are both dead ends — the resolver
  simply cannot fetch a JDK here.
- **Fix by installing the JDK yourself and pointing `JAVA_HOME` at it.** A user-local
  Temurin tarball needs no root and is the fastest unblock:

  ```bash
  # resolve the exact asset + checksum from the Adoptium API, then verify before extracting
  curl -s "https://api.adoptium.net/v3/assets/latest/25/hotspot?architecture=x64&image_type=jdk&os=linux&vendor=eclipse" \
    -o jdk25.json
  curl -sL "<package.link>" -o jdk25.tar.gz
  echo "<package.checksum>  jdk25.tar.gz" | sha256sum -c -
  mkdir -p ~/jdks && tar -xzf jdk25.tar.gz -C ~/jdks
  export JAVA_HOME=~/jdks/jdk-25.0.4.1+1 && export PATH=$JAVA_HOME/bin:$PATH
  ```

  Verify with `java -version` (must report 25) before invoking `./gradlew`. Keep the
  JDK outside the repo so a `clean` never removes it, and record the pinned path —
  every later build of that lane needs the same `JAVA_HOME`.
- **Verify the artifact really is Java 25.** Check the classfile major version inside
  the built jar, not just that the build passed — `struct.unpack(">H", data[6:8])[0]`
  on a class read out of the jar must be `69`. A jar that silently compiled at a lower
  target loads on a modern JDK but is not what the lane declares.

