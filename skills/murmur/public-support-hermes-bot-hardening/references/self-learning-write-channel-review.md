# Reviewing an agent self-learning / write-only filing channel

Use when a support bot gains, or is proposed to gain, a tool that persists what it learned
for later use — `note_learn`, pending submissions, proposal queues, "remember this", a
web-research capture lane. The review question is not "does the tool work" but "can this bot
teach itself untrusted content, and can a human see what it tried to teach itself".

## The four questions, in this order

### 1. Where does the store live, relative to what the bot reads?

**A pending store inside the retrieval corpus is a self-poisoning loop.** A bot that files a
fact from a web search and then retrieves its own corpus next turn has taught itself, with no
human in the loop. The store must sit **outside** every path the retrieval lane walks — a log
or DB, not a directory under the corpus root. Verify the actual paths (`readlink`/`ls -ld` both
sides) rather than trusting the doc, and confirm the service user can write the store while
the store is not under the corpus tree.

### 2. Is the write-only claim structural or conventional?

"Write-only" must be true by construction, not because every read path happens to filter it.

- **A separate table or file beats a `pending` status value on the live content table.** If
  pending items are rows in the served table distinguished by `status`, safety rests on every
  public query remembering `WHERE status='approved'`. That is real today (grep and count the
  sites) and breaks the day a tenth query forgets. Say which one you found; recommend the
  structural form when a new store is being built.
- **The acknowledgement must not echo the filed text**, and must not return a queryable id a
  follow-up call could resolve. An echo is a read path wearing an ack's clothes.
- **Check every lane for a reader**, not just the obvious one: the local dispatcher, MCP
  passthrough, any generic `list`/`get`/`search` tool, and the model's catalog. A tool absent
  from the catalog can still be dispatchable.

### 3. Is it reachable by the model at all?

A capability that is implemented, tested and dispatchable but absent from **both** the model
catalog and the trust-gate allowlist is the correct default for a first landing: it exists for
review without being live. Confirm both sides, and confirm the gate is deny-by-default at the
dispatch site (`if !gate.tool_allowed(name)` → refuse), not only at the catalog. Two lists that
must agree (catalog == allowlist) also mean enabling is a one-commit change — check the
readiness gate actually enforces the equality, or "absent from both" is unverifiable.

### 4. Is the pile reviewable by a human?

A filing channel without a reviewer flow is a write-only dead end: content accumulates and is
never applied. Require a documented passage — file, decide per item (approve / leave / toss),
and the exact command that applies an approved item to the knowledge base.

## Provenance is the feature, not polish

Every pending record needs enough to judge it later: source URL, fetch timestamp, **the query
that produced it**, model id, and confidence. `query` is the one most often missing and the one
you cannot reconstruct later — without it a reviewer sees a claim with a URL and no idea why the
bot believed it. Records written before a field exists are permanently unattributable, so ask
for it at build time rather than backfilling.

## Untrusted input needs the untrusted-input rules

A capture lane is fed by fetched pages, not by the operator — the paste-lane personal-data
filter is necessary but not sufficient:

- **Validate `source_url` as a scheme**, not just a length. Truncating to N chars still records
  `javascript:` and `file:` URLs that a review surface may later render or follow.
- **Escape the note in the review surface.** The text is attacker-influenced; render it as data.
- **Bound the unbounded.** Cap length per item, cap filings per turn, expire stale pending rows.
  A search-driven filer re-files the same fact from many queries, so hash a normalized
  (title + source) at insert and return `duplicate_of` — otherwise the pile grows without limit
  by construction.

## Toss is not delete

Destructive removal of a reviewed item destroys the answer to "what did I discard, and why".
Rewrite the status (`tossed` + timestamp) instead of deleting the line, for the same reason a
listing delete reports `history_retained: true`. Only the reviewer's explicit purge should
destroy evidence.

## Report shape

State, separately: where the store actually is; whether write-only is structural or a filter
convention; which lanes were checked for a reader and how; whether the tool is reachable by the
model today; which provenance fields are present vs missing; and the reviewer-flow gaps. A shape
that is right but missing provenance is "approved in shape, not merge-ready" — say that rather
than merging and filing the gap as a follow-up.
