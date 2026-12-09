# Frozen acceptance corpus and non-inert probes

Use when a workstream converges over multiple repair rounds ("continue until 100%") or when the
candidate's job is redaction, bounds, or any property a passing test suite does not actually prove.
"100%" is otherwise an opinion; this file makes it a checkable predicate.

## The corpus contract

Freeze a corpus **before** the repair round and treat it as non-negotiable for that round. Two
directions, both required:

- **LEAK cases** — the protected material must not survive sanitisation. Assert on the material
  itself, not on a whole formatted token (see below).
- **KEEP cases** — ordinary text must come out **byte-identical**. A sanitiser that redacts
  aggressively enough to destroy prose is broken in the opposite direction, and over-redaction is a
  finding, not a safe default.

Convergence rule: `leak_cases_passing == leak_cases_total` **and**
`keep_cases_passing == keep_cases_total`. Anything less is a partial round, not a clean one.

If a LEAK case genuinely cannot be satisfied without breaking a KEEP guard, report the exact
conflicting pair and the trade-off. Silently choosing one side hides the only decision that needed
a human.

## Sentinel discipline

Generate sentinels **per run** from a cryptographic RNG, not as static fixtures. A static sentinel
can be special-cased by the implementation under test, and an abbreviated placeholder (an ellipsis
instead of a real multi-segment token) exercises nothing. Keep the corpus in the parent's harness so
it is not derived from the candidate's own test file.

## Probe discipline

- **Non-inert baseline first.** Run the harness against the predecessor/baseline implementation and
  require a non-zero exit with the expected failure count. A probe that passes on the defective
  baseline cannot demonstrate a fix.
- **Exit code is the gate.** The harness exits non-zero on any leak or any over-redaction; a probe
  whose only output is printed lines can "pass" while leaking.
- **Count cases mechanically.** Report totals from the script (`grep -c` / a counter), never from
  reading the file. A harness that defines more cases than the verdict claims, or that exits 1 while
  the prose reports a clean sweep, is itself inert evidence and voids the ACCEPT.
- **Re-check the harness after every edit to it.** A probe asserting `includes(fullToken)` passes
  while a truncated remnant survives; when you tighten a case list, re-run the baseline so the count
  still reflects reality.
- **Partial remnants are the failure mode.** A delimiter-terminated match leaves everything after
  the delimiter readable. Assert the distinctive value, each segment, and the trailing characters —
  never only the complete token.

## Durable redaction case classes

These recur across secret-redaction candidates; probe all of them.

**Key-aware assignment matching.** Match on the key NAME as a substring, because JavaScript `\b`
treats `_` as a word character: `\bsecret\b` never matches inside `STRIPE_SECRET_KEY`, `my_secret`,
or `JWT_SECRET`, so a `\b`-anchored matcher never fires and the whole `KEY=value` is stored
verbatim. Hyphen and dot compounds (`my-secret=`, `rds.password=`) *do* bind — which is why testing
only those forms hides the gap. Cover compound and previously-unknown prefixes: `STRIPE_SECRET_KEY`,
`DB_PASSWORD`, `JWT_SECRET`, `AWS_SECRET_ACCESS_KEY`, `PTERODACTYL_SETTINGS_KEK`, `webhook_secret`,
`hmac_key`, `private_key`, `AWS_ACCESS_KEY_ID`.

**Context is mandatory.** Require assignment or header context or you redact prose. `the password
was changed`, `secret santa`, `Our token economy plugin`, `the authorization of new members`,
`the cookie recipe needs cocoa beans`, `Bearer of light`, `Basic survival mode enabled`,
`Digest of the changelog posted`, `X-Api-Key rotation scheduled next week` must all survive intact.

**Assignment forms.** `KEY=value`, `KEY = value`, `KEY: value`, quoted, JSON `"KEY":"value"`, and
`-Dkey=value` / `--key=value` JVM-style args.

**Assignment over-capture.** A bare `\S+` value binds one token and strands the rest
(`password=foo leftover_<secret>` redacts `foo` and leaves the secret).

**Header forms.** Unicode whitespace around the separator (U+00A0, U+1680, U+2000–U+200A, U+2028,
U+2029, U+202F, U+205F, U+3000) must count as whitespace — otherwise the header matcher misses and
the value falls through to a weaker assignment matcher that captures only the scheme word, silently
reintroducing the original defect. Also cover: newline and folded-continuation values, values on
their own line in pretty-printed JSON, the `Cookie=` equals form (not just `Cookie:`), case
variation, `Proxy-Authorization`, and `Set-Cookie`.

**JWT charset.** Cover base64 (`+`, `/`) as well as base64url (`-`, `_`), and the 2-segment `eyJ…`
form as well as 3-segment. A `/`-terminated match leaves the signature tail readable.

**Provider prefixes.** `AKIA`/`ASIA` + 16 uppercase alnum, `ghp_`/`gho_`/`ghu_`/`ghs_`/`ghr_`/
`github_pat_`, `glpat-`, `xox[baprs]-`, plus the platform's own `ptlc_`/`ptla_`/`ptls_`.

**Metadata path parity.** Object-key redaction and free-text redaction are separate code paths;
verify both, and verify that truncation never re-exposes a value the sanitiser removed.

**Write-path coverage.** Enumerate every INSERT/write into the protected table and confirm each one
passes through the sanitiser. A leak that persists through the real write path is a coverage gap; a
write that bypasses the sanitiser entirely is a different, worse finding. Distinguish them.

## Reporting the round

Record, per round: commit/tree, corpus totals and pass counts, the baseline non-inert result, the
files changed since the predecessor pin, and any residual risk the worker documented. A round is
clean only when the corpus totals match in both directions on the exact successor commit.
