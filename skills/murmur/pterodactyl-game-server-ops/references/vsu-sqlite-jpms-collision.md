# VSU sqlite-jdbc JPMS Collision — Failure Mode + Fix

## Symptom

Adding `vonix_server_utilities` < 1.5.1 to a server that also has `vonixguardian` (any version) or any other mod that **properly JIJ-bundles `sqlite-jdbc`** triggers a fatal JVM crash at module-graph resolution. The crash happens BEFORE Forge's mod-load lifecycle starts — there is no `crash-report` file written.

**Exact stderr line (caught Architect's Exodus 2026-06-30 boot, server 9d78d4e1):**

```
Exception in thread "main" java.lang.module.ResolutionException:
  Modules org.xerial.sqlitejdbc and vonix_server_utilities
  export package org.sqlite.jdbc4 to module ftbranks
```

The third module name varies — whichever mod first reflects on `org.sqlite.jdbc4` at boot is named in the error. `ftbranks` is the canonical victim because FTB Ranks queries permissions via JDBC during bootstrap; other JDBC-touching mods can take its place in the message.

## Why this happens

Java Platform Module System (JPMS, introduced in Java 9, enforced strictly by Forge 1.18+) requires that for any given exported package, **exactly one module on the boot module path may export it to a given consumer**. When TWO modules both export `org.sqlite.jdbc4` to a third, the JPMS resolver refuses to build the module graph and the JVM exits.

The two ways a mod can ship sqlite-jdbc:

1. **Proper JIJ (Jar-in-Jar):** `META-INF/jarjar/sqlite-jdbc-X.Y.Z.jar` — Forge's `JarJarSelector` sees the inner jar, treats it as a normal module declaration, and **deduplicates** when multiple mods JIJ the same version. The JIJ metadata at `META-INF/jarjar/metadata.json` carries the resolution hints.
2. **Shaded into jar root:** `org/sqlite/**` directly + `META-INF/services/java.sql.Driver` + the version-marker `sqlite-jdbc.properties`. This makes the parent mod jar itself an exporter of `org.sqlite.jdbc4` via JPMS auto-module derivation.

VG 1.0.3 uses path (1). VSU < 1.5.1 (specifically `RELEASE-1.2.0/`, the snapshot that bit us on 2026-06-30) uses path (2). When both are on the modpath, JPMS sees `org.xerial.sqlitejdbc` (from VG's JIJ) AND `vonix_server_utilities` (from its own shaded contents) as competing exporters → ResolutionException.

The fix in VSU 1.5.1 (HEAD commit `4a570d7 fix(forge,neoforge): JarInJar sqlite-jdbc + explicit slf4j shade (v1.5.1)`) is to switch sqlite-jdbc from `implementation` (which triggers shadowJar relocation into jar root) to `runtimeOnly` JIJ via Architectury Loom's `forgeRuntimeLibrary` configuration. After 1.5.1, BOTH VG and VSU JIJ the same `sqlite-jdbc-3.46.1.0.jar` → Forge dedupes → single module on the graph → clean boot.

## Pre-injection audit (always run)

Before adding ANY VSU jar to a mod set, verify sqlite location:

```bash
J=vonix_server_utilities-forge-X.Y.Z.jar
unzip -l "$J" | grep -E 'sqlite|jarjar' | head -10
```

**WANT (1.5.1+):**
```
14123618  2026-06-29 23:54   META-INF/jarjar/sqlite-jdbc-3.46.1.0.jar
     268  2026-06-29 23:54   META-INF/jarjar/metadata.json
```

**REJECT (pre-1.5.1):**
```
        0  1980-01-01 00:00   org/sqlite/
     2973  1980-01-01 00:00   org/sqlite/JDBC.class
     3782  1980-01-01 00:00   org/sqlite/jdbc4/JDBC4Connection.class
... (hundreds of org/sqlite/** entries + native libs)
     15  1980-01-01 00:00   META-INF/services/java.sql.Driver
```

If you see the second pattern, **do not deploy**. Rebuild VSU from HEAD:

```bash
cd /root/DEV/Vonix-Server-Utilities-Architechtury/vonix_server_utils-<MCVER>-fabric-forge-template
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64 PATH=$JAVA_HOME/bin:$PATH
git log --oneline -3   # confirm HEAD includes the JIJ fix
./gradlew --no-daemon :forge:build
# Output: forge/build/libs/vonix_server_utilities-forge-<HEAD_VERSION>.jar
```

The output jar will pass the audit above.

## Surgical workaround (only when you can't rebuild)

If you absolutely cannot rebuild VSU from source (e.g. lost the dev tree, no internet), you can strip the shaded sqlite from a 1.2.0 jar manually:

```bash
cp vonix_server_utilities-forge-mc1.20.1-1.2.0.jar /tmp/vsu-orig.jar
mkdir -p /tmp/vsu-work && cd /tmp/vsu-work
unzip -q /tmp/vsu-orig.jar -d .
rm -rf org/sqlite \
       META-INF/native-image \
       META-INF/versions/9/org/sqlite \
       META-INF/services/java.sql.Driver \
       sqlite-jdbc.properties
zip -q -r -X /tmp/vsu-stripped.jar META-INF/MANIFEST.MF
zip -q -r -X /tmp/vsu-stripped.jar . -x META-INF/MANIFEST.MF
# Verify
unzip -l /tmp/vsu-stripped.jar | grep -iE 'sqlite|java.sql.Driver'
# Should be empty
unzip -p /tmp/vsu-stripped.jar META-INF/mods.toml | head -5
# Should still show vonix_server_utilities + version
```

This produces a ~193KB jar (vs the 13.7MB original) that finds sqlite-jdbc at runtime via VG's JIJ. **This was the bridge fix used on Architects 2026-06-30 before deciding to just rebuild from HEAD.** Building from HEAD is strictly preferred — the stripped jar is undocumented from VG's perspective and only works while VG is on the same modpath.

## Verification it landed

After deploying the corrected VSU, watch boot.log for:

```
[modloading-worker-0/INFO] [STDERR/]: [network.vonix.serverutilities.shadow.slf4j.helpers.Util:report:128]: SLF4J: Failed to load class "org.slf4j.impl.StaticLoggerBinder".
[modloading-worker-0/INFO] [STDERR/]: [network.vonix.serverutilities.shadow.slf4j.helpers.Util:report:128]: SLF4J: Defaulting to no-operation (NOP) logger implementation
```

The SLF4J NOP warnings are EXPECTED on 1.5.1+ — VSU shades its own slf4j-api but the binder is delegated to Forge's log4j-slf4j2-impl which doesn't satisfy slf4j-1.x's `StaticLoggerBinder` ABI. The "NOP logger" path is a fallback for VSU's internal logging; the actual log lines still appear because Forge intercepts them via the parent classloader. This is fine; do not waste cycles chasing.

Then later in boot you should see VSU classes loading without ResolutionException, plus FTB Ranks bootstrap:

```
[Server thread/INFO] [FTB Ranks/]: Loaded 6 ranks
```

If FTB Ranks loads ranks without error and the JVM has not exited, the sqlite collision is resolved.

## Related sources

- VSU repo: `https://github.com/Vonix-Network/Vonix-Server-Utilities-Architechtury` (note: "Architechtury" typo in repo name is intentional/permanent — that's the actual slug)
- Fix commit: `4a570d7 fix(forge,neoforge): JarInJar sqlite-jdbc + explicit slf4j shade (v1.5.1)`
- VG sqlite JIJ source: VG ships `META-INF/jarjar/sqlite-jdbc-3.46.1.0.jar` for `network.vonix.guardian.core.Guardian` storage backend
- JPMS background: Forge 1.18+ enforces module graph via `cpw.mods.modlauncher` + `cpw.mods.securejarhandler` — these are what surface the ResolutionException

## When the same class of bug will recur

ANY mod-on-mod combo where BOTH ship sqlite-jdbc, jna, kotlin-stdlib, slf4j, or any other commonly-shaded library and one uses shadow while the other uses JIJ. The Vonix mod ecosystem has been migrated to JIJ in 2026-06 (`forge-mod-maintenance-fork` skill's Vonix audit). Third-party mods may still shade — when the next ResolutionException surfaces on a different package, the same audit pattern applies:

```bash
# Find which mods export the conflicting package
for j in mods/*.jar; do
  if unzip -l "$j" 2>/dev/null | grep -qE '<conflicting-package-path>'; then
    echo "$j"
    unzip -l "$j" 2>/dev/null | grep -E '<conflicting-package-path>|jarjar' | head
  fi
done
```

Then rebuild or strip the shaded one, keep the JIJ one. The general rule: **JIJ wins over shading for shared libraries.**

## Second confirmed instance — DragonGuard 1.0.0 on forge-1.18.2 (Isle of Berk, 2026-06-30)

VG v1.1.0 deploy to **Isle of Berk** (`a0b7f085`, forge-1.18.2) blew up with the same family of error:

```
Exception in thread "main" java.lang.module.ResolutionException:
  Modules org.xerial.sqlitejdbc and dragonguard
  export package org.sqlite.jdbc3 to module vonixguardian
```

Note the package is `org.sqlite.jdbc3` (Forge 1.18.2 / Java 17 path), versus VSU's `org.sqlite.jdbc4` (Forge 1.20.1+). Same root cause, different exported package name based on JDBC compat layer.

### What DragonGuard 1.0.0 actually ships

```bash
unzip -l dragonguard-forge-1.18.2-1.0.0.jar | grep -E 'sqlite|jarjar' | head
# Output:
#   84  META-INF/native-image/org.xerial/sqlite-jdbc/native-image.properties
# 245   META-INF/versions/9/org/sqlite/nativeimage/SqliteJdbcFeature$1.class
# ...
#   0   org/sqlite/
# 1242  org/sqlite/BusyHandler.class
# 1439  org/sqlite/Collation.class
# (...hundreds of org/sqlite/** entries)
```

Unrelocated `org/sqlite/*` at jar root. JPMS sees it as a second exporter of `org.sqlite.jdbc3`.

### The pitfall: build.gradle comment that lies

DragonGuard 1.0.0's `mc-1.18.2/forge/build.gradle` contains:

```groovy
// org.sqlite is shaded-with-relocate here because Forge 1.18.2 is NOT JPMS-strict
// (Java 17 is opt-in JPMS); shaded JNI symbols are looked up via the
// relocated-package path...
shaded libs.sqlite.jdbc
```

The comment claims sqlite-jdbc is relocated. **It isn't.** The `shadowJar` config is missing the `relocate 'org.sqlite', '<vendor>.sqlite'` directive, so shadowJar just merges classes unmodified. The jar contents prove it: raw `org/sqlite/*` at root.

**Rule for any "shaded-with-relocate" claim in build.gradle:** verify it by inspecting the OUTPUT jar, not by reading the build script. If `unzip -l <jar> | grep '^.*org/sqlite/'` shows hits at the package root (not under a vendor prefix), the relocation didn't happen regardless of what the gradle file says. Comments lie; bytecode doesn't.

### Fix recipe for DragonGuard (mirrors VSU 1.5.1 approach)

Two options, in preference order:

1. **JIJ migration** (preferred — matches VG and VSU 1.5.1+): switch `shaded libs.sqlite.jdbc` → `jarJar libs.sqlite.jdbc` in `mc-1.18.2/forge/build.gradle`, drop the shadow-relocate dance. Both VG and DG then JIJ the same `sqlite-jdbc-3.46.1.0.jar`, Forge dedupes, single module on the graph.
2. **Working relocation** (only if you must keep shadow): add to the `shadowJar` block:
   ```groovy
   relocate 'org.sqlite', 'network.vonix.dragonguard.shadow.sqlite'
   relocate 'META-INF/services/java.sql.Driver', 'META-INF/services/network.vonix.dragonguard.shadow.sqlite.Driver'  // probably won't work cleanly — services lookup is a separate dance
   ```
   This is fragile because sqlite-jdbc loads native libs via JNI path lookup against `org.sqlite.SQLiteJDBCLoader.classloader.getResource("/org/sqlite/native/...")`. After relocation, the JNI loader looks for `/network/vonix/dragonguard/shadow/sqlite/native/...` which the jar may or may not contain. Test the boot; if SQLite throws `UnsatisfiedLinkError` post-relocation, fall back to option 1.

### Deploy gate

Until DragonGuard 1.0.1 ships with one of the fixes above, **VG v1.1.0 cannot be deployed to Isle of Berk** — JVM-fatal at module-graph resolution before any mod loads. VG-only boot on Forge 1.18.2 is clean (`Done (8.523s)`); the conflict is purely the DG-VG combination.

Same pre-injection audit pattern as VSU applies — before adding any DG jar (or accepting a new DG release) to a server that has VG installed, run `unzip -l <dg.jar> | grep -E '^.*org/sqlite/'` and refuse to deploy if hits land at jar root.
