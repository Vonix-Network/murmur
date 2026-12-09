# Baseline-commit path hygiene when pinning a dirty live tree

Use when you must produce a pinned, committable baseline of a dirty production tree — typically as the reference for a preview/deploy candidate that will later be served on a host, or as the base for a worker worktree.

The baseline commit is a **pin**, and a pin is what later effects are computed against. Anything you sweep into it becomes part of the lineage that a later `git commit` / `push` will carry.

## The two exclusion lists must agree, and only one of them is visible to you

A live service tree normally has two independent notions of "not source":

1. **The project's own ignore rules** — `.gitignore` in the real repository. In a *preview/candidate root* these are gone or wrong: on a freshly `git init`-ed baseline directory there is no `.gitignore`, so nothing is ignored unless you say so.
2. **Your copy tool's exclusion flags** — e.g. `rsync --exclude`. These govern what gets copied, and they are the only list you actually author.

These two lists drift. A directory can be excluded by `.gitignore` in the real repo while being *invisible* to an `rsync --exclude` list that names siblings but not it. The classic shape: several sibling directories share a purpose (`.dist-rollback-*`, `.dist-before-*`) and you exclude the ones with the leading dot, while one without the dot (`dist.rollback-<feature>`) copies through unnoticed.

**Reconcile both lists before the first `git add`.** Read the real repo's `.gitignore`, list the destination directory, and diff that against what you intended to exclude. Give the baseline directory its own `.gitignore` derived from the real one plus your generated-output exclusions, and verify with `git status --short --untracked-files=all` and `git check-ignore -v <path>` that the generated trees are actually ignored rather than staged.

## Why a blanket `git add -A` in the baseline is worse than it looks

`git add -A` in the baseline root produces a **clean, self-consistent, fully passing** artifact — which is exactly why the mistake survives inspection. Later:

- the baseline shows a clean `git status`, so nothing signals that build output is inside it;
- the excluded-by-intent directory is now *tracked*, so it stops appearing as untracked noise and stops being visible in the very `status` output you would use to catch it;
- when the owner later says "make sure the latest is on GitHub", that directory is no longer an untracked file you would classify and hold — it is committed content that a push will publish.

A build-output directory committed at `HEAD` is the worst variant because it is semantically a *shell script with a network fetch* in most frontend repos, so publishing it is a supply-chain concern, not just repo noise.

## Separate the candidate baseline from the served artifact

Do not let the pin's tree double as the thing the preview host serves. Two distinct roots, each with its own purpose:

- **candidate baseline** — source only, generated output ignored, `git status` clean because the tree genuinely contains only source;
- **served artifact** — the built `dist/` placed under the preview root's release directory, never a member of the repo.

When a source-governance effect is later requested on the project's real repository (a checkpoint commit, a push, a lineage update), that effect is computed against the **real** repo and its `.gitignore`, not against the baseline pin. State which repository a commit/push targets; a clean baseline pin is not evidence the real tree is clean.

## A deliberately absent dependency tree will be destroyed by the install step

When the baseline is staged **without** `node_modules` (a normal, correct choice — it is large, regenerable, and must not enter the pin), `npm ci` is not a no-op over it: `ci` removes `node_modules` and installs from the lockfile. That is intended behavior, but it has two consequences to decide deliberately rather than discover:

- **It is a candidate-identity mutation.** If the dependency tree was untracked it is not part of identity anyway, and the install result is reproducible from the lockfile. Record that the tree is regenerable from the lockfile rather than treating the post-install tree as reviewed evidence.
- **If the tree was instead inherited or vendored** (copied from the live root, pinned by an integrity manifest, or carrying local patches), `npm ci` discards it and substitutes a lockfile-resolved set. A local patch then disappears and the candidate is no longer the thing reviewed. Detect this before running the install — check for patch/diff markers or an integrity manifest — and use `npm install` or a verified cached tree instead.

Record the dependency strategy in the pin either way, and keep a dependency-tree hash out of the acceptance manifest unless the lockfile genuinely cannot reproduce it.

## Verification

- [ ] Destination `.gitignore` exists and derives from the real repo's rules plus generated-output exclusions.
- [ ] Every known generated/rollback/output directory is confirmed ignored (`git check-ignore -v`), not merely absent from a hand-written exclude list.
- [ ] `git status --short --untracked-files=all` on the baseline shows only intentional source paths.
- [ ] The built/served artifact lives outside the pinned tree.
- [ ] Any commit/push later requested names the exact repository it targets, and its path set was reconciled against *that* repo's ignore rules.
