# Audit Rubric Template

Copy this verbatim to `.workflow/ultracode/<slug>/RUBRIC.md` at the start of any read-only audit fan-out. Briefs link to it instead of restating.

## Severity scale
- **P0** — security hole, data loss risk, or live correctness bug
- **P1** — industry-grade gap that a senior reviewer would block a PR on
- **P2** — quality/consistency issue worth fixing soon
- **P3** — nit / style / minor improvement

## Categories to evaluate

### A. Security
Authn/authz on every route. Coarse `requireAdmin` vs scoped permissions. SQL injection: string-concat? `${var}` in raw queries? XSS: unsanitized HTML to client? Raw `innerHTML`? CSRF: state-changing GET? cookie-auth POST without CSRF? Secret leakage: tokens/passwords in logs? Stack traces leaked in prod? Input validation: schema-validated vs `req.body.x` direct read? Rate limiting on auth/search/enumeration/upload? File upload safety: MIME sniff, size cap, path traversal?

### B. Error handling
`asyncRoute` adoption %. Error envelope: `{error:'string'}` vs `{error:'code',message:'...'}` vs custom? Central `HttpError`/`BadRequest`/`NotFound`/`Forbidden` from `middleware/error.js`? Generic 500 leakage? Swallowed `catch {}` — justified?

### C. API contract / consistency
Naming: snake_case vs camelCase in bodies, responses, query? Response shape: top-level array vs `{rows,next_cursor}` vs `{items,total}` vs `{data}`? Pagination: `?page` vs `?offset` vs `?cursor`? Idempotency: PUT/DELETE truly idempotent? Stripe-style `Idempotency-Key` on POST that needs it? HTTP status codes: 200 for errors? Wrong codes (200 for created, 204 for empty, 422 for validation, 409 for conflict)? Pluralization: `/user/:id` vs `/users/:id`? PUT vs PATCH? DELETE with body?

### D. Observability
`X-Request-Id` propagation? Structured logging vs `console.log`? Sensitive data in logs? Health endpoint coverage?

### E. Performance / scale
N+1 query patterns? Missing indexes implied by query shape? Sync file I/O in hot paths? Blocking work without `setImmediate`/`process.nextTick` care? Cache opportunities not taken?

### F. Code quality
Dead code / commented-out blocks? Magic numbers? Duplication that should be a helper? Function > 100 lines without good reason? Mixed module systems? Lint clean?

### G. Tests / docs
Any test coverage at all? JSDoc on exported helpers? README in directory? AGENTS.md / CLAUDE.md adherence?

### H. Other
Anything else industry-shaped that doesn't fit above.

## Return format (MANDATORY)

```markdown
# Audit: <SECTION NAME>

**Files in scope:** <N>
**Total LOC:** <approx>
**Routes / exports / handlers in scope:** <count>

## Overall posture
<2-3 sentences. Honest. Don't sugarcoat. "Industry-grade" / "almost there" / "legacy patterns, needs sweep" / "security-critical hole".>

## Findings

### P0 — must fix
- **[A. Security] file:line — title** — explanation. *Fix:* one line.
- ...
(omit section if none)

### P1 — should fix this week
- **[B. Error handling] file:line — title** — explanation. *Fix:* one line.
- ...

### P2 — fix soon
- ...

### P3 — nits
- ...

## What's already good
- bullet
- bullet
(optional but encouraged)

## Strangler-fig migration recommendation
<1 paragraph. If section needs a rewrite/sweep, sketch the wave order.>

## Effort estimate
- **P0 fixes:** <hours>
- **P1 sweep:** <hours>
- **Full industry-grade rebuild:** <hours/days>
```

## Hard rules for auditors

- **READ-ONLY.** No edits, no service restarts, no migrations applied. Scratch notes go in `/tmp/` only.
- **NO inventions.** Cite file:line for every finding. "There's SQL injection" → rejected. "`forum/index.js:412` concatenates `req.query.sort` into ORDER BY" → accepted.
- **NO subagent recursion.** Auditor is a leaf.
- **Honor secret hygiene.** Never read `/etc/venary.env`, `data/config.json`, `*.pem`. Confirm key NAMES only, never values.
- **Stay in your section.** Don't grade things outside the file paths in your brief.
- **Don't return empty.** If you can't read files, say so explicitly. Empty bodies trigger re-dispatch.
- **Terminal restrictions:** read-only commands only (`wc`, `grep`, `find`, `ls`, `cat` of NON-secret files). No `psql` except `sudo -u postgres psql -d <db> -c '\d <table>'` for schema introspection.

## Aggregation method (parent role)

When all auditors return, produce ONE `MASTER-REPORT.md` with:

1. **TL;DR** — P0/P1/P2/P3 counts, total findings, one-line verdict.
2. **All P0s grouped at top** — these are the "must fix this week" bucket.
3. **Cross-section themes** — patterns that appeared in 4+ sections. These are highest-leverage: fix the pattern once, fix N modules. Examples from prior runs: coarse `requireAdmin`, inconsistent error envelopes, raw `try/catch` instead of `asyncRoute`, no request-id, in-process caches that break under cluster.
4. **Section-by-section verdict table** with posture + P0 count + P1 count + key notes.
5. **Recommended wave order** — break the fix work into file-disjoint waves dispatchable per the parent skill's Rules 1-7.
6. **What's already industry-grade** — preserve these patterns; don't break them in the fix waves.
7. **Effort estimate** — hours per wave + total + calendar days with ultracode parallelism.

The master report IS the deliverable. Don't paste raw audit bodies.
