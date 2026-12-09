# Persistent workspace recovery

Use this sequence when a long Grok candidate fails during workspace creation or build because a temporary filesystem is full.

1. Preserve the original brief and any durable worker output. Do not treat the failed copy as a design/build result.
2. Inspect `df -h` and `df -i` for `/tmp`, `/var/tmp`, and the project filesystem. Identify only the failed candidate, its directly owned preview process, and directly owned logs/artifacts.
3. Stop the failed candidate/preview process before cleanup. Do not kill unrelated services or sibling workspaces.
4. Remove only the failed partial candidate and directly owned temporary artifacts. Recheck free space.
5. Recreate under `/var/tmp/<candidate>` or the approved persistent workspace. Copy source while excluding `node_modules`, `dist`, `.astro`, caches, browser profiles, and prior workflow artifacts.
6. Link or reuse a verified dependency tree where safe; otherwise install dependencies in the persistent workspace. Record the strategy.
7. Recheck the candidate size, dependency link, available headroom, and required brief before relaunching Grok.
8. Resume with the same mission only when scope, route, workspace, and lineage remain valid. If the candidate or mission materially changed, issue a successor pin.
9. After completion, independently verify changed paths, build output, screenshots, browser routes/interactions, backend probes, and the structured result. ENOSPC recovery alone is not candidate evidence.

Known Vonix pattern: the production source had a usable `node_modules`, while copying it into `/tmp` exhausted a 6.9 GB tmpfs. A persistent `/var/tmp` candidate containing source only plus a symlink to the verified dependency tree reduced the candidate from hundreds of megabytes to roughly 100 MB before build artifacts.

## Staging a candidate from a dirty live tree

When the live tree is dirty, do not pin the candidate to the live directory and do not run the worker against it. Stage a pinned copy in two steps so the base commit is verifiable and the worker starts from a known state:

1. **Stage a pristine baseline** with `rsync -a --delete` into a scratch path, excluding `node_modules`, `dist`, `.astro`, and prior rollback trees. Confirm the exit status before continuing — a partial copy silently becomes the worker's "source".
2. `git init` the baseline, set a repo-local `user.name`/`user.email`, commit everything as the baseline, and record `git rev-parse HEAD` as the **base pin**. Everything the worker builds now diffs against a hash instead of against a mutable live directory.
3. **Copy the committed baseline — not the live tree — into the worker's persistent workspace**, then create the worker's branch from the base pin.

- **Turn off git's dubious-ownership guard for the staged paths.** Directories staged from a service-owned tree (for example `venary:venary`) are read by a root-run agent, and git refuses with `fatal: detected dubious ownership`. Both `git init` and every later read fail until you run `git config --global --add safe.directory <abs-path>` for each staged path. Do this as part of staging, before the worker launches — otherwise `git init` appears to succeed while `git commit` and `git rev-parse` fail, and the launch is reported as pinned when it is not. Whitespace/newline handling is not the cause; the guard is.
- Verify the pin took: `git rev-parse HEAD` plus an empty `git status --short` immediately before dispatch. A "0 modified files" check that returned a git error is not a clean-tree proof.
- Confirm `node_modules` is genuinely absent in the worker workspace and that a lockfile is present, so the brief can instruct a reproducible `npm ci` rather than leaving the dependency strategy ambiguous.

## Working within a host that is already near-full

The owner may decline disk reclamation. Do not turn that into a blocked task, and do not re-litigate it every turn:

- Measure the candidate's real requirement (source-only footprint plus the dependency install) and compare it against free space before promising the build will complete.
- Put the candidate and its gates under `/var/tmp` rather than `/tmp` when the small tmpfs is the constrained filesystem — a full `/tmp` blocks writes without consuming root-disk blocks, and the two are reported and reclaimed separately.
- Report the measured headroom and the residual `ENOSPC` risk once, then proceed. A near-full host is a reported residual, not an automatic stop, when the owner has already accepted it.

After an ENOSPC recovery, verify the worker result against the filesystem and rerun parent gates. A successful resumed worker or preserved screenshot is not acceptance. Keep the approved desktop candidate separate when creating a mobile successor, and reserve bottom safe-area space when validating fixed mobile navigation so recovery does not hide a new UI defect.
