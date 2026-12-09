# Multi-template Gradle build patterns

Some Vonix mod repos use multiple independent Gradle projects within one repository, where each Minecraft version lane has its own `settings.gradle`. The root project may only include one lane as subprojects; other lanes are invisible to the root build.

## Standalone-template repos (e.g., Viscord Architectury)

Each lane directory (`viscord-1.18.2-fabric-forge-template/`, etc.) is a self-contained Gradle project with its own `settings.gradle`, `build.gradle`, and source sets. The root `settings.gradle` maps only one template (typically the newest) as `:common`, `:fabric`, `:neoforge` subprojects.

### Build procedure

```bash
export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
export PATH=$JAVA_HOME/bin:$PATH

# Root build covers only the mapped template + core
cd /path/to/repo && ./gradlew clean build --no-daemon -x test

# Each standalone lane must be built individually
for lane in viscord-1.18.2-fabric-forge-template \
            viscord-1.19.2-fabric-forge-template \
            viscord-1.20.1-fabric-forge-template; do
  cd /path/to/repo/$lane
  /path/to/repo/gradlew clean build --no-daemon -x test
done
```

### Pitfalls

- **Always run `clean build`, not just `build`.** When source files are modified outside Gradle (e.g., by a delegated worker or manual edit), Gradle's up-to-date checks may NOT detect the changes and will silently skip recompilation. The build reports success but produces stale JARs. Verify JAR timestamps against the build log timestamp before accepting artifacts.
- **Set JAVA_HOME explicitly.** Architectury Loom requires Java 21 even for MC 1.18.2–1.20.1 source targets. System default Java 25+ causes `Unsupported class file major version` errors; Java 17 causes `requires at least JVM runtime version 21` errors from Loom dependencies.
- **Wrapper jar may be uncommitted in lanes.** Multi-lane repos often commit `gradle/wrapper/gradle-wrapper.jar` only at the ROOT, leaving each standalone lane's `gradlew` present but unable to run because its own `gradle/wrapper/gradle-wrapper.jar` is missing (the repo deliberately provisions Gradle in CI instead). If a lane `./gradlew` fails immediately, check for the jar; copy the repo-root `gradle/wrapper/gradle-wrapper.jar` into each lane's `gradle/wrapper/` (the jars are interchangeable for a given Gradle version). Treat that copy as build-only — keep it out of the source commit (it is usually already gitignored/untracked).
- **Generate wrapper if missing.** If a lane has no `gradlew` at all, use an existing Gradle distribution from `~/.gradle/wrapper/dists/` with Java 21 to generate it: `gradle wrapper --gradle-version 8.14 --no-daemon`.
- **Stale JAR detection.** Compare `stat` timestamps of output JARs against the build log. If JARs predate the build start time, they are stale regardless of exit code. A lane's `build/libs` can hold jars from several builds (e.g. a stale `viscord-5.0.2.jar` next to the fresh `viscord-5.1.0.jar`); `find ... -name '*.jar' ... | head -1` returns the LEXICOGRAPHICALLY first name, not the newest build, so it silently selects the stale artifact. Accept the release jar by latest mtime or by the exact configured version string (and exclude `-dev-shadow`/`-sources`/`-slim`), never by an unsorted `head -1` over a broad glob.

## Profile-based repos (e.g., VonixGuardian)

These use a single root `settings.gradle` with `-PbuildProfile=` flags to select cells. See the main SKILL.md §1 for the per-MC-version loop pattern required to avoid fabric-loom classloader collisions.
