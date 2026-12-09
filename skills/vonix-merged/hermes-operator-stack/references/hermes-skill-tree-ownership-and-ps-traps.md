# Hermes skill tree: bundled vs unmanaged, and PowerShell apply traps

## Hermes prunes `hermes-agent` because it is NOT in `.bundled_manifest`

`.bundled_manifest` (in `skills/`) lists the skills Hermes seeds and re-syncs. A skill whose directory
exists under `skills/` but whose **bare name is absent from that manifest** is treated as unmanaged
user content and is removed on gateway start.

Measured on Windows Hermes: live `skills/` = **341 files** with `autonomous-ai-agents/hermes-agent/**`
present; after `hermes gateway start` the tree is **319 files** with exactly those **22** files gone and
`.bundled_manifest` rewritten. `hermes-agent` is **not** listed in the manifest, so its presence is a
local artifact — restoring the directory sticks only until the next gateway start.

Consequences:

- **Do not gate an apply on the full live skills tree being byte-identical across a gateway lifecycle.**
  It cannot be, and the failure looks like candidate drift when it is Hermes lifecycle behavior.
- Gate on **operator-owned** content instead: everything under `skills/` *except* directories whose
  basename appears in `.bundled_manifest`. `.bundled_manifest` lines are `<bare-name>:<hash>`.
- **Match on the skill directory's basename, not the relative path.** Entries are bare names
  (`hermes-agent`) while paths are nested (`autonomous-ai-agents/hermes-agent/…`), so a raw
  `rel.StartsWith(name)` test excludes nothing and yields a silently wrong "owned" set.
- Find a file's owning skill by walking up to the nearest ancestor containing `SKILL.md`.
- `hermes skills reset <name> --restore` and `repair-official <name> --restore` both report success for
  `hermes-agent` without leaving it in `skills/` — `repair-official` does not know core bundled names, and
  `reset` reports the re-copy but the tree does not retain it. Do not treat their success message as proof.
- The real bundled source is `<HERMES_HOME>/hermes-agent/skills/<category>/<name>/`; copy from there if a
  restore is genuinely wanted, and expect the next gateway start to prune it again.

## PowerShell traps that cost real damage in an apply runner

1. **`Copy-Item -Recurse <srcDir> <dstDir>` NESTS when `<dstDir>` already exists** — you get
   `<dstDir>\<srcName>\…`. A rollback that did `Move-Item` then `Copy-Item -Recurse` left
   `skills/skills-post-apply/…` (341 files, one level too deep) and the live tree effectively vanished.
   Always create the destination, then copy each **child** into it:
   `foreach ($c in (Get-ChildItem -LiteralPath $src -Force)) { Copy-Item -LiteralPath $c.FullName -Destination $dst -Recurse -Force }`
2. **Never move the live tree aside before proving the backup exists.** `Copy-Item` from a missing
   source is a non-fatal error, so the run continues and leaves **no** live skills at all. Check
   `Test-Path $backup -PathType Container` and leave the live tree untouched when it is absent.
3. **`Sort-Object` is culture-aware, not byte-order.** A declared "ascending byte order of records"
   digest will not reproduce; sort by an ordinal comparer over the ISO-8859-1 decode of the UTF-8 bytes.
4. **`Split-Path -LiteralPath` does not exist** — it throws `Parameter set cannot be resolved using the
   specified named parameters`. Use `Split-Path -Path` (or `[System.IO.Path]`).
5. **`if` is a statement, not an expression.** `@{ x = (if (…) {…} else {…}) }` fails with `The term
   'if' is not recognized`. Compute into a variable first.
6. **Do not match the profile-list glyph.** `hermes profile list` prints a diamond marker that mangles
   across code pages; a regex like `^\s*◆?\s*default` returned **False for `default`**, which broke
   precondition and rollback checks. Parse the first token of each data row into a name list instead.
7. **Native "not found" wording varies.** Accept `not found`, `does not exist`, `unknown profile`,
   `No profile named`, and for purge also `only settles the identity` / `already`. A narrower pattern
   aborts rollback on a benign result.
8. **Rollback must not be single-point-of-failure.** Wrap each profile teardown in try/catch and keep
   going; one unexpected error must not leave the fleet half-torn-down.
9. A leftover stage directory from a previous failed run should be **moved aside as named residue**, not
   treated as a hard abort — otherwise every retry fails on the previous run's leftovers.

## Idempotent repair for this class of damage

If the live tree ends up nested or missing:

1. Locate the residue: `<runDir>\rollback-residue\skills-post-apply` (or your own snapshot).
2. If nested, move each child up one level into `skills/`, then delete the wrapper directory.
3. Re-verify with the declared digest contract, byte-order sorted, before declaring success.
4. The only legitimate delta from the original baseline is Hermes's own bundled churn: its manifest
   rewrite plus any skill it manages being re-seeded or pruned. Anything else is real loss.
