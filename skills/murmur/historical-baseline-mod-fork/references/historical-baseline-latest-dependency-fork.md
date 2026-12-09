# Exact-tag to latest-dependency fork checklist

## Baseline packet

- Repository URL and visibility/license
- Requested tag and resolved immutable commit (`git fetch --tags`; `git show-ref --tags`; `git rev-parse <tag>^{commit}`)
- Baseline branch/worktree kept read-only
- Baseline artifact path/size/SHA-256, if available
- Exact Minecraft, Forge, Java, Gradle/Mixin, upstream-mod, and dependency versions

## Successor packet

- Dedicated worktree/branch created from the baseline tag
- Diff from baseline to current/later releases reviewed before selecting changes
- Each imported hunk classified as compatibility, required bug fix, behavior change, workaround, build/docs, or excluded
- New dependency JARs copied into disposable `libs/`, hashed, and inspected with archive tools/`javap`
- Metadata ranges and Mixin descriptors match the pinned dependency, not a broad guessed range
- Primary JAR is built and inspected; no upstream classes are bundled

## Runtime packet

- Exact candidate JAR copied byte-for-byte into a unique disposable `mods/` directory
- Exact dependency versions present and selected by the launcher
- Log proves candidate version/path and required Mixin application
- `Done (` is present with no fatal Mixin/linkage errors
- Occupied-port runs are marked invalid; stop only the exact disposable process, use a new isolated port, and rerun
- Server readiness is kept separate from client/user-path acceptance

## Acceptance

Freeze the candidate only after the last source, metadata, and artifact change. Bind baseline commit, successor commit/diff, dependency hashes, artifact hash, runtime log hash, and verifier verdict. Any later change creates a successor pin and fresh gates. Never push, release, publish, deploy, or restart solely because the candidate build or runtime is green.
