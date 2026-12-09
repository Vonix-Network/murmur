<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## An audit mandate is not an item list — hand over the bar, not your inventory

When the owner says **"review and fix the whole codebase"**, **"get it production ready"**, or
**"make sure X is release ready"**, they are transferring a judgement, not commissioning your
backlog. The distinction is the difference between a product that satisfies the owner and one
that satisfies the parent's imagination.

**The failure mode is subtle because a good checklist feels like rigor.** Keyword scans, diffs
against reference implementations, and a live review each find real defects — and every one of
them only finds what it was pointed at. Handing that list to a capable model yields faithful
work on a mediocre scope: it finishes your inventory, reports green, and the gaps nobody named
ship. Observed twice in one session on the same codebase, because "fix these 13 items then
build these features" was reworded into a "release readiness" brief that still carried the same
enumerated items underneath.

The enumeration instinct also fights the rule above. **Enumerate when something must survive
unchanged; do not enumerate when you want judgment.** The two are opposite briefs:

| Brief type | Content | Correct worker behaviour |
|---|---|---|
| Change one thing safely | exact files, ids, byte-identical ports | comply literally, report diffs |
| Make a product shippable | the bar, the constraints, and *examples* | judge, delete, push back |

### Write the open mandate like this

1. **State the bar in the owner's terms, as a testable predicate.** "A stranger could be given
   this and it would not lie to them, lose their work, or expose them." Three failure modes
   beats any adjective set, and the worker can check itself against it.
2. **Name the constraints and nothing else.** Gates stay honest (baseline counts, never edit a
   test to pass); no deploy unless authorised; preserve what is good (design language, licensing,
   surface behaviour); repo scope boundaries. Everything outside that list is theirs.
3. **Label any prior findings as examples, explicitly and in the brief itself.** *"Everything
   below is only an example of the kind of thing you might find. It is not the scope."* Without
   that sentence the list reads as a work order no matter how it is framed.
4. **Require a written judgement before the work.** Ask for their assessment of what release
   readiness means for *this* product, with severity and evidence, **plus what they consider out
   of scope and why that is defensible.** The out-of-scope section is the tell: a worker that
   only adds items has not judged, it has transcribed.
5. **Invite disagreement with your own items.** *"If something I listed is genuinely not a
   problem, say so and explain why."* A worker that silently performs your list is being agreeable,
   not useful.
6. **Ask for one thing nobody in the conversation has mentioned.** That is where the value is —
   the defect classes steering cannot find: a capability that exists, is advertised, and silently
   refuses; machinery built and never wired; a data model that cannot carry what the surface
   implies.

### Do not seed a fresh reviewer with your own findings, even as "do not re-report"

A de-duplication list is still an anchor. Handing four fresh-context reviewers
thirteen specific defects marked *"do not re-report these"* tells them what kind of
thing to look for and caps the class at your inventory — they will confirm your list
and pad it, not sweep the space. If the list must be shared so they do not waste
budget, say **what class** was already found, never the instances:

| Bad (anchors) | Good (preserves independence) |
|---|---|
| "Already found: theme secondary is 1.19:1; row omits world; `#verbose` unread by any renderer; …" | "Output-layer legibility, content and interactivity were already examined by the parent. Do not duplicate that pass; your value is in areas a source-reading parent would systematically miss." |

A reviewer that is told the answer cannot find a better question. The same logic
applies to naming the audit areas: *"audit A, B, C, D, E"* is a partition, which is
fine when the partition is genuinely exhaustive and is a cage when it is not — pair
every partition with an explicit "and anything outside these that you judge
material."

### The richer the worker's context, the wider you can open the mandate

A worker that has spent an hour inside the product reviewing it live will find things no scan
can. Give it the bar and get out of the way. A cold worker with no context still needs the
enumerated pins — opening the mandate for it just produces an expensive rediscovery.

### Correcting a brief mid-flight does not restart the run

**A restated complaint is a superseded brief.** When the owner re-describes the
problem while a swarm is running ("that's not it — I don't like the answers at all",
"why would we allow X?"), the reviewers are now answering a question that has been
withdrawn. Their output will be accurate about the old framing and useless against
the new one. Two honest moves: steer them with the new framing if they are still
making tool calls, or let them finish and treat their reports as *background* while
you re-dispatch against the corrected question. Do not present the in-flight results
as an answer to the owner's newer, sharper complaint — say plainly that the round
predates the correction.

If the scope changes materially after dispatch, the running worker is answering a question the
owner has withdrawn. A correction file left in the parent's workspace is **not a delivered
steer**; it must reach the live worker's next turn, or the worker must be checkpointed and
relaunched against the corrected brief. Resume flags also fail in ways that look like success:
`--resume <id>` combined with a prompt-file can exit without advancing the session at all, so
confirm the session's event count actually moved before reporting the correction delivered.
