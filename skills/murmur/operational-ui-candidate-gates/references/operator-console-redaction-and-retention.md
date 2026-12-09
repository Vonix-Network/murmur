# Operator-console redaction and retention

Companion depth for the redaction-coverage and retention floor in SKILL.md. Use when adding or
reviewing persistence for console output, command previews, or any free-text operator log.

## Why keyword-anchored matchers leak

A typical assignment matcher is:

```
\b(password|secret|token|api[_-]?key|authorization)\b(\s*[=:]\s*)("..."|'...'|\S+)
```

The `(\s*[=:]\s*)` group consumes the `": "` separator, and `\S+` then captures only the first
non-space run. For a header whose value has two words, the first word is redacted and the credential
that follows is kept verbatim. Recursive object sanitizing makes it worse: re-running the matcher
over `"Authorization": "[REDACTED] Basic dXNlcjpwYXNz"` now binds `Basic` to the key name and
strands the token a second time.

Ordering trap: token-shape matchers must run **before** assignment matchers, or the assignment
matcher consumes the keyword (for example the literal `Bearer`) and leaves the credential after a
space.

## Anchoring on the key, not an enumerated keyword

Enumerating secret words is the same flaw one level up. A matcher that lists `password|secret|token`
binds the keyword inside a compound key and lets the value through:

```
STRIPE_SECRET_KEY=sk_live_<20 chars>     -> value persisted
DB_PASSWORD=hunter2hunter2               -> value persisted
my_secret=abc123def456                   -> value persisted
CACHE_SECRET=cacheval123 (env dump line) -> value persisted
-Dspring.datasource.password=<value>     -> redacted (bare `password` is enumerated)
```

Probed 22 spellings in one round: 9 redacted, 13 leaked — every leak was a compound or unknown key.
The fix is to match the key **shape** (`[A-Za-z0-9_-]*` containing a secret marker) rather than a
fixed word list, across `KEY=value`, `KEY: value`, quoted, and JSON forms.

Also cover these, which no assignment matcher reaches at all:

| Shape | Example | Must redact |
|---|---|---|
| bare AWS key id | `using AKIAIOSFODNN7EXAMPLE for s3` | key id |
| bare provider prefix | `ghp_...`, `glpat-...`, `xoxb-...` | whole token |
| compound env key | `AWS_SECRET_ACCESS_KEY=<v>` | value |
| JVM/system property | `-Dspring.datasource.password=<v>` | value |

## Minimum coverage matrix

Run every row through the real sanitizer and assert the credential substring is absent — not that a
marker appeared.

| Shape | Example input | Must redact |
|---|---|---|
| bearer | `Authorization: Bearer <token>` | token |
| basic | `Authorization: Basic <base64>` | base64 |
| other schemes | `Authorization: Token|Digest <value>` | value |
| proxy | `Proxy-Authorization: Basic <base64>` | base64 |
| bare JWT | `<seg>.<seg>.<seg>` with no keyword | whole token |
| provider key | `ptlc_...`, `sk_live_...`, `whsec_...` | key |
| api key header | `X-Api-Key: <value>` | value |
| cookie | `Cookie: session=<value>;` | value |
| set-cookie | `Set-Cookie: <name>=<value>` | value |
| conn string | `postgres://user:pass@host/db` | credentials |
| embedded URL creds | `https://user:pass@host/` | credentials |
| JSON dump | `{"password":"<value>"}` | value |

Negative rows (must be preserved verbatim): ordinary game/server log lines, `say <message>`,
`Bearer of light`, the word `token` used as prose, plain URLs, and normal command text.

## Probe recipe

Write the probe to print the surviving characters rather than eyeballing the value — a display
pipeline can mask secret-shaped text and make a leak look redacted. Compare the output against the
fixture with an explicit presence check:

```
const out = sanitize(candidate);
injected_redacted = out.includes('[REDACTED]');
credential_leaked = out.includes(rawCredential);   // this is the assertion that matters
```

Also test that an over-long single field is truncated to the declared bound, and that the bound is
enforced on metadata as well as the message body.

## Inert negative assertions

A negative assertion protects nothing if it cannot execute. Check for:

- an invalid regex literal (unescaped delimiter) that is never a valid RegExp;
- a two-parameter matcher called with one argument;
- an assertion placed in a branch that never runs for the fixtures provided;
- a fixture constant that is an abbreviated placeholder rather than the real shape.

When reviewing, re-derive each negative fixture and confirm it would fail against a deliberately
broken sanitizer. A gate that passes on both correct and incorrect implementations is not a gate.

## Retention checklist

Before accepting a stream-persistence table:

1. Confirm the writer stops when the last viewer leaves. A shared upstream stream that is only torn
down on error or close keeps emitting and persisting with no viewer attached.
2. Confirm one row per console line is intended; count the expected rate against available space.
3. Confirm free space on the volume that holds the **database and its backups**, not just `/`.
4. Add an age prune and/or row cap in the same candidate as the table, wired into the existing
   service-start pattern the repository already uses for comparable tables.
5. Make the ceiling operator-visible, and record the retention choice as an owner decision rather
   than a silent default.
6. Prefer fixing the pre-existing table's retention over adding a second unbounded log.

## Adjacent findings worth raising (non-blocking)

- Live stream payloads may carry the raw line while stored rows are sanitized, so the UI interleaves
  raw and sanitized output in one pane. Decide and state which is intended.
- Actor identity resolved from a signed token may carry only an id, leaving username empty at
  runtime while tests inject a richer fixture. Resolve the display name at read time if it matters.
- A row that is inserted separately from the hash-chained audit row can diverge; note whether the
  pair is transactional and whether the chain write is serialized against concurrent writers.
- A linker that matches a child record to a parent by a panel/tenant column will silently return
  nothing when a migration backfilled that column to a single default while the child was mapped
  elsewhere. The console still works; only the parent attribution is missing — say "attributes
  only", do not claim the linkage works.
- An in-process mutex over an operator write path orders that path but leaves the shared audit
  chain writer unlocked, and does not extend across processes. Accept it only when the residual is
  written down (crash between insert and compensation, concurrent non-operator writers, multi-process
  deploys) rather than described as solved.

## Runnable probe

`scripts/probe-free-text-redaction.js` in this skill is the executable form of the coverage matrix
above. Point it at the sanitizer module and its export name; it prints every leaking shape, every
over-redacted line, and the surviving-character codes, then exits non-zero on any finding. Extend its
tables rather than writing a fresh ad-hoc probe per session.

## Verifying a repair round

When a candidate is re-submitted after redaction findings:

1. Rule the findings by re-running the probe, not by reading the diff.
2. Load the **predecessor** implementation and confirm the newly added negative tests fail against
   it. Copy the predecessor module to a temporary path *inside* its package so relative requires
   resolve, then delete it; requiring it from outside the tree fails on its own imports.
3. Re-state the general rule the fix had to satisfy, and test the general case. A fix that handles
   the exact strings named in the review but not the class is not a fix — report it as a scoped
   blocker with the remaining gap named precisely, so the next round stays small.
4. Re-run the retention and serialization behavioral probes too (age prune deletes only stale rows,
   per-parent ceiling trims parents independently, prune failure is non-fatal, and the ops/audit
   pair fails closed when the audit write throws or returns null). These are behavioral assertions
   against a real in-memory store, not source greps.

When the only remaining gap is one enumeration boundary, say so plainly and scope the next round to
it. Calling a narrow gap a rebuild wastes a round; calling it nothing ships a leak.
</br>
