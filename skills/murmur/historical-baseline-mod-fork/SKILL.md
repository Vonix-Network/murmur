---
name: historical-baseline-mod-fork
description: Use for exact-tag mod forks with newer dependencies.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: software-development
tags:
  - minecraft
  - forge
  - git
  - fork
  - compatibility
  - provenance
---

<!-- provenance: hermes-oro:software-development/historical-baseline-mod-fork sha256:47a239381c8fab7c; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Historical-baseline mod fork

Use when an owner requires new work to start from an exact historical release rather than the current branch, especially when a newer dependency or loader must be supported without importing unrelated later behavior.

## Contract

Workers produce candidates. The authoritative repository, exact baseline tag/commit, dependency tuple, artifact, runtime copy, and verifier evidence must remain separately identifiable. A later release is not a valid base merely because it targets the same game or dependency.

## Procedure

1. **Resolve authoritative source first.** Clone or inspect the named repository through a read-only route. Fetch tags, enumerate full history, and resolve the requested release tag to an immutable commit. If a source repository exists, never claim the work is binary-only or infer provenance from local JARs.
2. **Freeze baseline identity.** Record repository URL, tag, commit, branch, baseline artifact if available, license, Minecraft/loader/JDK cell, and baseline dependency versions/hashes. Create a dedicated worktree/branch at the exact tag. Do not edit the baseline worktree.
3. **Compare later history.** Inspect the diff from the baseline to later releases. Classify each later change as required compatibility, bug fix, behavior change, workaround, documentation/build-only, or unrelated. Import only explicitly justified changes. Preserve gameplay, RNG, timing, worldgen, deadlock, state, and network contracts unless the owner explicitly changes them.
4. **Pin the successor tuple.** Record the successor version, exact newer dependency artifacts and hashes, source files changed, metadata ranges, Mixin configs, mapping family, and expected runtime descriptors. Inspect dependency bytecode with `javap`/archive tools before changing selectors or shadows.
5. **Build and inspect.** Run clean Java/JDK-pinned build and tests. Inspect the primary JAR, metadata, Mixin configs/refmaps, required classes/resources, absence of bundled upstream classes, size, and SHA-256. Read back the artifact after every source or metadata change.
6. **Run exact production-candidate runtime.** Copy the exact candidate JAR into an isolated disposable runtime with exact dependency versions. Prove the log discovers the candidate version/path and applies required Mixins. A source-set run, build success, or `Done` line alone is insufficient.
7. **Handle runtime contamination honestly.** If a stale/occupied port prevents bind, mark that attempt invalid/incomplete. Identify and stop only the exact disposable process, use an isolated port, and rerun. Do not accept a partial startup or shutdown exception as clean runtime evidence.
8. **Independent review and acceptance.** Freeze the exact successor packet after parent gates. Require independent read-only review against the exact candidate identity. Any source, metadata, artifact, or dependency change creates a successor pin and invalidates prior evidence. Acceptance does not authorize push, release, deployment, restart, or publication.

## Required report

Report: baseline tag/commit; later changes excluded and why; successor changes; dependency versions/hashes; build commands/results; artifact path/size/hash; exact runtime log and Mixin evidence; inherited pack errors; unavailable user-path gates; verifier verdict; owner effect status.

## Pitfalls

- Local workspaces and binary JARs are not proof that no source repository exists.
- “Latest” must be resolved and hashed; do not guess from a filename or dependency range.
- Do not merge a later release wholesale when only one compatibility guard is needed.
- Dedicated-server readiness does not prove client/user-path behavior.
- Port binding failure invalidates that runtime attempt; it is not candidate acceptance or rejection.
- Do not reuse an older artifact hash, runtime log, or verifier result after any candidate change.

## References

See `references/historical-baseline-latest-dependency-fork.md` for the reusable Git tag, worktree, dependency pin, bytecode inspection, build, runtime, and evidence packet checklist.
