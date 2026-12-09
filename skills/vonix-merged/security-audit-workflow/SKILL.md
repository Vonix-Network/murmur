---
name: security-audit-workflow
description: Run evidence-gated security audits with approved data classification, bounded remediation, deterministic security gates, and independent read-only verification for auth, RLS, billing, migrations, production hardening, or remediation acceptance.
license: MIT
author: Oro / Vonix
version: 2.1.0
category: devops
---

<!-- provenance: hermes-oro:devops/security-audit-workflow sha256:c78117f76c59f6ca; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Security Audit Workflow

Use this skill for R3/R4 security review, remediation, migration safety, auth/RLS/tenant isolation, billing or money paths, production hardening, and acceptance of security candidates. Load `hermes-model-routing` and `evidence-gated-agent-orchestration` first; this skill supplies the domain gates.

## Authority and role boundaries

- **Approved Sonnet-class route:** classify data and risk, own sensitive finding state, and arbitrate finding semantics where the active contract requires it. Never disclose protected payloads to an unapproved or logged route.
- **Luna:** owner-facing coordinator, plan owner, parent integrator, and correctness-sensitive remediation lane. Luna does not self-accept a candidate or replace the independent verifier.
- **Authenticated Grok Build CLI:** candidate-only worker and advisory reviewer for sanitized non-sensitive inventory, UI/security-header work, tests, research, or explicitly bounded sanitized R3 candidates under an approved R3 state owner. Require fresh route proof. Routera/G0I Grok is not an automatic fallback.
- **Terra:** broader typed/schema-bound, R0–R2, or explicitly bounded sanitized R3 candidate lane when the invariant and executable gates are explicit. Terra is not the independent verifier and never receives protected payloads.
- **Sol:** independent read-only, exact-candidate verification when the risk contract requires it. Sol must start from the pinned candidate, prepare checks independently, and return a durable structured verdict.
- **Owner:** separately authorizes migration apply, deploy, publish, credentials, billing, DNS/public cutover, destruction, or other production effects.

Sensitive content must remain off Grok Build and any unapproved route. If the approved classifier, state owner, or independent verifier is unavailable, stop with an exact blocker; do not substitute silently.

## Workflow

1. Pin the repository commit or deployed artifact, scope, threat model, data sensitivity, exclusions, allowed probes, and separate effect authority.
2. Use the approved data-class route to classify the finding surface. Issue stable finding IDs with severity, location, asset, preconditions, violated property, evidence, and verification procedure.
3. Define deterministic, negative, regression, integration, runtime, migration, and money-path gates applicable to the finding.
4. Assign a bounded candidate worker. Use direct tools for mechanical work, authenticated Grok Build for eligible sanitized non-sensitive candidates, Luna for correctness-sensitive work, and Terra for typed/schema-bound, broader R0–R2, or explicitly bounded sanitized R3 candidates when the security brief permits; a security-specific brief may impose a narrower sub-scope without changing the global Terra contract.
5. Parent inspects the exact diff, reruns deterministic gates, freezes the candidate, and records hashes. Worker summaries are not evidence.
6. Sol or the named independent verifier reruns the security properties from the exact candidate digest, without reading worker conclusions first when the contract requires preparation independence.
7. Hermes records acceptance only after every required gate and the independent verdict pass. Acceptance never authorizes a production effect.

## Source-audit closure and evidence sufficiency

For a source-only security audit, finish the evidence sweep once the requested attack surfaces are covered and each material claim has a source location or an explicit unknown. Do not keep reopening the same files, re-enumerating the tree, or launching extra reviewers after the verdict is already supported; repeated reads do not improve evidence and delay the owner-facing decision.

