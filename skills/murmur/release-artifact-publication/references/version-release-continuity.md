# Version and release continuity

Use this reference for every project release, not only Minecraft artifacts.

## Required preflight

1. Inspect the live repository: branch, HEAD, dirty state, version metadata, changelog, local tags, and recent commits.
2. Inspect the live publication/deployment surface: remote default branch, tags, releases, latest deployed artifact/version, and release workflow state where available.
3. Check relevant session history for recent development, deployment, release, or rollback continuity. Treat session history as context only; live repository and deployed/public state remain authoritative.
4. Record two distinct identities:
   - **development candidate**: current source commit/version under review;
   - **deployed/public baseline**: latest verified tag/release/artifact actually exposed to users.

Never infer the latest deployed version from a local commit, a source directory, an old session summary, or a successful build.

## Keep a Changelog 1.1.0 gate

The changelog must:

- identify itself as based on Keep a Changelog 1.1.0;
- place `## [Unreleased]` first, before released versions;
- use reverse chronological released sections with exact version and release date;
- use standard categories where applicable: `Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, and `Security`;
- avoid split headings such as `Changed (continued)`; merge continuation entries into the owning category;
- preserve older release history or add an explicit historical summary when a remote release lacks a dedicated section;
- compare changelog version headings with local tags and remote releases, including prereleases;
- keep unreleased work out of a released section unless the release date and candidate scope are updated together.

Custom headings such as `Verification` or `Known limitations` may supplement a release, but they do not replace the standard change categories when user-visible changes exist.

## Semantic Versioning gate

Use SemVer 2.0.0 consistently:

- stable release: `MAJOR.MINOR.PATCH`;
- prerelease: `MAJOR.MINOR.PATCH-rc.N` (or another explicit prerelease identifier);
- match the version across project metadata, embedded artifact metadata, filenames, Git tags, GitHub release titles, and downstream publication records;
- do not silently convert a prerelease to stable or overwrite an immutable tag/release;
- increment the appropriate component when public behavior, compatibility, or fixes require it; document the rationale in the release notes.

## Evidence invalidation

Any source, version metadata, changelog, release-note, artifact, or scope change after candidate pinning invalidates the candidate's manifests, hashes, build gates, runtime evidence, and independent review as applicable. Issue a successor pin and rerun the affected gates; never edit a frozen report in place.

## Completion record

Report both baselines and the continuity check:

```text
DEVELOPMENT_CANDIDATE=<version commit/tree>
PUBLIC_DEPLOYED_BASELINE=<verified version tag/release/artifact>
SESSION_HISTORY_CHECK=<matched context or no matching session found>
CHANGELOG_GATE=PASS|FAIL
SEMVER_GATE=PASS|FAIL
EVIDENCE_INVALIDATED=<none or exact successor reason>
```
