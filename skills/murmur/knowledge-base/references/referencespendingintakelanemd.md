<!-- part of the murmur merged skill 'knowledge-base' (cluster OC12); extracted verbatim from the merged body for on-demand loading -->

## references/pending-intake-lane.md

Design rules for a bot that may *file* new facts for human review but must never read them
back as knowledge. Applies to web-search intake, "pending submissions", self-authored fixes,
and any propose→approve→apply lane over a live corpus.

The risk is not bad content. It is the bot retrieving its own unreviewed filing as knowledge
on the next turn, which launders a guess into a fact — and does it invisibly, because a
retrieved page looks exactly like a vetted one.

### Storage

- **Put the pending store OUTSIDE the retrieval corpus.** The corpus is usually a directory
the agent loads at boot. Anything written under that tree becomes instantly retrievable.
  State the storage location explicitly in the design; "a pending status" is not a location.
- **Prefer a separate table over a `pending` value on the live article table.** Filtering the
  live table is safety that is *emergent* — it depends on every read path remembering
  `status='approved'`. It works today and breaks the day someone adds a tenth query that
  forgets the filter, at which point unreviewed scraped text is publicly served.

  Before choosing either, grep the read paths and count how many already filter status.
  Nine queries each remembering the filter is nine independent chances to forget; that count
  IS the fragility argument. A separate table makes the safe path structural instead of
  conventional.

### Provenance

Record on **every** item: source URL, fetch timestamp, the query or turn that produced it,
model and prompt version, confidence. Without it, "approve" is indistinguishable from
approving a hallucination, and there is no way to trace a wrong fact back months later.

### Dedupe

No read-back means the filer cannot see what it already filed. A search-driven tool will
re-learn the same fact from many queries, so dedupe **at write**: hash normalised title +
source URL on insert and return `duplicate_of: <id>`. Otherwise the pile is unbounded by
construction and the reviewer's queue is mostly repeats.

### Bounds (untrusted input driving a write)

Web pages are attacker-influenced. A crafted page can try to make the bot file arbitrary
text, and "file it" is a write. Enforce:

- cap byte/char length per item;
- refuse non-`http(s)` URLs;
- cap filings per turn;
- expire stale pending rows;
- render the stored text as escaped **data** in the review surface, so approving can never
  execute anything embedded in it.

### Review actions

- **Destructive actions are soft transitions.** "Toss" sets a status, not `DELETE`, so "what
  did I discard" stays answerable — same rule as a listing delete returning
  `history_retained: true`.
- **Per-item and bulk clear are the same transition.** The reviewer needs to clear the pile
  from their end, but bulk clear must also be soft and must report how many rows it moved.
- Keep approve / leave / toss as three distinct states. A two-state accept/reject loses the
  difference between "not yet read" and "read and deliberately kept pending".
