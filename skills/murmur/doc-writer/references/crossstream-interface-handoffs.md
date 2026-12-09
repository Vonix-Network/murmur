<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Cross-stream interface handoffs

When a feature needs something another team owns — an API, a session contract, a
store that is mid-migration — do not build against a guess and do not block the
whole delivery. Write a handoff that is a **contract plus an unblocking question
set**, and keep building the parts that do not depend on it.

The document earns its keep when the other stream can implement from it without
another meeting, and when its answers arrive as decisions rather than discussion.

Shape, in order:

1. **Why this is a handoff and not an integration.** One paragraph naming the
   blocker (a migration in flight, a differing ownership boundary) and stating
the current behaviour plainly — including that the feature is currently *not*
wired, so nobody infers a login it does not have.
2. **The exact contract.** Method, path, request headers, success body as a real
   JSON sample, and every error status with its meaning. Field-by-field rules for
   anything whose stability matters.
3. **Facts verified in the live tree**, each with the file it came from. This is
   the section that saves the other team real time, and it is also where you
   prevent an inherited wrong assumption — if a spec or an older doc claims one
   mechanism and the code uses another, say which the code uses and that the old
   claim should not be implemented.
4. **What you deliberately did not do**, and why. "No credentials verification in
   the client" and "no write to the shared store, not even a transient row" are
   trust-building statements, not apologies.
5. **Numbered questions you need answered**, phrased so each one is a decision
   with a recommended default. Include the migration/cutover timing question,
   because the answer changes whether the seam is worth building now.
6. **What happens on your side once answered** — a short list showing the work is
   a provider swap, not a rewrite.

Rules for the content:

- **Never guess at another system's storage or hashing from prose.** Read it. A
  spec demanding one hash while the shipped code uses another is common; state the
  shipped one with its file reference and tell them not to implement the spec.
- **Give the stability requirement its own line.** One field is usually the
  durable join key (an opaque account id); say explicitly that it must survive the
  migration unchanged, because that is the failure nobody notices until cutover.
- **Do not include a working credential, hash, or session token**, even redacted
  examples of a real one. Schema and shape are enough.
- **Report unresolved state as unresolved.** If the integration is deferred, the
  document says deferred and the health/status output says the same thing in the
  same words.
