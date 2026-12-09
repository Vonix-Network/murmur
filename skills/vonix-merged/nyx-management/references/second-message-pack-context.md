# The 2nd message answers with another pack's documentation

Shipped failure (2026-11-14 23:23, live session `7d5855bd0f35`, `#ask-nyx`):

```
Summarize your knowledge in Tensura   -> 6 tools, correct answer
Quests                                -> 0 tools, "The documentation you
                                         linked is for Integrated Boogaloo,
                                         not Tensura"
```

Three distinct defects. Fixing only one leaves the symptom.

## Defect 1 — the pack was missing from `grounding::PROJECTS`

`PROJECTS` in `crates/nyx-agent/src/grounding.rs` is the *only* place the
pipeline can learn a pack name. A live server absent from that table is invisible:
`named_projects()` returns nothing, so the conversation has **no pack context at
all** — follow-ups cannot inherit scope, replies are never scoped to it, and the
cross-pack guard has nothing to compare against.

Tensura had been live since that morning and was not in the table
(`grep -oE 'slug: "[a-z0-9-]+"' ... | 11 slugs`, none of them tensura).

**Check this first on any "Nyx won't talk about <new server>" report:**

```bash
ssh vps 'sudo -u postgres psql -d venary_prod -tAc "select name from mc_servers order by name"'
grep -oE 'slug: "[a-z0-9-]+"' crates/nyx-agent/src/grounding.rs   # compare
```

A new server needs its `Project` entry (name, slug, aliases, `is_server`) in the
same change that launches it.

## Defect 2 — the prefetch ran before context was known

Order was: prefetch → build transcript → derive `context_projects`. So a bare
follow-up was searched **corpus-wide**, the top hits belonged to whichever pack
the ranker favoured, and those hits were injected as `CURATED_WIKI_CONTEXT` —
which the model then cited faithfully. It was not hallucinating; it was reading
evidence that the pipeline handed it.

Fix: resolve context FIRST (history, newest first, user **and** assistant turns),
then

- a bare follow-up in a scoped conversation skips the prefetch entirely
  (`grounding::is_bare_followup`), and
- any prefetched hits are filtered to the packs under discussion
  (`grounding::restrict_hits_to`). **Hits about an unrelated pack are dropped, not
  injected** — returning the unfiltered set when nothing matches re-creates the
  exact leak.

A subject-only fragment from a **fresh** user (`"Quests"`, no history) is also not
prefetched (`is_contextless_fragment`), so a new user is asked which pack instead
of being handed another pack's task book. That check must exclude messages with
their own interrogative opener (`how …`, `what …`, `where …`, `list …`) or a real
question like "How do I get magic ore" gets swallowed — measured as a test failure
on the first attempt.

## Defect 3 — a blank answer threw away the turn's evidence

A 7-tool turn on an 86k-token transcript returned **empty content**, and the player
got the generic "I couldn't pull a confident answer together" while the tools had
already produced the answer. The existing forced-answer pass re-asked with the same
huge transcript and came back blank again.

Fix: when the answer is blank AND `tool_evidence` is non-empty, retry once on a
CONDENSED transcript — persona + the gathered tool results (capped ~2500 chars each)
+ the question. That is ~5k tokens instead of 86k. Guard it on the blank answer so
normal turns are untouched.

## Verify by replaying two turns, and take the BEFORE baseline

The bug needs turn 1 to establish the pack and turn 2 to misattribute it. One-turn
tests cannot see it.

```
turn 1: "Summarize your knowledge in Tensura"
turn 2: "Quests"
```

Assertions that discriminate: turn 2 must not contain `integrated boogaloo`, must
not contain `documentation you linked`, must not abstain, and must still contain
both `tensura` and `quest`.

**Use a unique `user_id` per probe run.** A reused id inherits the previous run's
session, so turn 1 starts with context it should not have and the probe reports a
false failure. This cost a cycle: the live service looked broken when only the
probe was polluted.

Measured BEFORE (deployed binary): bug reproduced in one run. AFTER: ALL PASS on
two consecutive live runs, with turn 2 calling 5-6 tools.

## Related trap from the same session

`reason=empty` in `turns-admin.jsonl` with `completion_tokens` at the cap and a
huge `prompt_tokens` is the reasoning-budget failure, not a knowledge gap. Check
`prompt_tokens` on the row before blaming retrieval.
