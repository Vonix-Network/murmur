<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## When the owner says "finish it yourself", the parent becomes the only lane

An honest "nothing landed" report is the right first move and it is not the deliverable. Once the
owner says *finish it yourself*, **stop all children before the first edit** — a lane still running
against the tree you are about to edit is a second writer on one checkout, and its eventual commit
will either conflict or silently swallow your work.

### Prefer a handoff to a kill when the lane is still productive

"Stop the delegation" does not mean "kill it now". A child interrupted mid-edit can leave an
uncommitted tree that is partially coherent, and re-deriving its analysis costs the whole
discovery pass. When the owner asks you to take over — or when you decide to — steer it to a
clean stop instead, and only kill a lane that ignores that:

```text
WIND DOWN NOW — this is being handed to the parent. Do NOT start new work.
1. Finish only the atomic step you are in, then commit and PUSH the branch.
   Compiling-but-incomplete is acceptable; a broken uncommitted tree is not.
   If tests do not pass, name the failing tests — do not claim green.
2. Do NOT merge, deploy, or open a PR.
3. Do NOT clean up or delete your worktree — the parent reads it.
Then report: BRANCH + pushed sha, DONE+VERIFIED (test names, counts), REMAINING
(files, functions, line areas, enough to continue without re-deriving),
DECISIONS that constrain the finish (env vars, endpoints, shapes), and
UNVERIFIED/RISKS. Be specific and honest about what is not done.
```

Two properties make this work: the **pushed sha** gives you a real artifact to verify instead
of a self-report, and the **DECISIONS** field is what stops the parent from finishing the work
against a different contract than the child built to (a different env var name, JSON shape, or
route meaning). Ask for the decisions explicitly — a child will not volunteer the assumptions it
made without noticing them.

Then verify the handoff rather than trusting it: `git log -1 origin/<branch>`, re-run the suite
in a clean worktree of that branch, and read the code yourself. A handoff summary is a claim
about the branch; the branch is the evidence.

- `delegate_task(action='stop', subagent_id=…)` returns `interrupt_requested`, not stopped. Verify
  by listing and by checking that the tree is not still moving; a partial result still arrives
  later as a completion message, so do not wait for it before starting — just do not let it write.
- **Preserve its uncommitted tree as the starting point, not as the plan.** Read `git status` and
  the diff, decide what is salvageable, and continue from there. Discarding a stalled lane's edits
  to "start clean" throws away the only work that exists.
- **Do the work in vertical slices that each end in a commit**, and run the real gate after each
  slice. This is the same slice order as the partial-port recovery above; what changes is who
  executes it.
- Report commits and executable counts, never a new estimate. If the owner asks how long, answer in
  remaining work units and blockers; a fabricated wall-clock number after a stalled delegation is
  the least useful sentence available.