1. Pin the commit and inventory the requested surfaces: egress, credential storage/flows, process and file authority, untrusted-content ingestion, update integrity, dependencies/build scripts, and local persistence.
2. Corroborate each high-impact finding with the narrowest production path: caller/wiring plus implementation, not a README, comment, isolated helper, package presence, or worker self-report.
3. Run only the deterministic checks needed to close material uncertainty (for example lockfile advisory scans, inverse dependency paths, exact updater wiring, and targeted symbol searches). Do not execute untrusted install scripts, downloaded code, application binaries, or live services merely to make the report feel complete.
4. Perform one coverage pass against the request. If a missing fact cannot change the verdict, record it under `Unknowns` and finish. Continue investigation only when the gap could change severity, owner action, or the final verdict.
5. Lead the final report with the verdict, then list verified findings by requested section with severity, exact paths/symbols, practical impact, and mitigations. State what was not performed and distinguish “not found in inspected source” from “proved absent.”

Never reproduce credential values, tokens, or connection secrets in an audit report; replace any encountered value with `[REDACTED]`. In Discord, prefer headed bullets over tables and keep the owner-facing conclusion concise even when the evidence appendix is detailed.

## Independent Sol verification

Use the current verified Codex route after a fresh probe. The read-only shape is:

```bash
codex exec -m openai/gpt-5.6-sol -s read-only \
  -C <review-workspace> --skip-git-repo-check \
  -o <verdict-output-path> - < read-only-verification-brief.md
```

Do not add a provider override unless the active route contract explicitly requires it. The brief must prohibit edits, git mutation, services, deploy, publish, credentials, billing changes, and production effects. Capture route metadata and the durable verdict path without printing secrets. A clean exit, process status, confidence statement, or missing/partial output is no verdict.

## Minimum gates

Use those applicable to the scope:

- route registration, authentication, authorization, role boundaries, and negative permission cases;
- RLS ENABLE + FORCE, USING + WITH CHECK, grants, no runtime BYPASSRLS, and cross-tenant denial;
- atomic mutation + audit, idempotency, concurrency, replay, rollback/refund, overflow, and business caps;
- SSRF resolution/re-pin, egress allowlist, secret/log redaction, dependency, and configuration hardening;
- prior-schema migration with representative data, lock/transaction/rollback analysis;
- production-shaped build/startup, plugin/middleware registration, exact deployed command, readiness, and user-path probes;
- diff/secret/generated-file scope; negative, regression, integration, and live/ephemeral DB tests;
- evidence hashes tied to the candidate digest.

Compilation, source presence, service-active state, mock-only tests, scanner output, or worker self-report alone never proves the security property.

## Money-path invariants

- Fail closed before provider/external effect when authorization or reservation fails.
- Use caller-created bounded idempotency at every charged external boundary.
- Bind idempotency to tenant, tool, target, action, and payload without logging raw secrets.
- Persist reservation/preflight atomically before effect and terminal settle/refund/audit atomically after.
- Serialize retry/terminal transitions; prove exactly-once charging and ledger conservation.
- Verify with a counting fake and loopback live/ephemeral PostgreSQL where practical.

## Migration safety

Preflight historical duplicates using counts only. Verify ownership and privilege without printing protected data. Separate plan from apply. An accepted migration candidate is not authorization to run it. After authorized apply, verify the migration record, schema/data invariant, service readiness, logs, and rollback/roll-forward status.

## Unexpected account/session material in a candidate tree

When a source snapshot or worker workspace contains account-, device-, session- or credential-shaped files (for example a literal `~/.zion/{account,devices,sessions}.json` directory created by a default-home fallback), treat them as protected until classified:

1. Record paths, sizes, modes, hashes and Git membership only; do not read values, and check whether the pin manifest covers them and whether copies propagated into successor/worker roots.
2. Quarantine: stop builds, delegation, artifact distribution and acceptance from those roots; keep the originals untouched as evidence.
3. Classification needs an approved route. If the owner explicitly authorizes the parent to inspect, do it privately with a script that emits only structure (top-level keys, key sets, container counts, whether password/token/cookie fields exist) and hashes — never salts, verifiers, ids or payloads — and write that classification record. A screenshot or owner guess narrows the question but does not replace the structural check; a compared-identical hash across copies is useful evidence.
4. Build a *new* sanitized successor that excludes the whole directory (not just the files), re-pin from the actual file list, assert the path set contains no `~`/`.zion` component, and rerun all gates; earlier gate and review evidence is candidate-mismatched. Rotation or revocation is a separate owner effect and is needed only if real credentials are shown to exist or to have been exposed.

