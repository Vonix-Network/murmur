# Designing a write-only "file it for review" lane for an agent

Use when an agent should be able to *record* something it learned (usually from web
research) for a human to review later, without that text ever flowing back into its own
answer path. The pattern generalises: propose → approve → apply, with the agent holding
only the propose half.

## The one decision that makes it safe or not

**The pending store must not live under the agent's corpus path.** A support bot's
knowledge is normally a directory tree it loads at boot. If pending items land anywhere
inside that tree, the agent reads its own submissions back on the next turn — it learns a
fact, files it, then retrieves it as knowledge. That is a self-poisoning loop that no
review step can interrupt, because the review step happens *after* the agent has already
consumed the text.

Before approving such a tool, establish where the file goes and prove it is outside the
corpus. Check both paths concretely rather than reading the intent from the PR body:

```bash
ls -d <corpus root> <pending dir>          # must be disjoint
ls -ld <pending dir>                       # confirm the service user owns it
systemctl show <unit> -p User,Group --value
```

A log directory the service already owns (`/var/log/<product>/` for a `User=<product>`
unit) is the natural home. Same JSONL shape as any existing proposal file, so a reviewer's
tooling carries over.

## Full contract to require

- **Append-only.** One JSON record per filing. No update-in-place by the agent.
- **No read path, at all.** Not just "no list tool": also no fetch-by-id, no search, and
  the acknowledgement must not echo the filed text back. An acknowledgement that repeats
  the note is a read path wearing an ack's clothes, and a model will happily quote it.
- **No knowledge write.** The filing must not touch the corpus, the article table, or any
  index. Pin it with a test that counts the corpus and runs a search before and after a
  filing and requires both unchanged, and that the filed token is NOT findable through the
  normal retrieval tools.
- **Honest failure.** An IO error returns an error, never a fake success. A model told
  "filed" for a filing that never landed will report a review that will never happen.
- **Fixed acknowledgement** carrying the operational truth: filed for human review, not in
  the knowledge base, not readable back, and *do not tell the player it was learned*.

## Provenance is the feature, not metadata

A pending record without provenance cannot be adjudicated later. Minimum useful set:
`ts`, `status`, `note`, `source_url`, plus **`query`** (the search that produced it) and
**`model`**. Without `query` a reviewer cannot reconstruct *why* the agent believed the
fact; without `model` a fact cannot be dated to a model era. Confidence is optional —
`query` + `model` is the honest minimum.

**Collect provenance fields while the pile is empty.** Every record filed before the fields
exist is permanently unattributable; there is no backfill, because the query that produced
it was never stored anywhere. If the tool is still gate-blocked at review time, that is
free time to add the fields — insist on it then, not after go-live.

## Untrusted-input rules (this lane is web-fed, unlike a paste lane)

A filter written for operator-pasted text is not adequate here, because the content comes
from fetched pages an attacker can influence.

- **Validate, don't truncate, `source_url`.** Truncating to N chars accepts `file://` and
  `javascript:` URLs that a reviewer's renderer may follow. Require an `http(s)` scheme.
- **Escape the note wherever it renders.** The reviewer's terminal or HTML surface is the
  next sink; treat the stored text as data, never markup.
- **Cap per call and per turn**, and expire stale pending rows. An unbounded write channel
  fed by untrusted input is the actual risk, not any single note.
- **Dedupe on write.** A search-driven filer will see the same fact from many queries and
  has no read path to detect it. Hash normalised title + `source_url` at insert and return
  `duplicate_of` so the caller learns it already exists; otherwise the pile is unbounded by
  construction.
- **Reuse the existing personal-data refusal** (email regex, labelled markers, long digit
  runs) rather than inventing a second one, and say in the record which rule fired.

## Review-side flow

- **Approve** — apply through the normal corpus process, then mark `applied`.
- **Leave** — do nothing; stays `pending` for the next pass.
- **Toss** — a **soft** status (`tossed` + `tossed_ts`), never a `DELETE`. Deleting the line
  makes "what did I discard, and why" unanswerable, which is the same reason a delete API
  should return `history_retained: true`.

## Keeping the tool non-public

When the catalogue and the trust-gate allowlist are required to agree (a readiness check
usually enforces `catalogue == allowed_tools`), a new tool that must stay unreachable goes
into **neither** list. That satisfies the equality check and keeps the gate denying it,
since the gate is deny-by-default at dispatch.

Two things to verify before believing that:

1. **The tool is absent from the model's catalogue function itself**, not merely from the
   allowlist. Grep the catalogue builder for the name and require only comments/assertions:

   ```bash
   python3 - <<'PY'
   s = open('crates/<cli>/src/tools.rs').read()
   i, j = s.find('fn specs()'), s.find('pub fn tool_schemas')
   print('in catalogue:', 'vonix_note_learn' in s[i:j])
   PY
   ```

2. **The gate is enforced at dispatch, deny-by-default**, so "not allowlisted" means
   "refused", not "unchecked". Read the call site that checks the allowlist and confirm it
   precedes execution.

Enabling later is then one reviewed change that adds **both** the catalogue spec and the
allowlist entry together — and that is worth stating in the PR, because adding one alone
fails the readiness gate in the direction that looks like a regression.
