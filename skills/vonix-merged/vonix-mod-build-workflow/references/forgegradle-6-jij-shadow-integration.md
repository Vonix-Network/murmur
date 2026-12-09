# ForgeGradle 6 JarInJar + Shadow integration on MC 1.18.x–1.20.x

How to make `jarJar(...)` (FG6) and the `com.gradleup.shadow` Shadow plugin
coexist on a single Forge cell so the final mod jar contains:

- The shaded pure-Java libs (Jackson, Typesafe Config, etc.) relocated under
  `network.vonix.<modid>.shadow.<lib>`.
- The driver/JNI libs as nested `META-INF/jarjar/<artifact>.jar` entries the
  Forge loader extracts and dedups across mods.

This is the canonical Vonix mod packaging pattern. VonixGuardian v1.1.1+ and
DragonGuard v1.0.1 both use this exact shape.

## The trap: `jarJar { ... }` is an extension DSL, not the task

On FG6 (ForgeGradle 6.x, MC 1.18.x – 1.20.x, Gradle 8.x) writing this:

```groovy
jarJar {
    archiveClassifier = 'jarjar'
}
```

fails at configuration time with:

```
Could not set unknown property 'archiveClassifier' for extension 'jarJar'
of type net.minecraftforge.gradle.userdev.jarjar.JarJarProjectExtension.
```

The `jarJar { }` block is the **JarJarProjectExtension** that declares the
dependencies (e.g. `jarJar(group: '...', name: '...', version: '...')`). It
is NOT the task. You configure the TASK separately:

```groovy
tasks.named('jarJar').configure {
    archiveClassifier = 'jarjar'
}
```

This is mandatory because Shadow's `shadowJar` task writes to
`build/libs/<base>-<version>.jar` with `archiveClassifier = ''`, and
ForgeGradle's `jarJar` task ALSO writes to `build/libs/<base>-<version>.jar`
by default. Without a distinct classifier they overwrite each other (the
last task to run wins) and the doLast merge step silently embeds nothing —
the jarjar source file IS the shadow output file, the entries dedupe to
themselves, nothing new gets added.

DragonGuard v1.0.1 burned one build cycle on exactly this before realising
the issue. After classifier fix the merge log changed from:

```
Embedded jarJar entries from dragonguard-forge-1.18.2-1.0.1.jar
                       into dragonguard-forge-1.18.2-1.0.1.jar
```

to:

```
Embedded jarJar entries from dragonguard-forge-1.18.2-1.0.1-jarjar.jar
                       into dragonguard-forge-1.18.2-1.0.1.jar
```

The first message looks like a success but the resulting jar has zero
`META-INF/jarjar/*.jar` entries. Always verify post-build that the source
filename and target filename are *different*.

## Canonical snippet (drop in to any Forge cell)

