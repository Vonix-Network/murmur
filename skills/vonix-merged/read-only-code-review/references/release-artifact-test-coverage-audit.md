# Release Artifact + Test Coverage Sanity Audit

Use this reference when the user asks for a final, review-only release sanity audit: build/artifact coverage, release packaging, docs consistency, and whether tests pin the changes described by the changelog. The goal is not to re-review all code; it is to compare release claims against executable evidence and staged artifacts.

## Audit sequence

1. **Version + tag ground truth**
   - Check `gradle.properties` / package metadata / manifest source of truth.
   - Check `git rev-parse --abbrev-ref HEAD`, `git rev-parse --short HEAD`, tags pointing at HEAD, and `git status --short`.
   - Report untracked root markers separately from release blockers unless they can enter artifacts.

2. **Artifact inventory vs advertised matrix**
   - Enumerate staged release directory and distinguish real files from symlinks.
   - Compare actual artifacts to every advertised matrix: README, install docs, release workflow notes, changelog, and CI upload patterns.
   - Open each jar/zip and verify loader metadata (`mods.toml`, `neoforge.mods.toml`, `fabric.mod.json`, manifest) contains the expected mod id/version/MC range.
   - Check for checksum files if docs or release workflow tell operators to run `sha256sum -c`.
   - Flag duplicate symlink aliases as P3 unless they replace or hide required artifacts.

3. **Build workflow sanity**
   - Inspect CI build/release workflows, not just local `dist/`.
   - If the repository uses build profiles to avoid cross-loader Gradle plugin conflicts, docs and CI commands must include the profile. A default top-level build that configures all cells can fail before the requested cell/test task runs.
   - Treat local stale ignored `build/libs` outputs as ambiguity, not proof of the release payload.

4. **Changelog/docs consistency**
   - Verify the current version section is scoped to the actual release. Watch for duplicated historical sections accidentally pasted under the new version.
   - Search release-facing docs for stale version strings and old artifact examples.
   - Compare docs that claim CHANGELOG-derived release bodies against workflows that hardcode release notes.

5. **Test coverage for release-specific claims**
   - Convert changelog bullets into grep terms and test expectations. Example: a concurrency fix mentioning `CONFIG_MUTATION_LOCK`, `reloadConfigUnlocked`, `lost-update`, `isSameThread`, or WORKER offload should have test files that mention the concept or otherwise exercise it.
   - Count test results from XML when available (`TEST-*.xml`) and report tests/failures/skips.
   - A passing broad suite is not enough if the new release-critical behavior has zero direct regression pins.

## Reporting pattern

Use the parent review format if provided. For severity:

- **P1**: required advertised artifacts missing; release-critical behavior has no regression tests; published release matrix contradicts payload.
- **P2**: checksum missing when verification is documented; stale release docs; build docs/workflows use commands that fail in normal checkout; changelog duplication/mis-scoping.
- **P3**: duplicate symlink aliases, stale ignored local artifacts, untracked scratch markers, documented limitations.

## Pitfalls

- Do not trust artifact count alone: symlinks and old ignored outputs can make `*.jar` counts look healthy.
- Do not trust changelog prose as proof of implementation or test coverage. Re-derive from files and grep tests for the release-specific concepts.
- Do not run a default Gradle task blindly in a multi-loader monorepo when `settings.gradle` has profiles; use the project’s documented profile for the scope under audit.
- Do not turn a local environment/plugin conflict into a durable claim that the build is broken; report the exact command and the project-specific profile workaround when the docs omit it.