## A key denylist is not a value schema

A sanitizer that only refuses dangerous *key names* leaves every *string value* unchecked. Measured case: a render-spec validator refused keys named `innerHTML`, `onload`, `__proto__`, `<script` and claimed "data, never code — no downstream renderer has to sanitise". This table spec passed it unchanged:

```json
{"columns":["name"],"rows":[["<img src=x onerror=alert(1)>"]]}
```

A parent test asserting refusal panicked `ACCEPTED_MARKUP_IN_TABLE_CELL` — the boundary was fictional while the comment asserted it was enforced.

Rules when reviewing or writing any data-not-code validator:

- **Scan values, at every depth**, not just keys. Table cells, node labels, chart series names and step labels are all sinks.
- **Reject markup openers, not just script words.** `<` followed by a letter, `/` or `!` covers `<img`, `<svg`, `</div`, `<!--`. Also decode entity and percent encodings (`&#60;`, `%3C`) before checking the script/iframe markers.
- **Prove no over-rejection** with a positive control — a cell reading `use <1% of budget` must still pass. A validator that refuses all `<` breaks legitimate prose and will get weakened later.
- **A closed key set is not a schema.** Validate leaf types per kind (cell is string|number|bool|null, chart type is a closed enum, base64 matches its charset and decodes to a plausible length).
- **Bound before parse, on byte length of the received text**, so multibyte characters and JSON escapes cannot evade the cap.
- **Write the failing payload as a test first.** The defect is only proven closed when a test that previously panicked now asserts a typed refusal, and mutation (removing the guard) makes it fail again.

A related integration trap: validate-before-emit inside a tool does not mean the feature works — check the tool is actually **bound** in production, not registered as `unconfigured()`. A post-review search found `RenderTool::bound` only in tests, so every real model call failed with "not bound" while the local sequence was sound.

## An exclusion list that mirrors a permission catalog will drift and silently widen a grant

When a grant rule is shaped "this umbrella scope implies every matching scope **except** those named in
list L", L is a second copy of the write-scope knowledge that the catalog already holds. Two copies
drift: a scope added to the catalog and forgotten in L is silently granted to every legacy umbrella key.
Nothing fails — the catalog is complete, the docs are unchanged, every test is green — and a key meant
for reading becomes a full mutation credential. Measured shape: two `*.write` scopes lived in the known-
scope list but not the exclusion list, so the legacy umbrella implied both and reached all 42 mutating
tools of that family (delete server, delete files, restore backup, send command, create users).

- **Derive L, or assert the relation.** Either compute the exclusion set from the catalog (every scope a
tool declares as write), or ship a test that enumerates the catalog and asserts the umbrella denies every
one of them. A hand-maintained literal list with no equality/containment assertion is a defect waiting for
the next scope.
- **Audit the whole structure whenever you touch it.** Editing that function obligates reading the
  complete list against the complete catalog, not just inserting your own entry. A pre-existing omission
  in the same array is now yours to report: it is a live escalation even though someone else introduced
  it. Name the missing entries and what each unlocked.
- **A function's doc comment is not its contract.** Read the branch logic to establish what the umbrella
  actually covers before writing an assertion or a new tool against it — including whether it reaches
  `.read` scopes at all, which an "except write scopes" summary does not tell you.
- **A comment you add must be true of the whole function**, not only of your addition. Asserting the
  umbrella covers "non-read scopes except explicit writes" while a sibling entry violates that turns
  your new comment into a false claim about existing code.

### Quantify an authorization hole before reporting it

