# Primary JAR selection and CI parity

Use this reference whenever a multi-loader Minecraft release produces classifier variants or when tag-triggered CI builds the public assets.

## Hard invariant

A release asset is the exact primary loader JAR, not whichever file a broad glob happens to return. Exclude all classifier variants, especially `*-all.jar`, before selection. Require one and only one candidate per matrix cell:

```bash
mapfile -t JARS < <(
  find "$CELL_PATH" -type f -name 'vonixguardian-*.jar' \
    ! -name '*sources*' \
    ! -name '*slim*' \
    ! -name '*shadow*' \
    ! -name '*dev*' \
    ! -name '*-all.jar' \
    | sort
)
test "${#JARS[@]}" -eq 1
JAR="${JARS[0]}"
```

The final release staging step must independently enforce the declared matrix count and reject any forbidden classifier:

```bash
test "$(find release -maxdepth 1 -type f -name '*.jar' | wc -l)" -eq "$EXPECTED_COUNT"
test -z "$(find release -maxdepth 1 -type f -name '*-all.jar' -print -quit)"
```

Do not rely on `head -1`, filesystem traversal order, a display filename, or the fact that a previous release selected the correct file. In the VonixGuardian 2.0.1 publication incident, the Forge 1.20.1 `-all` variant had been selected previously; the corrective workflow required explicit exclusion and exact-one assertions.

## Stale previous-version jars shadow the new one

A Gradle `build/libs` directory accumulates across `clean build` runs: an earlier release's jar (e.g. `viscord-...-5.0.2.jar`) can sit next to the freshly built `viscord-...-5.1.0.jar`, and a version-agnostic `find ... !-classifier | head -1` selects the OLD one because `5.0.2` sorts before `5.1.0`. This produces an 8-of-9 correct bundle with one silently-stale jar. Select by pinning the TARGET version into the filename pattern AND verifying the embedded version matches the release:

```bash
j=$(find "$CELL_PATH/build/libs" -maxdepth 1 -name "*${VERSION}.jar" ! -name '*-dev*' ! -name '*-sources*' ! -name '*-slim*' ! -name '*-all*' ! -name '*-shadow*' | head -1)
# then require: $(unzip -p "$j" META-INF/neoforge.mods.toml META-INF/mods.toml fabric.mod.json | grep -o "$VERSION") non-empty
```

Always re-stage each released jar by its intended target basename and re-run `sha256sum -c` from the staging root; never copy from a loose `build/libs` glob after a version bump. If a lane's `build/libs` still holds the prior version, either wipe it before the final artifact collection or make the selector version-exact so a leftover cannot be selected.

## Freeze and stage

1. Freeze the accepted candidate commit/tree, artifact manifest, and local SHA-256 values.
2. Copy only the exact primary JARs into the configured allowlisted upload root. Preserve the original filenames; do not rename a classifier into a primary filename.
3. Recompute hashes and archive metadata from the staged files before GitHub or CurseForge writes.
4. Keep the checksum asset named `SHA256SUMS` and generate it from basenames in the final staging directory.

## CI/local identity boundary

A tag-triggered CI build can be semantically correct but byte-different from a local build because archive timestamps, toolchain versions, or packaging order are not reproducible. CI success and matching filenames do not prove byte identity. After publication:

- enumerate the remote assets and assert the expected names/count;
- assert zero `*-all.jar` assets;
- download the exact remote assets through an independent CLI/API route;
- run the remote checksum file;
- compare remote sizes, SHA-256 values, and bytes with the frozen local packet.

If the public release must represent the frozen local packet and CI bytes differ, use an owner-authorized asset replacement route with `--clobber`/equivalent, then download and compare again. Do not report success from the initial CI job alone, and do not create duplicate releases or tags to paper over an asset identity mismatch.

## Public copy

Use player-facing display names such as `VonixGuardian 1.20.1 Forge — 2.0.1`. Changelogs should lead with observable compatibility/fix outcomes, state the exact Minecraft version and loader, and avoid internal candidate, verifier, path, or hash terminology. A release note may say that the correction is shared across all supported cells, but it must not expose internal acceptance machinery.

## Evidence boundary

Record the exact selected filenames, source commit/tree, local hashes, release/tag identity, remote asset names, remote hashes, byte-comparison result, and any platform processing/moderation state. Keep GitHub publication, CurseForge upload, moderation, and deployment as separate states. `-all` absence is necessary but does not by itself prove the asset is the correct version or loader.
