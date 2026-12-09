# VSU Architectury multi-lane build reference

When dispatching Grok or building VSU locally, each MC version is a separate Architectury template project with its own `gradlew`. There is no root-level build task spanning lanes.

## Lane Java requirements

- 1.18.2/1.19.2/1.20.1: Java 17 (`JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64`)
- 1.21.1: Java 21 (may need explicit Gradle 8.14 path if wrapper jar lacks Main-Class)
- 26.1.2: Java 25 (`JAVA_HOME=/usr/lib/jvm/java-25-openjdk-amd64`)

## Version bump touches 6 files

Root `gradle.properties` uses `mod_version=X.Y.Z` (no spaces). Lane templates use `mod_version = X.Y.Z` (spaces). The 26.1.2 lane uses no spaces. Use `patch` per file to preserve formatting; verify with `grep -rn 'mod_version' --include='gradle.properties' .`.

## Release artifacts are in loader subprojects

Final JARs live at `<lane>/<loader>/build/libs/`, not `common/build/libs/`. Filter out `-sources`, `-dev`, `-transformProduction*`, `-common-*`. Canonical naming: `vsu-<mc>-<loader>-<ver>.jar`.

## Companion SPI surface

The VSU public API (`network.vonix.serverutilities.api`) ships in VSU core. The companion mod consumes this SPI via a separate JAR (`vsu-api-<ver>.jar`). When adding SPI types, implement them in all five lanes' `common/src/main/java/network/vonix/serverutilities/api/` directories. Records must match the exact constructor signatures from `javap` output of the companion's API jar. `InventoryView` and `InventoryProvider` reference Minecraft types (`ItemStack`, `ServerPlayer`) that have different imports per MC version.

### Adding new SPI types from companion API jar

1. Extract the companion's API jar: `mkdir /tmp/api-extract && cd /tmp/api-extract && jar xf <path-to-vsu-api.jar>`
2. Generate contracts: `for f in $(find . -name '*.class' | sort); do javap -p "$f"; done > /tmp/api-contracts.txt`
3. Compare against existing VSU core API classes to identify missing types
4. Implement each missing type as a Java record, interface, or enum matching the exact javap signature
5. For sealed interfaces with inner record implementations (e.g., `PanelTeleportTarget` with `Home`/`Spawn`), create separate files for the interface and each implementation
6. Add a `PanelSpiSmokeTest` that instantiates every new type to verify compilation
7. Build all five lanes to confirm cross-lane compatibility

## Release and contributor attribution workflow

When releasing VSU with contributor PRs:

1. **Merge PRs with `--merge` (not squash)** to preserve contributor commit authorship on master
2. After merge, fetch updated master: `git fetch origin master`
3. Create release branch from updated master: `git checkout -b release/X.Y.Z origin/master`
4. Cherry-pick maintainer commits (SPI, version bump, tests) onto the release branch
5. Push to master: `git push origin release/X.Y.Z:master`
6. Tag and push: `git tag -a vX.Y.Z -m '...' && git push origin vX.Y.Z`
7. Verify CI triggered: `gh run list --limit 3`

### Version lineage verification

Always check actual repo tags (`git tag -l 'v*' | sort -V`) before accepting a version number. Users may reference unreleased or test versions that don't exist in git history. If the requested version doesn't exist as a tag, clarify whether it should be the next semver bump from the latest actual tag.

### Git identity for cherry-picks

Set repo-local git config before cherry-picking: `git config user.email 'Vonix-Network@users.noreply.github.com' && git config user.name 'Vonix Network'`. Without this, cherry-pick fails with 'Committer identity unknown'.
