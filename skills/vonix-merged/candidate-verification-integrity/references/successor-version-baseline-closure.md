# Successor-version baseline and loader closure

Use this reference when verifying a multi-loader successor candidate from a dirty checkout, especially when the local `HEAD` may lag `origin/main` or an existing release tag.

## Failure pattern this prevents

A sequential version label can conceal a stale baseline. A dirty checkout based on `v1.3.11` may be labeled `1.3.13` even though `v1.3.12` is already released on `origin/main`. Green tests can coexist with removal of released public exceptions, retry signals, executor/lifecycle code, or loader behavior.

## Reusable procedure

1. Resolve the authoritative released baseline before classifying SemVer:
   ```bash
   git tag --list --sort=-version:refname
   git rev-parse origin/main
   git show -s --format='%H %D %s' v<current>
   git show origin/main:gradle.properties
   git show origin/main:core/src/main/java/network/vonix/guardian/core/api/GuardianAPI.java
   ```
   Record the exact tag/commit/tree. Never infer the next version from stale local `HEAD` or an unaccepted candidate label.
2. Inspect `API_VERSION`, public signatures, public exceptions, retry/error signals, lifecycle/executor contracts, loader integration, and released compatibility tests. Internal optimizations, bounded bookkeeping, bug fixes, and metadata usually warrant a patch bump. A minor bump needs an intentional backward-compatible public capability; a major bump needs an incompatible contract change. A patch candidate must not remove a released public contract.
3. If the checkout is behind the released baseline or contains sibling work, create an isolated detached worktree/copy from the exact released commit. Keep the original checkout untouched; pin, build, and verify the isolated root.
4. Apply only the declared candidate delta. Use a three-way merge, explicitly copy declared new files, and inspect every conflict. Keep released behavior in overlapping files while reapplying the bounded candidate change. Do not blindly take the stale side or copy the whole dirty tree.
5. Preserve release history: keep the actual released changelog section, add the successor entry above it, and update only active metadata/package/API display references.
6. Validate loader evidence by expected task names, not only command exit status. A profile returning zero while running only `:core:compileJava` is not a loader pass. Require `BUILD SUCCESSFUL`, every expected `:mc-...:<loader>:compileJava` task, and zero `UP-TO-DATE` tasks for forced compiles. Check both Fabric and NeoForge for 1.21.1.
7. Freeze the final manifest/tree/base/delta pin only after gates. Any source, test, documentation, package assertion, evidence, or baseline change creates a successor pin and invalidates earlier review.
8. Run independent verification against the successor only. Require exact-pin identity, released-contract preservation, active-version synchronization, task-level loader evidence, and zero candidate drift. A baseline rejection requires reconstruction and fresh gates, not relabeling or reuse of the prior acceptance.

## Required read-backs

- The declared delta matches `git diff --name-status <released-baseline> --` plus explicitly declared new files.
- Released contract classes/tests remain present and referenced.
- Active source metadata uses the target version; older versions occur only in intentional historical changelog sections.
- Manifest/tree recomputation reports zero drift after review.
- The original dirty checkout remains preserved and is not reported as the accepted candidate root.

## Pitfalls

- Treating a released `v1.3.12` tag as merely the next number from local `v1.3.11`.
- Counting an exit-0 `mc261` command as a loader pass when settings contain no `mc-26.1` project.
- Reusing an accepted pin after version or baseline reconstruction.
- Replacing the released changelog section instead of preserving it beneath the successor entry.