An escalation an owner cannot size is one he defers. Compute, from the live store and the real catalog:

- the active keys and each one's actual scope set, via a read-only query;
- for each, the count of tools reachable as configured vs. reachable under the narrower grant — the
difference is the escalation's real surface;
- whether the excess path was ever **used**: audit rows naming the mutating tools, with the most
destructive ones counted explicitly so "zero" is a stated finding rather than an omission.

"The only active key reaches 119 of 119 tools, would reach 77 under the fix, and the audit log shows it
calling a file-write tool once with zero destructive calls" is actionable. "There is a scope escalation"
is not. Report key names, prefixes, counts and tool names only — never key material or secrets.

## A validator that fails open on its error path is not a validator

Audit every guard's failure branch, not just its rejection table. The typical
control is written as a list of bad inputs, and a security review that only
checks the list confirms the guard handles the cases its author thought of. The
defect lives one line away, in the branch where the guard **cannot decide**.

Measured shape, in a URL guard meant to stop SSRF:

```rust
if let Ok(addresses) = resolve(&host) {   // resolution FAILED -> block skipped
    for a in addresses { reject(a)?; }
}
// falls through to accept
```

The reasoning that produces this is always plausible — "let registration survive a
transient DNS outage; the request will fail closed later" — and it is backwards for
a boundary: a caller who controls the name answers NXDOMAIN (or SERVFAIL) at
validation time, gets a private-pointing host stored, then serves the private
record when the guard is not looking.

Rules:

- **Distinguish "invalid" from "unknown", and treat unknown as invalid.** Any
error, timeout, empty answer, or unparseable result from the thing the guard
depends on must refuse. "Could not check" is never "checked and clean".
- **A positive control must be built on proven-good input, not on absence of
input.** A test asserting acceptance with an empty resolver result passes for the
wrong reason and *locks the fail-open in*. It also means the acceptance test breaks
when you fix the guard — which is the signal that it was testing the bug.
- **Never let a test reach the network to prove a security property.** Inject the
resolver. A test that asserts acceptance via live DNS on a name that does not
resolve only ever passed because of the fail-open; it will fail in an air-gapped
build and pass on a flaky one.
- **One disallowed answer among several disqualifies the whole result** —
round-robin must not be usable to slip a forbidden target in beside permitted
ones.
- **State the residual window.** A resolve-then-request guard has a TOCTOU gap.
Narrowing it is worth doing; claiming it is airtight is a false assurance, and the
code comment should say which it is.

Sweep for the pattern across the codebase once found — `if let Ok(`, `.ok()`, and
`unwrap_or_default()` on the input to any check are the same shape in disguise.

## Finding acceptance

A remediation finding closes only when its required property passes through the intended interface at the exact candidate or deployed digest. Preserve rejected findings across rounds. Do not verifier-shop or downgrade a finding because a test is unavailable.

## On-demand references

| Need | Load |
|---|---|
| Route identity, data-class ceilings, fallback, and verifier rules | `skill_view(name='hermes-model-routing')` |
| Candidate pinning and independent acceptance gates | `skill_view(name='candidate-acceptance-verification')` |
| Delegation, worker candidate contract, and stop conditions | `skill_view(name='evidence-gated-agent-orchestration')` |

Load only the branch required by the active ticket; do not preload provider or project runbooks.

## Stop conditions

Stop on unknown route identity, protected-data exposure, missing route proof, capability-floor failure, verifier non-independence, scope drift, unavailable classifier/state owner, or an effect request without separate named owner authority.

## Completion checklist

- [ ] R3/R4 preflight and approved data-class route recorded
- [ ] Stable findings map properties to gates
- [ ] Candidate worker tier matches the contract
- [ ] Sol or the named verifier was actually independent, read-only, and exact-candidate pinned
- [ ] Negative/runtime/migration/money-path gates ran as applicable
- [ ] Evidence matches the candidate/deployed digest
- [ ] Hermes acceptance and production-effect authority remain separate
