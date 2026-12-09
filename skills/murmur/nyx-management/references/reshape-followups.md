# Reformat follow-ups: answer from the conversation, not the corpus

Shipped failure (2026-11-14, `#ask-nyx`). Owner asked `Whos online`, got a
per-server player list, then asked **"better formatting?"**. Nyx ran **zero
tools**, answered with a *Guidebook* mod that improves **in-game** text, and when
corrected with **"no better list formatting"** replied:

> I couldn't confirm that from the documentation for the pack this question is
> about. Which pack or server do you mean? I won't guess.

A request to reformat the previous answer was treated as a fresh, unscoped
knowledge question. Two independent defects produced that.

## Defect 1 — context came only from USER turns

`context_projects` in `crates/nyx-agent/src/lib.rs` walked the history looking for
pack names in `turn.role == "user"` only. But the subject of a follow-up lives in
the **bot's own previous answer** — that is where the player list was. So the
grounding gate saw an unscoped question and abstained.

Fix: also scan the LAST assistant turn. Keep it to the last one (not all of them)
or an old answer's packs leak into a new topic.

## Defect 2 — nothing identified a reshape request

`"better formatting?"`, `"no better list formatting"`, `"as a list"` carry no new
subject. Treated as knowledge questions they take a path that actively misleads:

1. `prefetch_pages` runs and returns wiki excerpts for the word **"formatting"**.
2. Those excerpts are injected as `CURATED_WIKI_CONTEXT` immediately before the
   turn.
3. The model, told to answer only from those excerpts, answers about a formatting
   mod.

Added `prefilter::is_reshape_request` (short message + reshape phrasing) and
`RESHAPE_DIRECTIVE`. A reshape turn now:

- skips the wiki prefetch entirely,
- skips the early-abstention path (`grounding::early_reply`),
- suppresses the research and live-status directives,
- gets a directive that says reformat the SAME information and do not search.

**Measured detail worth keeping:** `needs_research("better formatting?")` returns
**false** — the 72 `SEARCH_TRIGGER_TERMS` do not include "formatting". So directive
suppression is defensive only; the load-bearing fix is the **prefetch exemption**,
because the prefetch is what handed the model a formatting-shaped excerpt. Do not
"fix" this by adding words to the trigger list.

## Verify by replaying the exact exchange, and capture BEFORE first

A single-turn test cannot show this: the bug needs turn 1 to establish the list,
turn 2 to drift, turn 3 to be refused. Replay the three real turns.

**Take the BEFORE baseline against the currently-deployed binary** before you
build the candidate. It reproduced `abstained:cross_pack` + "which pack do you
mean?" in one run, which is what proves the fix rather than the test.

Assertions that actually discriminate:

| Assertion | Why |
|---|---|
| turn 2 reply has no `guidebook`/`guideme` | the exact drift signature |
| turn 2 `reason` is not `abstained:*` | must not refuse to reformat |
| turn 3 reply has no `which pack` | the exact refusal signature |
| turn 3 still names the servers | proves it reformatted the SAME data, not a fresh guess |

BEFORE: 3 failed. AFTER: all pass, and the final reply still listed Integrated
Boogaloo, Linggango, Tensura and How to Train your Dragon.

## Notes

- Run the replay against a `control` instance on a spare loopback port with
  `systemd-run --unit=... --collect --property=EnvironmentFile=...`, never the
  live unit. It needs `/etc/nyx-control.env` for `NYX_CONTROL_KEY`.
- The candidate needs ~13-16s before it binds; a check at 8s reports "no listener"
  and looks like a crash.
