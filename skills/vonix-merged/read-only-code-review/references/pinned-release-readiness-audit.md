# Pinned Release-Readiness Audit: Clean HEAD vs Dirty Worktree

Use this reference when auditing a release candidate at an exact commit/tag and the checkout may contain local changes.

## Why this matters

A dirty checkout can make a release candidate appear green by compiling uncommitted fixes. Conversely, a published release may point at a different commit than current `HEAD`. Treat these as separate evidence layers:

1. **Pinned source** — exact requested `HEAD`, tag, and remote SHA.
2. **Dirty candidate** — worktree modifications, staged or unstaged.
3. **Built artifact** — jar produced from the pinned source or dirty candidate.
4. **Published release** — GitHub tag/release SHA and assets.

Never use a dirty-tree build to accept a pinned commit.

## Deterministic procedure

1. Capture identity and dirtiness before building:
   ```bash
   git status --short --branch
   git rev-parse HEAD origin/main
   git rev-list -n1 vX.Y.Z
   git diff --stat vX.Y.Z..HEAD
   git diff --name-status vX.Y.Z..HEAD
   git diff --stat
   git diff --name-only
   ```
2. Compare release metadata without reading secrets:
   ```bash
   grep -E 'mod_version|group' gradle.properties
   grep -n -m1 -A8 '^## \[X.Y.Z\]' CHANGELOG.md
   git log -1 --format='%H %cd %s' --date=iso-strict vX.Y.Z
   gh release view vX.Y.Z --json tagName,publishedAt,isDraft,isPrerelease,assets
   ```
3. Build the exact pinned source in an isolated temporary tree. `git archive HEAD` is preferable to copying the dirty checkout. Run the documented core test and target-loader compile/package there, with `--rerun-tasks` and `--no-daemon`.
4. If the dirty checkout is also tested, label it explicitly as **dirty-candidate evidence**; never merge its result into pinned-HEAD evidence.
5. For the target jar, inspect the final non-source/non-slim/non-shadow artifact. Confirm `META-INF/jarjar/` entries and `metadata.json`; do not infer packaging from Gradle declarations alone.
6. For mirrored loader command trees, compare all cells from the pinned source. Normalize only intentional platform noise, hash the command literal/handler signature, and report per-marker counts. Equal hashes prove structural parity, not runtime behavior.
7. Check CI lineage:
   ```bash
   gh run list --limit 12 --json workflowName,headBranch,headSha,status,conclusion,event,createdAt
   ```
   A green tag/release workflow proves packaging only if the project’s release workflow omits tests. Require a successful `build` workflow for the exact source SHA separately.

## Release-blocker classifications

- **P0/P1:** documented safety or correctness behavior is absent from pinned source, even if the dirty worktree contains an uncommitted fix; a user-facing command reaches the database without the configured bound; a published artifact cannot be tied to the requested source.
- **P2:** tag/HEAD/release lineage differs without an explicit release-cut decision; tracked backup/snapshot files or unrelated commit content make the candidate identity ambiguous; runtime/live integration remains unverified.
- **External blocker:** live server boot, production DB dialects, WorldEdit, or credential-backed integrations were not exercised. Do not convert these into source defects.

## Reporting shape

Return a compact candidate packet with:

- `FILES-OPENED`
- exact commands and exit codes
- separate pinned-source vs dirty-worktree evidence
- confirmed P0–P2 findings with `path:line` anchors
- packaging/JarInJar result
- cross-cell parity result
- external/unverified blockers
- verdict explicitly labeled **candidate research, not acceptance**

Do not report a passing dirty build as proof that the pinned release commit is fixed. If a test added only in the dirty tree passes, state that the test itself is not evidence for HEAD.
