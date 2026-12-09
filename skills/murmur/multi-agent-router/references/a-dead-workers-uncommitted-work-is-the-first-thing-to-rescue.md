<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## A dead worker's uncommitted work is the first thing to rescue

A lane that runs for hours and dies with everything uncommitted has lost the work unless you bank
it, and the window closes the moment anything else touches the tree. Order of operations:

0. **First establish whether it is actually incomplete.** A worker killed by a provider error
   mid-pass often died *after* finishing its edits — the 402 or timeout lands on the report, not on
   the work. Read the tail of its log for how far it got, then run the compile and the suite before
   assuming partial. A tree that compiles clean and passes every suite is finished work that
   happened to be uncommitted, and labelling it "partial" sends a successor to redo it.
   - Log says it was still reading/designing → genuinely partial, follow the steps below.
   - Log says it was writing the report, or its last edits are already in the tree → verify, then
     commit as **completed**, not as a checkpoint.
   The commit message must state which it is, and why: "authorised recovery of work in flight" and
   "checkpoint, not accepted, N tests failing" are different claims that a future reader will act
   on differently.
1. `git status --short` and `git diff --stat` — establish what actually survived.
2. `cargo check -p <crate>` (or the language equivalent) — is it even coherent?
3. Run the crate's tests and **record the exact failing tests**. An interrupted implementation
   leaves its own feature failing; that is expected, not disqualifying.
4. Commit as a **checkpoint explicitly labelled not-accepted**, naming the failing tests and why,
   and push it to a branch so it exists off the machine.
5. Only then re-dispatch, telling the successor to *continue from the checkpoint*, not restart.

Do not quietly re-dispatch from zero: hours of worker context cannot be recovered, and a successor
that restarts re-derives the same half-design and may fail identically.

### A turn ceiling is not a completion, and the wave's real output is what survived

A lane can stop because it hit its budget, not because it finished — and the
two look identical in the transcript. Observed across sixteen lanes: every one
ended with `end status`, most had written code, **none had committed**, and the
whole wave's deliverable rested on the parent noticing before anything else
touched the tree.

So budget the *whole lane*, not the task: a lane needs turns for discovery,
editing, the compile cycle it is not allowed to run itself, and the commit. A
brief that spends the budget on a seven-defect scope delivers zero defects. One
defect per lane is the shape that survives a ceiling.

When a wave is cut off mid-flight, the parent's recovery order is fixed:

1. **Rescue uncommitted work first**, before diagnosing, before re-dispatching.
   `git status --porcelain` and `git diff --stat`; commit it labelled honestly
   ("preservation, not reviewed, not compiled" is a different claim from
   "complete"). One rescued wave carried ~1,900 lines of new code.
2. **Compile it.** Cross-lane contract disagreements only surface here.
3. **Fix the collisions yourself** rather than re-dispatching a wave at a tree
   that does not build.
4. **Then** re-dispatch only what genuinely did not land.

Re-dispatching onto a broken tree multiplies the merge problem by the lane
count — every new lane inherits a codebase no one has proven compiles.

A completed transcript (`final | end status=…`) proves the lane *stopped*, not that it
committed or wrote its report. So a finished wave is the moment to check three things in
this order, not to celebrate:

1. `git status --porcelain` — uncommitted work is at risk and outranks every report.
   **Commit and push it before anything else**, labelled honestly: "checkpoint, not
   accepted, not compiled" is a different claim from "completed".
2. `git rev-list --count <base>..HEAD` — commits actually banked.
3. Per-lane reports, as the weakest signal of the three.

**Put "commit before you finish" in the brief as a hard instruction**, not an
aspiration: *"If you are running low on turns, commit what works and report partial. An
uncommitted fix is worth zero; a committed partial is worth something."* Otherwise lanes
spend their last turns writing prose about work they never saved.

### Verify lane state from the tree before re-dispatching, never from reports

Re-dispatching a wave on the basis of missing reports wastes a full round: most of those
lanes did their work and simply never wrote the document. Build a **per-lane verified
state table by grepping the artefact**, one row per item, before spending a single
dispatch:

```bash
printf 'L17 skip-reason : '; grep -c 'CLICK' path/to/the/plan/File.java
printf 'L20 batch refs  : '; grep -c 'batch' path/to/UndoStack.java
printf 'L24 stale claim : '; grep -c 'glass blocks' docs/USAGE.md
```

A count of `0` where a fix should be, `2` where a stale claim should be removed, or a file
that exists but that nothing references, is the only evidence of state that survives a
lane dying before its report. Put those findings **into the successor brief as a state
table** — *"L18 DONE, L28 DONE, L19 PARTIAL, L17 NOT DONE"* — so re-dispatched lanes skip
finished work instead of redoing it, and so a partial lane is told to continue rather than
restart.
