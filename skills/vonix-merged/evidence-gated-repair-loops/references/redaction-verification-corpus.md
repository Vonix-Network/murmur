# Verifying a redaction / sanitizer fix

Use when a candidate's job is to keep credentials out of persisted text — console/log capture, audit
records, command previews, error payloads — and a reviewer must confirm the guarantee holds. Pair this
with the parent-owned gates in SKILL.md; the corpus below is the acceptance instrument.

## Why this is its own problem

A redaction fix fails in two opposite directions, and either one alone makes the guarantee false:

- **Under-redaction (leak):** the value survives, fully or as a readable fragment.
- **Over-redaction (destroyed data):** the matcher starts eating ordinary prose and log lines, which
  silently corrupts the operational record the feature exists to produce.

A brief that asks only for "no leaks" is under-specified; it will be satisfied by an over-broad
matcher. Always gate both directions.

## Building the corpus

Two frozen lists, both required to reach 100%: **LEAK** (value must not survive, in whole or in part)
and **KEEP** (must be byte-identical to input).

Harness rules:

- Generate every sentinel with `crypto.randomBytes` per run — hex for opaque values, base64 for
  token-shaped ones. Never literals; a literal fixture can be special-cased and re-runs prove nothing.
- Assert on **fragments** (`value.slice(-12)`, `value.slice(0,8)`), not on the full string. A match
  terminated by a character outside its charset leaves a readable tail.
- Exit non-zero on any leak or any over-redaction. Print the actual `in`/`out` pair for failures so a
  misread is impossible.
- Run the harness against the **pre-fix** artifact first and record the failure count. That count is
  the non-inertness proof, and it makes round-over-round progress measurable.

## Leak families that recur in this environment

Each of these was a real gap in a shipped candidate, so cover all of them by default.

**Compound / unknown key names.** The highest-yield family. Matching the secret *keyword* with word
boundaries fails because `_` is a word character in JS `\b`, so `\bsecret\b` never matches
`STRIPE_SECRET_KEY`, the matcher does not fire, and the whole `KEY=value` persists. Detect by
substring on the **key name**, and require assignment or header context so prose is untouched.
Cover: `STRIPE_SECRET_KEY`, `DB_PASSWORD`, `JWT_SECRET`, `AWS_SECRET_ACCESS_KEY`, `*_KEK`,
`webhook_secret`, `hmac_key`, `private_key`, `access_key`, `AUTH_TOKEN`, `X_API_KEY`, in `=`, `:`,
quoted, JSON, and `-D`/`--` argument forms.

**Human-labelled prose secrets.** `Stripe secret key: <value>`, `API key: <value>`,
`private key: <value>`. A scanner that reads one identifier token sees only the trailing word (`key`),
which is usually not itself a secret keyword. Requires a bounded leftward label walk plus
sentence-breaker rejection. Note the asymmetry: `DB password:` and `client secret:` work while
`API key:` does not — the key-suffixed forms are the ones that break.

**Provider token prefixes.** `AKIA`/`ASIA` + 16 alnum, `ghp_`/`gho_`/`ghs_`/`github_pat_`, `glpat-`,
`xox[bpars]-`, plus Pterodactyl `ptlc_`/`ptla_`/`ptls_`.

**Header forms.** Every scheme (`Basic`, `Bearer`, `Token`, `Digest`, `AWS4-HMAC-SHA256`, an unknown
scheme, and a bare value with no scheme), plus: no-space separator, lowercase, leading whitespace,
mid-line, `Proxy-Authorization`, `X-Api-Key`, `X-Auth-Token`.

**Unicode and continuation separators.** `Authorization\u00A0: …` evades a matcher that only permits
`[ \t]` and falls through to the generic assignment path, which captures only the scheme word — this
silently reintroduces the original defect. Also cover newline values (`Authorization:\nBasic …`),
folded continuations, and pretty-printed JSON where the value sits on its own line.

**Cookies.** `Cookie:`/`Set-Cookie:` multi-pair, lowercase, mid-line, **and the equals form**
(`Cookie=session=…`), which a colon-only matcher misses.

**JWT.** Charset must include base64 `+` and `/` as well as base64url `-` and `_`; a `/`-only class
terminates the match early and leaves the signature tail readable. Cover 2-segment and 3-segment,
standalone, mid-line, and as a JSON value.

**Assignment over-capture.** `\S+` binds one word, so `password=foo leftover_<secret>` redacts `foo`
and strands the real value. Consume to a delimiter that actually ends the assignment.

**Connection strings.** `postgres://`, `mysql://`, `mongodb(+srv)://`, `redis://`, `amqp://`, and
`https://user:pass@host`.

## Keep families that must survive byte-identical

The over-redaction guard. Regressions here are as damaging as leaks and are usually caused by a fix
for one of the families above.

- Prose mentioning the vocabulary with no assignment: `the password was changed successfully`,
  `secret santa event starts friday`, `Our token economy plugin uses 5 tokens`,
  `the cookie recipe needs cocoa beans`, `the authorization of new members was approved`,
  `Bearer of light appears`, `Basic survival mode enabled`, `Digest of the changelog posted`.
- Substrings that contain a needle: `keyboard`, `monkey`, `monkey wrench`, `/keybind attack`,
  `registry key not found`.
- Descriptor words that are not themselves secrets: `signing the contract`, `the encryption of the
  world file`, `cipher suite negotiated`.
- Ordinary log traffic, which a label-walk fix will eat if sentence-breakers are missing:
  `[Server thread/INFO]: <Player> joined the game`,
  `[Tue 12:01] [Server thread/INFO]: Player issued server command: /warp spawn`,
  `session player count: 5`, `https://example.com/wiki/Server_Ops`.

When a fix adds a broad needle such as bare `key` or `secret`, require the token-aware form rather
than a substring match, and pin `k-join`/`k-command`-style log lines by exact byte comparison. That is
the specific interaction where a well-intentioned fix corrupts the operational record.

## Verify persistence, not just the function

A sanitizer that is correct in isolation proves nothing about what reaches storage. Confirm the write
path routes through it — enumerate every `INSERT` into the target table and show the sole path passes
through the sanitizer rather than bypassing it — then insert a sentinel-bearing row and read the
stored value back. Distinguishing "coverage gap in the sanitizer" from "write path that skips the
sanitizer" changes the repair entirely.

## Reporting

Report the round-over-round leak trajectory on the fixed harness, the leak and keep totals, the
non-inertness count against the predecessor, and any leak/keep pair where satisfying one required
degrading the other. If such a pair exists, surface it as an explicit trade-off for the owner rather
than silently choosing — that choice is the owner's.