```groovy
// Inside the dependencies block:
dependencies {
    // ...
    jarJar(group: 'org.xerial', name: 'sqlite-jdbc',
           version: "[${libs.versions.sqlite.jdbc.get()},)") {
        jarJar.pin(it, libs.versions.sqlite.jdbc.get())
    }
    // Add more JIJ entries here for mysql-connector-j, postgresql, etc.
}

// Distinct classifier so jarJar's output doesn't collide with shadowJar's.
tasks.named('jarJar').configure {
    archiveClassifier = 'jarjar'
}

shadowJar {
    archiveClassifier = ''
    configurations = [project.configurations.shaded]

    // Relocate pure-Java libs. Do NOT relocate JIJ'd libs (org.sqlite,
    // com.mysql, org.postgresql).
    relocate 'com.typesafe.config',   'network.vonix.<modid>.shadow.config'
    relocate 'com.fasterxml.jackson', 'network.vonix.<modid>.shadow.jackson'

    mergeServiceFiles()
    minimize {
        exclude(dependency('com.typesafe:config:.*'))
        exclude(dependency('com.fasterxml.jackson.*:.*:.*'))
    }

    exclude 'META-INF/maven/**'
    exclude 'META-INF/*.SF'
    exclude 'META-INF/*.DSA'
    exclude 'META-INF/*.RSA'
    exclude 'org/slf4j/**'
    exclude 'META-INF/services/org.slf4j.*'

    // Defence-in-depth: keep stray sqlite/mysql/postgres classes out of the
    // outer jar even if a transitive walk surprises Shadow. JIJ is the only
    // legal source for these.
    exclude 'org/sqlite/**'
    exclude 'META-INF/services/java.sql.Driver'
    exclude 'META-INF/native-image/org.xerial/**'
    exclude 'META-INF/versions/9/org/sqlite/**'
}

// Merge ForgeGradle's jarJar output (META-INF/jarjar/<artifact>.jar +
// metadata.json) into the shadow jar AFTER shadowJar runs.
tasks.named('shadowJar').configure {
    dependsOn 'jarJar', 'reobfJarJar'
    doLast {
        def jarjarTask = tasks.named('jarJar').get()
        def jarjarSource = jarjarTask.archiveFile.get().asFile
        if (!jarjarSource.exists()) {
            logger.warn "jarJar source not found at ${jarjarSource}; skipping nest-merge"
            return
        }
        def shadow = archiveFile.get().asFile
        def tmp = new File(shadow.parentFile, shadow.name + '.merging')
        new java.util.zip.ZipOutputStream(new FileOutputStream(tmp)).withCloseable { out ->
            def seen = new HashSet<String>()
            new java.util.zip.ZipFile(shadow).withCloseable { z ->
                z.entries().each { e ->
                    if (seen.add(e.name)) {
                        out.putNextEntry(new java.util.zip.ZipEntry(e.name))
                        z.getInputStream(e).transferTo(out)
                        out.closeEntry()
                    }
                }
            }
            new java.util.zip.ZipFile(jarjarSource).withCloseable { z ->
                z.entries().each { e ->
                    if (e.name.startsWith('META-INF/jarjar/') && seen.add(e.name)) {
                        out.putNextEntry(new java.util.zip.ZipEntry(e.name))
                        z.getInputStream(e).transferTo(out)
                        out.closeEntry()
                    }
                }
            }
        }
        java.nio.file.Files.move(tmp.toPath(), shadow.toPath(),
                java.nio.file.StandardCopyOption.REPLACE_EXISTING)
        logger.lifecycle "Embedded jarJar entries from ${jarjarSource.name} into ${shadow.name}"
    }
}
```

## Post-build verification (mandatory)

```bash
JAR=mc-<ver>/<loader>/build/libs/<modid>-<loader>-<ver>-<modver>.jar

# 1. JIJ entries are present
unzip -l "$JAR" | grep "META-INF/jarjar/"
# Expected: at least metadata.json + one nested .jar per JIJ'd dep

# 2. Flat driver classes are NOT in the root
unzip -l "$JAR" | grep -c -E "^.*[0-9] +org/sqlite/"
unzip -l "$JAR" | grep -c -E "^.*[0-9] +com/mysql/"
unzip -l "$JAR" | grep -c -E "^.*[0-9] +org/postgresql/"
# Expected: all zero for Forge/NeoForge (Fabric is different — see below)

# 3. metadata.json lists each JIJ'd artifact
unzip -p "$JAR" META-INF/jarjar/metadata.json | python3 -m json.tool
# Expected: one entry per jarJar(...) declaration

# 4. The merge step picked up a DIFFERENT file from the shadow output
# (look in the build log for "Embedded jarJar entries from X into Y")
grep "Embedded jarJar entries from" /tmp/<modid>-build.log
# Expected: X != Y (the -jarjar classifier did its job)
```

## What this DOES NOT cover

- **Fabric cells**: Fabric has no `jarJar` mechanism. Drivers go via
  `shaded libs.X` + `minimize { exclude(dependency('group:artifact:.*')) }`.
  Driver classes are loaded reflectively by `DriverManager`, so Shadow's
  class-graph minimizer can't see references and would strip them without
  the explicit exclude. Native libs (sqlite-jdbc) stay UNRELOCATED — JNI
  symbols are baked against `org.sqlite.core.NativeDB`.
- **NeoForge 1.21.x**: same idea, different DSL shape:
  `jarJar(libs.X) { version { strictly libs.versions.X.get() } }`. See VG
  v1.1.1's `mc-1.21.1/neoforge/build.gradle` for a worked example.

## Worked examples in the wild

- `Vonix-Network/VonixGuardian` v1.1.1 — first deployment of this pattern
  across all 8 cells (3 Forge + 1 NeoForge + 4 Fabric).
- `Vonix-Network/DragonGuard` v1.0.1 — single Forge 1.18.2 cell, exact
  copy of this snippet. Caught the `jarJar { }` vs
  `tasks.named('jarJar').configure { }` trap.
