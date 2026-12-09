# VonixGuardian candidate-completion gates

Use this reference for a candidate-only VonixGuardian release/version-port wave in a dirty multi-loader checkout.

## Exact candidate identity

1. Read repository guidance before inspection.
2. Capture `git status --short --branch`, `git rev-parse HEAD`, and `git diff --check`.
3. Preserve unrelated dirty work; do not reset, stash, clean, commit, push, tag, publish, deploy, restart, access credentials, or mutate live/server/database state.
4. Expand untracked directory entries with `git status --short --untracked-files=all` before hashing. A root entry such as `?? mc-26.1/` is not a complete path manifest and is insufficient candidate identity evidence.
5. Hash every in-scope tracked/untracked source, test, build-manifest, and resource file. Keep generated build/cache files out of the source diff scope, but hash final primary artifacts separately.
6. Use a canonical candidate digest over base commit plus sorted path/content manifest. Recompute it after the report is written if the report itself is candidate-bound.

## Build matrix

Run isolated Gradle profiles rather than one broad cross-loader invocation when Loom/toolchains can conflict:

```bash
./gradlew -PbuildProfile=coreonly :core:test --rerun-tasks --no-daemon --console=plain
./gradlew -PbuildProfile=mc261 :mc-26.1:neoforge:build --no-daemon --console=plain
./gradlew -PbuildProfile=mc1211 :mc-1.21.1:fabric:build :mc-1.21.1:neoforge:build --rerun-tasks --no-daemon --console=plain
./gradlew -PbuildProfile=mc1201 :mc-1.20.1:fabric:build :mc-1.20.1:forge:build --rerun-tasks --no-daemon --console=plain
./gradlew -PbuildProfile=mc1192 :mc-1.19.2:fabric:build :mc-1.19.2:forge:build --rerun-tasks --no-daemon --console=plain
./gradlew -PbuildProfile=mc1182 :mc-1.18.2:fabric:build :mc-1.18.2:forge:build --rerun-tasks --no-daemon --console=plain
```

A successful build is candidate evidence only. It is not live boot or publication evidence.

## Artifact selection

When old artifacts remain under `build/libs`, select only current-version primary JARs. Exclude `-slim`, `-sources`, `-shadow`, and `-all` classifiers and exclude stale versions. For a 1.3.11 matrix, require exactly the expected current production set, not every JAR in the directory.

Verify each selected JAR by SHA-256 and ZIP inspection:

- Fabric: `fabric.mod.json` and `META-INF/jars/core-1.3.11.jar`.
- Forge/NeoForge legacy cells: loader metadata and the expected `WorldMutator` implementation.
- MC 26.1 NeoForge: `META-INF/neoforge.mods.toml`, `vg-neoforge.mixins.json`, `META-INF/jarjar/metadata.json`, and `network/vonix/guardian/mc/v26_1/neoforge/NeoForgeWorldMutator.class`.

## Deterministic gates

Run and record:

- core tests and loader build matrix;
- version sync (`gradle.properties#mod_version` vs `GuardianAPI.PLUGIN_VERSION`);
- executable/config stale-version scan for target cells, while labeling historical comments separately rather than failing on them blindly;
- high-confidence secret scan without printing values;
- forbidden-effect scan over added diff lines and report fields;
- `git diff --check` and changed-path scope check;
- final artifact SHA-256 and package checks.

Do not treat source presence, worker prose, a directory listing, or a prior report as acceptance.

## Durable report

Write a structured JSON report under the bounded requested artifact directory. It should include:

- disposition: `candidate_complete` or `blocked`;
- exact base commit and candidate digest;
- expanded changed paths and hashes where applicable;
- exact commands and exit results;
- artifact paths, sizes, SHA-256 hashes, and package checks;
- gate-by-gate status;
- unresolved live-runtime/publication blockers;
- explicit side-effect flags showing candidate-only boundaries were respected.

Read the report back and hash the report itself. If the report or any candidate-bound support artifact changes the repository candidate, issue a successor identity and rerun affected gates.

## Common pitfalls

- Counting all JARs and failing because stale 1.3.10 outputs remain after a successful 1.3.11 build.
- Hashing only tracked diff text while omitting new MC-version files.
- Treating `?? new-directory/` as a complete manifest.
- Calling a successful compile/package a BMC6 boot or runtime acceptance.
- Running release/publication commands during a candidate-only wave.
