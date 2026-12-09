<!-- part of the murmur merged skill 'knowledge-base' (cluster OC12); extracted verbatim from the merged body for on-demand loading -->

## Rule 5b: a bot must never be able to read back what it filed

When the bot should learn new facts but a human must approve them (web-search intake,
"pending submissions", self-authored fixes), the design is a **write-only intake lane**. The
risk is not bad content — it is the bot retrieving its own unreviewed filing as knowledge on
the next turn, which launders a guess into a fact, invisibly, because a retrieved page looks
identical to a vetted one.

The five rules that decide whether it is safe:

1. **Store pending items OUTSIDE the retrieval corpus.** The corpus is a directory the agent
   loads at boot; anything written under it is instantly retrievable. State the location
   explicitly — "a pending status" is not a location.
2. **Prefer a separate table over a `pending` status on the live article table.** Status
   filtering is safety by convention: it holds only while every read path remembers
   `status='approved'`, and breaks the day a tenth query forgets.
3. **Record provenance on every item** (source URL, timestamp, producing query/turn,
   model/prompt version, confidence) or "approve" is indistinguishable from approving a
   hallucination.
4. **Dedupe at write**, because write-only means no read-back to dedupe against: hash
   normalised title + source URL and return `duplicate_of`.
5. **Bound it** — untrusted web input drives a write. Cap length, refuse non-`http(s)`,
   cap per turn, expire rows, and render stored text as escaped data in the review surface.

Destructive review actions (toss, bulk clear) are **soft** transitions, and bulk clear must
report how many rows it moved. Full decision table, including why a two-state
accept/reject is wrong: [references/pending-intake-lane.md](#referencespending-intake-lanemd).
