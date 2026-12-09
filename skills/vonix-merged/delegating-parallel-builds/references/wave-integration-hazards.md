# Wave-integration hazards — seven failure modes that only surface at fan-out ≥ 5

Distilled from real VonixGuardian fan-outs (W2, W3, W4 waves, June–July 2026). Hazards 1–3 came out of W2 (6-subagent wave); 4–6 came out of W3 (14-subagent wave + fleet deploy); Hazard 7 came out of W4 (15-subagent wave). All are variants or extensions of the base pitfalls (#7a shared-registry writes, #2b/#2c silent subagent failures) with distinct signatures + fixes.

---

## Hazard 1: Shared-worktree branch-swap clobbering

**Scope:** wave has N > 2 subagents each owning their own feature branch AND all dispatch against a single `/root/DEV/<repo>`.

**Symptom:** while subagent A is mid-edit on `feature/w-A`, subagent B does `git checkout feature/w-B` — the working tree swaps out from under A. A's next `write_file` lands on B's tree, or B's next checkout clobbers A's edits before A commits.

**Field-report signal:** three of six W2 subagents (W2-01, W2-02, W2-03) independently reported "sibling subagents kept switching branches in the shared worktree" and each recovered by spinning up an isolated `/tmp/vg-w2-XX-wt` worktree mid-run. That's ~15 tool calls × 3 subagents = ~45 tool calls of pure friction, all preventable.

**Dispatch-time discipline — bake this block into every branch-owning subagent's `context`:**

```
Before ANY edits, isolate yourself in a dedicated worktree:
    cd /root/DEV/<repo>
    git worktree add -b feature/w<W>-<XX>-<slug> /tmp/<repo>-w<W>-<XX>-wt <base-commit>
    cd /tmp/<repo>-w<W>-<XX>-wt

Do ALL work in your worktree. Do NOT `cd` back to /root/DEV/<repo>.
Do NOT `git checkout` in the main repo — sibling subagents own it too.

When done, from your worktree:
    git push origin feature/w<W>-<XX>-<slug>
Then STOP. Parent will remove the worktree.
```

**Threshold:** apply when N > 2 branch-owning subagents dispatch simultaneously OR when any one subagent will do >5 write operations against tracked files. Under that threshold, shared worktree is fine.

**Parent-side cleanup between waves:**
```bash
git worktree list  # inventory
for wt in /tmp/vg-w*-wt; do
  git worktree remove --force "$wt" 2>/dev/null
done
```

**Reset the main repo's branch state.** After a wave, the main repo's HEAD lands on whichever subagent's branch got checked out last. Before the next wave dispatch, `git checkout <base>` in the main repo so subsequent subagents see a clean starting point.

---

## Hazard 2: `status=completed` + `summary=(empty)` + zero artifacts

**Scope:** any fan-out wave. Existing pitfalls #2b (`max_iterations` with mostly-done work) and #2c (`status=failed` with silent partial delivery) both assume SOME artifacts landed. This is the third case: none did.

**Symptom:** subagent returns `status=completed`, summary is a literal empty block `(empty)`, no branch pushed, no files written, no commits. Subagent claimed completion but did nothing.

**Field-report signal:** VonixGuardian W2-04 (2026-07-01). Task was to fix `GuardianSuggestions.ACTIONS` across 8 cells. Empty summary. `git branch -r | grep w2-04` returned nothing. `git status` in every worktree was clean. Subagent simply did not do the work.

**Hypothesis on cause:** the task was ambiguous about which cell files to touch (8 files, similar names, different loaders). Subagent either burned budget on discovery or got confused about scope and exited without editing.

**Fix — post-wave verification is NOT optional.** After every fan-out wave:

```bash
git fetch origin --quiet
git branch -r | grep -E "feature/wN-" | sort
# Expected count = N subagents dispatched. Missing branches = silent no-ops.
```

**Retry recipe: pre-computed exact scope in the retry context.**

The silent no-op almost always retries clean if you eliminate discovery from the subagent's job:

1. Parent does the ground-truth research on the main thread first — parse the file, list the exact accepted tokens, list the exact file paths, quote the exact code shape expected.
2. Paste ALL of that into the retry's `context` field as a `## Ground truth (pre-verified by parent — do NOT re-inspect)` block.
3. The retry then has zero discovery to do and can go straight to writing.

**Real recipe (W2-04 retry):** parent spent ~5 tool calls reading `QueryParser.java` + `ActionType.java` + one cell's `GuardianSuggestions.java` to inventory the exact accepted-token set (39 ActionType tokens + CP aliases `login`/`logout` + multi-alias `inventory` + 8 Category enum family names). Pasted that inventory verbatim into the retry context along with the 8 exact cell file paths. Retry succeeded first try, no discovery burn.

**Rule of thumb:** if the first dispatch produced a silent no-op, the retry MUST have ≥50% more context than the original — specifically pre-computed ground truth. Same prompt back → same empty summary.

---

## Hazard 3: Parallel edits to CHANGELOG.md `## [Unreleased]`

**Scope:** any fan-out wave in a project with a Keep-a-Changelog-style `CHANGELOG.md`. Every well-behaved subagent adds an entry under `## [Unreleased]`. Every merge into the integration branch produces a text conflict in that exact section.

**Field-report signal:** VonixGuardian W2 integration. 5 successful subagents all wrote CHANGELOG entries. Sequential integration merges into `integration/v1.1.6` produced 4 CHANGELOG conflicts, all in the same `## [Unreleased]` section, all fixed by the same Python union-merge script.

**Three fix options — pick one at wave-design time:**

### Option 1: Per-task changelog fragments (recommended for waves of 5+)

Each subagent writes to `.changelog/next/<task-slug>.md` — a per-task file, no shared writes. Parent runs a fragment-merger at wave-integration time that concatenates fragments into `CHANGELOG.md` under `## [Unreleased]`, sorts by canonical section order, and deletes fragments.

This is the `towncrier` / `scriv` pattern; battle-tested in Python + Rust ecosystems.

### Option 2: CHANGELOG-owner subagent

Add an extra subagent to the wave whose ONLY job is to compile the CHANGELOG entry from all sibling commit messages after they push. Costs one subagent budget but removes all cross-subagent conflicts.

Downside: this subagent must run AFTER the others, so it's not truly parallel. Only justified when the CHANGELOG has non-trivial cross-referencing (e.g. release notes with feature-groups).

### Option 3: Parent-only CHANGELOG writes (recommended for one-off waves)

Explicitly tell subagents in the dispatch context:

> Do NOT touch `CHANGELOG.md` — parent will consolidate all wave entries after integration. Include your CHANGELOG-worthy summary in your commit message body under a `## Changelog:` header.

Parent then greps commit messages and writes CHANGELOG once at the end.

**Which to pick:**
- Option 1 for standing waves (Rust/Python projects that already use towncrier).
- Option 3 for one-off Java/JVM fan-outs where the changelog format is Keep-a-Changelog markdown and there's no fragment tooling.
- Option 2 rarely justified.

### Fallback recovery when it happens anyway

Python union-merge script at `scripts/changelog-union-merge.py` (see that file). Walks all `<<<<<<< / ======= / >>>>>>>` blocks in `CHANGELOG.md`, splits each side by `### <section>`, concatenates same-named sections, emits in canonical Keep-a-Changelog order (Fixed → Added → Changed → Removed → Deprecated → Security → Test infra). ~30 lines, idempotent, safe to re-run on stacked conflicts.

Usage:
```bash
python3 scripts/changelog-union-merge.py  # in-place fix of CHANGELOG.md
git add CHANGELOG.md && git commit --no-edit
```

---

## Hazard 4: Union-merge script wrecks Javadoc-adjacent code conflicts

**Scope:** any wave where the CHANGELOG union-merge script (Hazard 3) is used as a template for other files. Tempting because the script also handles the shape "both branches added new stuff after a shared context line" — until the file is Java (or any language with paired open/close delimiters like `/**` … `*/`, `<!--` … `-->`, `#[cfg(…)]` … `]`).

**Symptom:** union-merge produces syntactically broken output. Compile fails with cryptic errors like `illegal start of type` or `<identifier> expected` pointing at the middle of what looks like a docstring or attribute.

**Field-report signal (VonixGuardian W3 integration, 2026-07-01):** three separate merge conflicts hand-run through the CHANGELOG union script produced this exact class of failure:
- Two branches each added a new interface method after `long purge(QueryFilter)`. Both new methods started with `/**` — the shared `/**` at the anchor. Union script kept the shared `/**` once and dropped one branch's own `/**` opener → the second method's Javadoc body appeared as free-standing tokens.
- A CHANGELOG entry inside a code fence (```` ```java ```` block) got union-merged, leaving `` ``` `` inside a `## Added` bullet mid-list → markdown renderer breakage.
- A double-`/**` orphaning where the pre-conflict `/**` was preserved by both sides — output had `/**\n    /**` back-to-back before a method Javadoc.

**Fix — Java/etc. conflicts are ALWAYS hand-resolved:**

```bash
# After a merge produces conflicts, categorize BEFORE reaching for the script:
git diff --name-only --diff-filter=U
```

- **Markdown-only conflicts** (`CHANGELOG.md`, `README.md` pure prose): script is safe.
- **ANY file with paired delimiters** (`.java`, `.kt`, `.rs`, `.ts`, `.py` docstrings, `.md` containing code fences): resolve BY HAND via `patch` tool with explicit `<<<<<<< / ======= / >>>>>>>` markers as `old_string`. Never run the union script.

**Signature to remember:** the union script assumes text is a flat list of independent lines. Any language where a line's meaning depends on unclosed context above it (`/**` on line N implies "everything below is Javadoc until `*/`") violates that assumption.

---

## Hazard 5: Record/struct/enum widening produces test-only breakage across parallel branches

**Scope:** waves where multiple subagents add fields to the same record/struct/enum type. Each subagent updates the ONE test file they touched; the other subagents' test files still use the old constructor arity.

**Symptom:** integrated tree fails `compileTestJava` (or equivalent) even though every source branch compiled AND every source branch's tests passed. Errors point at test files the failing branches never touched.

**Field-report signal (VonixGuardian W3 integration, 2026-07-01):**
- W2-06 grew `GuardianConfig.Actions` from 14 fields to 18 (added `entityBlockChangeCoalesceWindowMs`, `entityBlockChangeMaxTracked`, `entityChangeAllowlist`, `entityChangeLogAllEntities`). W2-06 updated its own tests. W3-B1's `GuardianReloadTest` (written against the 14-field shape) never merged with W2-06's changes until integration.
- W3-B4 grew `GuardianConfig.Purge` from 2 fields to 4 (added `autoPurgeSeconds`, `autoPurgeTime`). W3-B1's tests broke identically.

Both breakages surfaced ONLY at integration-merge time; individual PR builds were green.

**Fix — main-thread sequencing for widening changes:**

If a wave will grow a shared record, that widening MUST happen on the main integration branch BEFORE the fan-out subagents dispatch. Then each subagent forks from the widened base and their tests use the new arity.

```
# WRONG (produces the breakage):
main = tip
subagentA dispatches from main, widens Actions, adds test  → branch A
subagentB dispatches from main, uses old Actions in test    → branch B
integration merge: compileTestJava fails on B's test

# RIGHT:
main-thread edit: widen Actions to 18 fields, land on integration/vN
subagentA dispatches from integration/vN, adds test with 18-field shape
subagentB dispatches from integration/vN, adds test with 18-field shape
integration merge: green
```

**Detection at wave design:** if any subagent's `context` includes "add field to <record>" or "extend <enum> with new constant", that subagent is a widening-writer. Either sequence it before the fan-out, or explicitly instruct EVERY other subagent to update `<TestFileX>`, `<TestFileY>`, `<TestFileZ>` with the new arity.

**Recovery when it happens anyway:** grep for the record's constructor across `**/src/test/**`, mass-`patch` each broken call site with the new arg count. `~5-15 min` of parent-thread fixes; the alternative (re-dispatching subagents to update sibling test files) is more expensive.

---

## Hazard 6: External tooling assumes a jar-naming convention the mod build doesn't produce

**Scope:** any wave that ends in a `fleet_deploy` / `sftp_deploy` / CurseForge-upload step after subagents produce distributable jars.

**Symptom:** deploy step fails with "no jar in <dir> matches <pattern>". Jars exist and are correctly built; they just don't match the deploy tool's expected filename regex.

**Field-report signal (VonixGuardian W3 fleet deploy, 2026-07-01):** `fleet_deploy.py` (Vonix ptero skill) expects `<stem>-<loader>-mc<MC>-<ver>.jar` (VSU convention). VG's build produces `<stem>-<loader>-<MC>-<ver>.jar` (no `mc-` prefix). Dry-run failed with "no jar matches vonixguardian-forge[-mc1.20.1]-1.1.7.jar" despite the jar being present as `vonixguardian-forge-1.20.1-1.1.7.jar`.

**Two fixes:**

1. **Symlink at dist-time** (recommended, non-destructive):
   ```bash
   cd dist/vN.N.N && \
   for jar in <stem>-*-*.jar; do
     mc=$(echo "$jar" | grep -oP '\d+\.\d+(\.\d+)?' | head -1)
     loader=$(echo "$jar" | grep -oP '(forge|neoforge|fabric)' | head -1)
     ln -sf "$jar" "<stem>-${loader}-mc${mc}-<VER>.jar"
   done
   ```
   Preserves the original filename (which may already be on CurseForge / GitHub releases), adds a symlink the deploy tool accepts.

2. **Fix the build's artifact rule** (cleaner long-term): update `mc-<ver>/build.gradle` to name jars with the `mc-` prefix. Coordinate with any external systems that consume the old name.

**Detection at wave design:** any wave whose final step is a "deploy jar to fleet" step should include a naming-convention sanity check in the wave plan. Grep the deploy tool's regex, list the wave's expected output filenames, confirm match BEFORE dispatching subagents to build.

---

## Hazard 7: Coordinated-disjoint edits to a shared file — the "adjacent section" pattern

**Scope:** waves where the wave designer *knows* two or more subagents will touch the same file, and deliberately assigns each subagent a disjoint section (different function, different `.then(literal(...))` branch, different JSON array element) so 3-way merge handles the collision.

This is DIFFERENT from Hazard 5 (widening a shared record) — no shared schema is being mutated. It's DIFFERENT from Hazard 3 (CHANGELOG) — the sections are structurally distinct, not both writing to `## [Unreleased]`. This is the *intentional* case: same file, coordinated non-overlapping edits.

**Common instances:**
- **JSON array append** — one subagent creates `{ "mixins": [] }`, later subagents append entries to that array. Text-level 3-way merge on `[ "A" ]` vs `[ "B" ]` starting from `[ ]` produces a conflict every time even though semantically they compose.
- **Command tree branches** — Brigadier `.then(Commands.literal("foo"))` blocks in the same `register()` method. Each subagent adds a different literal but they all edit the same `register()` body.
- **Enum/list appends** — `PermissionNode` entries, `SAFE_KEYS` whitelists, `ActionType` values. Each subagent appends a new constant. Same-line diffs on the closing `}` or `);`.
- **`mods.toml` `[[mixins]]` blocks** — declarative TOML additions.

**Symptom:** Every merge after the first produces a conflict at the append site. 3-way merge is not smart enough to recognize "both sides added a new list element" as a composable operation. You end up hand-resolving N-1 conflicts for N subagents on a file that was *designed* to compose.

**Field-report signal (VonixGuardian W4, 2026-07-01):** Wave of 15 subagents. Six of them (W4-04, W4-05, W4-06, W4-07, W4-10, W4-11, W4-13) touched files with the disjoint-section pattern:
- W4-04/W4-05 created `vg.mixins.json` files with `"mixins": []`; W4-06/W4-07 appended entries.
- W4-10 added `.then(Commands.literal("teleport"))` to `GuardianCommands.java`; W4-11 added `.then(Commands.literal("give"))`; W4-13 added `.then(Commands.literal("config"))`. All three edit the same `register()` method body, 8 cells each = 24 disjoint-block edits.
- W4-10/W4-11/W4-13 each also appended one entry to `PermissionNode.java`.

I dispatched this expecting 3-way merge to handle it and pre-warned in each subagent's context that "coordinate with W4-XX in review — disjoint blocks, merge should be clean." The optimism is wrong at scale: git's line-based 3-way merge conflicts on every append.

**Three fixes — pick one at wave-design time:**

### Option A: Serialize the offending subagents (safest)

Chain them: W4-10 runs first, pushes; W4-11 rebases onto W4-10's tip, adds `give`, pushes; W4-13 rebases onto W4-11's tip, adds `config`, pushes. Each rebase is trivial because it sees a clean file state.

Cost: loses parallelism for those specific subagents. Fine when 2-3 collide; painful when 6+.

### Option B: Ownership-splitter pre-wire (recommended for large waves)

Parent, on the main integration branch BEFORE dispatch, edits the shared file to insert **empty labeled placeholders** for each downstream subagent:

```java
public void register(...) {
    dispatcher.register(Commands.literal("vg")
        // W4-10 teleport goes here
        // W4-11 give goes here
        // W4-13 config goes here
        .then(existing.foo())
    );
}
```

Then each subagent replaces its exact placeholder comment with its block. 3-way merge sees three subagents each modifying a *different line* — no conflict.

Same technique for JSON: pre-write `{ "mixins": [ /* W4-06 */, /* W4-07 */ ] }` as literal comment placeholders, subagents replace their marker with a real entry.

Pre-wire cost: ~5 minutes of parent thread work. Integration savings: zero conflicts across the whole coordinated group.

### Option C: Fragment-then-assemble (like changelog fragments)

Each subagent writes to a per-task fragment (`.wave/commands/teleport.snippet`, `.wave/commands/give.snippet`), parent runs an assembler at integration time that stitches fragments into the target file.

Overkill for one-time waves but justified when the pattern repeats across many waves in a project. Only reach for this if the same file collides on wave after wave.

### Which to pick

- **≤3 colliding subagents, ≤10 total wave size:** Option A (serialize). Cheap and simple.
- **≥4 colliding subagents OR ≥12 total wave size:** Option B (placeholders). This session should have used Option B.
- **Standing repeat pattern (every wave touches same file):** Option C.

**Dispatch-time discipline — the pre-wire block, when using Option B:**

Parent MUST include in each colliding subagent's context:

```
The file <path> has a placeholder comment `// <YOUR-TASK-ID> <slug> goes here`
inserted by parent's pre-wire commit <SHA>. Replace EXACTLY that line with your
implementation. Do not touch any other placeholder — sibling subagents own those.
Do not remove sibling placeholders even if adjacent.
```

**Detection at wave design:** enumerate every subagent's file list. Any file appearing in ≥2 subagent lists is a coordinated-disjoint candidate. Classify:
- Widening a schema → Hazard 5 (sequence widening first).
- CHANGELOG.md → Hazard 3.
- Everything else → Hazard 7 (this section). Apply Option A, B, or C.

---

## Hazard 8: Sequential-number namespace race (migrations, ordinal files)

**Scope:** any wave where 2+ subagents each create a NEW file whose name must be the "next number" in a monotonic sequence — DB migrations (`00NN_*.sql`), ordered fixtures, numbered ADRs, sequenced cron slots. There is NO shared file to clobber (Hazard 7), and no shared schema to widen (Hazard 5) — each subagent writes its OWN new file. The collision is in the NUMBER, not the file contents.

**Symptom:** two subagents both read "highest existing migration is 0017" and both create `0018_*.sql`, OR one leaves a gap (creates `0019`, the sibling creates `0018`, a third references a `0019` that was never used). At integration you get either two files claiming the same ordinal (one silently wins the apply order) or a non-contiguous sequence with a phantom number some code path references.

**Field-report signal (Tectonic Agents, 2026-07-13):** a 4-subagent wave — per-agent model column, SSH targets, shared-KB — each needed "the next migration." They independently produced `0018` (model), `0020` (shared-kb), and a task that *referenced* `0019` which was never created. When the SSH/SFTP task was later re-dispatched, its context had to explicitly say "highest existing is 0020; `ls control-plane/migrations/` and pick the next free number after the highest — 0019 was skipped." Without that, it would have re-collided on 0018 or re-used the phantom 0019.

**Fix — assign ordinals at wave-design time, not by subagent discovery:**

The parent knows the wave's full membership, so the parent assigns each ordinal-file subagent its EXACT number up front and bakes it into the context:

```
Your migration file is EXACTLY control-plane/migrations/0021_ssh_targets.sql.
Do NOT scan for "the next number" — sibling subagents in this wave own 0018,
0019, 0020. Use 0021 and nothing else.
```

For a wave of K ordinal-creators starting from existing-max M: subagent i gets `M+i`. Pre-list the full assignment in the plan doc so there are no gaps and no dupes.

**Detection at wave design:** any subagent whose deliverable is "a new migration / numbered file" is an ordinal-creator. If ≥2 exist in one wave, the parent MUST pre-assign. A single ordinal-creator can safely discover its own number (no race), but even then prefer explicit assignment so a re-dispatch (after a transient failure) doesn't re-scan a now-changed tree and pick a different number.

**Recovery when it happens anyway:** renumber the colliding/gapped files on the main thread before commit (`git mv 0018_b.sql 0019_b.sql`), grep the codebase for any hardcoded reference to a phantom number, and verify the full sequence is contiguous + each applies in order against a live throwaway DB (`for f in $(ls migrations/*.sql | sort); do psql -f $f; done`).

---

## Hazard 9: Generated-identifier length cap + template-vs-derived-name mismatch

**Scope:** any build (fan-out OR main-thread) that DERIVES a system identifier from a user/tenant value — an OS username, a DB role, a k8s object name, a container name, a systemd instance — AND separately templates that same identifier somewhere else (a `User=` line, a mount path, a label selector). Two independent bugs that travel together and neither is caught by build/test.

**Bug 9a — the length cap.** The derived name has a hard OS/platform limit the naive `prefix + value` formula can exceed. Linux usernames cap at 32 chars; k8s labels at 63; many DB identifiers at 63. Real session (Tectonic Agents, 2026-07-13): renaming the per-tenant OS user from `tecton-<slug>` to `tectonic_<slug>` looked trivial, but slugs validate up to 32 chars and `tectonic_` is 9 → up to 41, over the 32 cap. `useradd` would fail at provision time for long slugs — invisible until a real long-slug tenant onboards. **Fix:** cap the derived portion and, when truncating, append a short deterministic hash so two different long values can't collide onto one identifier (which would MERGE their data — a security bug, not just an error):

```python
prefix = "tectonic_"; budget = 32 - len(prefix)
if len(slug) <= budget: return f"{prefix}{slug}"
h = hashlib.sha256(slug.encode()).hexdigest()[:6]
return f"{prefix}{slug[:budget-7]}_{h}"   # stays <= 32, collision-safe
```

**Bug 9b — template vs. derived mismatch.** The same identifier is produced two ways: a static template (`User=tectonic_%i` where `%i` is the raw slug) AND a code function (`_svc_user(slug)` that truncates+hashes). For short slugs they agree; for a truncated/hashed slug the template `tectonic_%i` does NOT match the actual `useradd`'d name → systemd runs the unit as a non-existent user, or worse, a different user. **Fix:** when the derived form can diverge from the template, don't rely on the template — have the provisioner write an authoritative per-instance override (a systemd drop-in `[Service]\nUser=<resolved>`) so the two can never disagree. Generally: a derived identifier must have ONE source of truth; if a template and a function both compute it, the function wins and must be materialized wherever the template is used.

**Detection:** any commit that changes an identifier-derivation convention (`_svc_user`, role-name builder, label builder) is a Hazard-9 candidate. Check (1) can `prefix+max_input` exceed the platform cap? (2) is this identifier ALSO produced by a static template elsewhere (`grep` the prefix across systemd units, k8s manifests, IaC)? Prove 9a with a sanity assert over `["short", "a"*max_len]` → all ≤ cap; prove 9b by confirming the template and the function produce identical output for the same input, or that a drop-in overrides the template.

---

## WeedMeister standing preference: one-big-wave for development

For **development / feature work / large changes** (not deploys), WeedMeister prefers ONE large fan-out wave over splitting into a safer sequence of smaller waves. Rationale: wall-clock throughput. He accepts the higher integration-conflict risk in exchange for finishing in one batch instead of chaining N smaller ones with idle time between.

Applies to: feature waves, bug-fix waves, refactoring waves, doc-refresh waves.

Does NOT apply to: fleet deploys (still canary then fanout with player-safety announces).

When offering scope options for a dev wave, DEFAULT to the biggest-single-wave option. Only mention smaller-wave alternatives as a fallback. Don't ask "1 wave or 2 waves?" — assume 1 wave unless he explicitly says otherwise.

The dispatch discipline (Hazards 1-6 in this file) still applies — bigger wave means MORE careful pre-wire, MORE explicit file ownership, MORE ground-truth in each subagent's context, MORE pre-computed collision avoidance. The one-wave default does not relax the hazards; it demands sharper wave design.

---

## Combined pre-dispatch checklist for waves of 5+

Before firing `delegate_task` with `tasks=[...]` of length ≥ 5, verify:

- [ ] Each subagent's `context` includes the shared-worktree isolation block (Hazard 1).
- [ ] CHANGELOG strategy chosen and communicated (Hazard 3, options 1/2/3).
- [ ] Ground-truth inventory prepared for each subagent so scope is unambiguous (Hazard 2 prevention).
- [ ] Post-wave verification plan: `git fetch && git branch -r | grep feature/wN-` before declaring the wave done.
- [ ] Parent-side worktree cleanup script ready.
- [ ] Base commit named explicitly in each subagent's context (so `git worktree add -b <br> <path> <base>` has a concrete SHA).
- [ ] Non-Markdown conflicts flagged as HAND-RESOLVE ONLY (Hazard 4).
- [ ] Any record/struct/enum widening sequenced onto integration BEFORE fan-out (Hazard 5).
- [ ] Downstream deploy-tool jar naming confirmed against build artifact names (Hazard 6).
- [ ] Files touched by 2+ subagents identified; strategy chosen per Hazard 7 (serialize / placeholder pre-wire / fragments).
- [ ] Ordinal-file creators (migrations / numbered files) identified; if ≥2, parent PRE-ASSIGNED each exact number (Hazard 8) — no subagent scans for "the next number".
- [ ] Any commit changing an identifier-derivation convention (OS user, DB role, k8s/label name) checked for the platform length cap + a truncation hash, AND for a static template that computes the same id a second way (Hazard 9).
