<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Commit incrementally, or lose hours to one bad minute

Three lanes in one session reached ~970 combined tool calls with **zero commits** between them —
6+5+3 uncommitted files, the whole workstream resting on one process lifetime. Put it in every
brief as a standing instruction: bank each coherent step as its own commit, not one at the end.
The cost is trivial; the alternative is a provider hiccup erasing hours.

### Report commits, not activity — and intervene before the budget runs out

An instruction in the brief is not enforcement. Observed across four concurrent lanes in one
session: +1,742, +1,047, +437 and +2,603 lines written, **every lane at zero commits**, all four
stopping when their turn budget ran out. Nothing was lost only because the parent banked the work
by hand afterwards.

Two monitoring habits caused the miss, and both feel like diligence:

- **Watching CPU as liveness.** Three lanes sat at `0.0 %` CPU for eighteen minutes while
  genuinely working — a headless worker spends its time awaiting remote inference. Low CPU is
  neither progress nor a stall; see the session-activity diagnosis above before classifying.
- **Watching file counts as progress.** A dirty-file count climbing is *risk*, not delivery. It
  is the number that predicts how much is lost if the process dies.

So the status line you report, and the trigger you act on, is **commits**:

| Signal | Meaning | Action |
|---|---|---|
| commit count rising | real artifact banked | verify it, keep going |
| dirty climbing, commits flat | work at risk | **steer: "commit the coherent increment now"** |
| dirty high + near a turn/time ceiling | about to lose it | interrupt and require a commit |

Set the intervention threshold explicitly rather than watching a clock. A lane past ~15 dirty
files with zero commits is one provider hiccup from losing everything it has; a direct steer to
commit-and-continue costs one turn and converts unsalvageable work into reviewable work. Do not
wait for the run to end cleanly — these runs usually end on the budget, not on completion.

Corollary for a solo worker the same as for a wave: a monitoring loop that samples CPU, process
liveness, and dirty counts without ever checking `git rev-list --count <base>..HEAD` is not
monitoring. If the watcher never mentions commits, it is measuring the wrong thing.
