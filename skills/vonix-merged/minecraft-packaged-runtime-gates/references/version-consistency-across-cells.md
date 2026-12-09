# Version consistency across a multi-cell mod repo

A mod repo with many MC/loader cells has several independent version carriers.
They drift silently, and the drift is invisible until a guard test or a release
check fails — or worse, until a jar ships reporting the wrong internal version.

## Rule: one unified mod version across every cell

The artifact version is a **single project version**. MC version and loader are
identity that belongs in the artifact NAME and the mod metadata, never in the
version string. Do not suffix a cell (`2.1.2-beta`, `2.1.2-26.3`) to express
loader-prerelease status — that is a **publication channel** distinction
(GitHub pre-release flag, CurseForge beta channel), not a version.

Why it matters beyond tidiness: a per-cell suffix means two jars from the same
commit report different versions, so crash reports, status-command output, and
release notes cannot be reconciled, and any consumer matching on version has to
special-case the cell.

When older cells are NOT receiving their own updates, they still carry the new
unified version — one number for the whole repo.

## Audit every version carrier, not just the build files

Grepping `version =` in `build.gradle` finds only the obvious one. Sweep all of:

```bash
# 1. the declaration
grep '^mod_version' gradle.properties

# 2. per-cell overrides (must be absent)
grep -rn 'version = "\${rootProject.version}\|version = "\${project.version}' mc-*/ --include=build.gradle

# 3. HARD-CODED constants in source - the one that actually drifts
grep -rn 'PLUGIN_VERSION\|API_VERSION *=' --include=*.java core/src/main

# 4. build-script prose and test assertions that pin the old value
grep -rn 'rootProject.version}-beta\|mod_version' --include=*.java --include=*.gradle mc-*/

# 5. doc headers
grep -rn 'Current candidate:\|Project release:' README.md AGENTS.md
```

A hard-coded `PLUGIN_VERSION` constant exposed through the public API is the
classic miss: build metadata says one thing, the running mod reports another.
Prefer a guard test that reads `gradle.properties` and asserts equality with the
constant, so the drift fails CI instead of shipping.

## Nested/dependency jar names must derive from the same version

Names like `META-INF/jars/core-<version>.jar` must be **interpolated**, not
literal, in both the packaging script and the loader metadata
(`fabric.mod.json` `jars[].file`). A literal pin silently breaks the nested-jar
resolution the moment the version moves.

## Structural tests that hard-code the cell count WILL fail when you add cells

Adding a cell legitimately changes discovered counts. Expect and fix:

- `assertThat(x).hasSize(<oldCount>)` on a tree walk of `*MixinBridge.java`,
  `PlayerInventoryMixin.java`, hopper mixins, etc.
- An **explicit hard-coded list** of cell paths (not just a count) - this needs
  the new cells' paths appended, not merely the number bumped.
- Test method names (`allNine...`) that encode the old count; rename for accuracy.
- Release-workflow assertions such as a jar-count test (`-eq 9`) - this one
  changes the release CONTRACT, so treat it as a separate decision rather than
  quietly editing it.

Run the full core suite after a cell addition, not just the new cell's build: the
failures surface in the shared `core/` test tree.

## Rebuild every published artifact from the merged tree

Artifacts produced inside per-cell worker worktrees are NOT publishable evidence.
After merging, rebuild each cell from the integrated tree and attach those
outputs. Then re-download the published assets and diff digests against the local
builds - a filename match is not an artifact match.

## A fix in duplicated per-cell code must land in every cell, and the API name may differ per cell

Multi-cell repos duplicate loader implementation classes (`*WorldMutator`,` *MixinBridge`,
`GuardianCommands`) rather than sharing one. A behavioural fix therefore has to be applied
N times, and **the first cell you patch is not evidence about the others.** Written a fix in
`mc-1.18.2/forge` and moved on twice in one session; a boundary test that walked every cell
caught it both times. Always:

```bash
for f in $(find . -name '*WorldMutator.java' -not -path '*/build/*' -not -path '*core/rollback*'); do
  printf '%-30s %s\n' "$(echo $f | cut -d/ -f2-3)" "$(grep -c '<your-new-symbol>' $f)"
done
```

A `0` on any cell is an unpatched lane. Exclude the shared `core/` interface — it declares
the contract and implements nothing, so a per-implementation helper must NOT appear there,
and a boundary test that includes it reports a false failure.

**The same fixed code does not compile everywhere.** Minecraft renamed item comparison
between lanes: `ItemStack.isSameItemSameTags` up to 1.20.4, `isSameItemSameComponents` from
1.20.5 onward. A chip of shared-looking code applied verbatim to all cells fails on the
25% that moved. Two habits:

- **Read the neighbouring code in each cell before writing there.** The cell you are
  editing already contains calls to the correct API for its own version — match them rather
  than importing the convention from the cell you just finished.
- **Compile every cell before reporting the fix done**, not just the one you edited. The
  failure is a clean `cannot find symbol` that names the exact file and line, which is the
  cheapest possible signal — free if you build all cells, wasted if you build one.

## Renaming or adding a skip reason / enum variant breaks every exhaustive switch

Adding a member to a closed enum `SkipReason` (or any exhaustive `switch`) is a workspace-wide
compile event. The compiler reports **one missing case per build**, so fixing only what the
error names costs one full build cycle per remaining switch. Before building, enumerate the
sites and patch them together:

```bash
grep -rn 'switch (reason)\|switch (a.type())\|switch (type)' \
  --include=*.java core/src mc-*/ | grep -v '/build/'
```

Also check the enum's own `appendReason(...)`-style label table and any per-cell
`reasonLabel(...)` helper: a new reason with no operator wording renders as an empty string
in a player-facing line, which is a silent regression at the exact moment the operator needs
the message. And when a test asserts `skippedCount(SOME_REASON)` for a row whose real
rejection now carries a *more specific* reason, fix the assertion to the specific one rather
than re-broadening the enum — the property under test is usually "this row was rejected",
which is what the skip list already records.


Do NOT rewrite `@since <old>`, changelog history, or prose describing past
behaviour. Those are historical facts. Only LIVE version values move; rewriting
the record to match the new number falsifies it.

## Auto-merging a multi-cell repo: union is right for additive entries, wrong for prose

When N cells each edit shared files (version catalog, `settings.gradle`,
README, AGENTS), a union resolution is correct for **additive** entries: new
catalog keys, new module `include` blocks, new profile branches. It is WRONG for
**prose and tables that replace**, and silently produces:

- a duplicated table row where a single row should list both loaders
  (`| 26.2 | Fabric |` plus `| 26.2 | NeoForge |` instead of one combined row)
- several contradictory sentences stacked about the same fact, including a stale
  pre-merge one naming a sibling worktree as the owner
- a **duplicate TOML key** in the version catalog, which fails the build outright
  - always re-parse a merged version catalog before building

Detection: after the merge, validate that structured files parse (TOML/JSON),
re-scan for residual conflict markers, then read the merged prose files end to
end rather than trusting a clean `git status`.
