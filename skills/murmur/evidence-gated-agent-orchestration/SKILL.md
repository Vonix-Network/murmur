---
name: evidence-gated-agent-orchestration
description: Enforce risk preflight, immutable pins, candidate-only results, independent verification, evidence-bound acceptance, separate effect authority. Use for delegated work, R2 mutations, R3/R4, releases, deployments, security, billing, production operations, audits, or insufficient worker self-report.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: autonomous-ai-agents
---

<!-- provenance: hermes-oro:autonomous-ai-agents/evidence-gated-agent-orchestration sha256:1969451d8da70096; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Evidence-Gated Agent Orchestration

Apply one state machine across workers and domains:

```text
`DRAFT -> PREFLIGHTED -> ASSIGNED -> CANDIDATE_COMPLETE -> VERIFYING -> ACCEPTED`

**Ledger discipline.** Any durable status file you maintain for autonomous work must be writable *only* by a gate that can fail. A status flipped by an unconditional command, a missing brief, or a fixed `true` produces a ledger that reports progress while nothing happened — the most expensive failure mode, because it looks like work. Two refusals to build in: an item with no real gate command is REFUSED, and an item whose brief cannot be read is REFUSED rather than gate-tested against an unbuilt tree. When a gate fails for a reason unrelated to the code (wrong expected filename, unbuilt prerequisite), fix the gate rather than recording a code defect.
                              \\-> BLOCKED                 \\-> REJECTED -> ASSIGNED/ESCALATED
```

Workers return candidates. Hermes owns durable state. A verifier recommends a verdict. A named human separately authorizes consequential effects.

## Canonical project preflight

Before dispatching or pinning Vonix work, bind the named project to one canonical folder and one GitHub lineage. Home, Venary, and Social are separate; reject sibling/historical/generated/runtime roots and cross-project writes as scope drift.

## Risk preflight

Fill `templates/risk-preflight.json` before consequential tools or delegation. Classify the highest applicable dimension:

- R0: conversation only;
- R1: read-only inspection or disposable local draft;
- R2: bounded reversible local/git-safe mutation with deterministic checks and no protected domain;
- R3: security/correctness-sensitive logic, auth/RLS, data migration, billing/control-plane, production state, external write, deployment, or arbitration;
- R4: destructive/irreversible, credentials, live money/billing enablement, broad production, publish/release, or high-impact security. **R4 still requires an immutable pinned plan and the owner's separate effect authority.** Use the constitution's proportional review chain: deterministic gates first and one contract-satisfying independent read-only verifier by default for review-required candidates; a parent-gates-only exception must be explicit in the immutable pin or owner direction. A second reviewer needs a named justification, and neither provider failure nor worker preference lowers the requirement.

Any unknown in security, data integrity, financial impact, production impact, or reversibility is at least R3. The implementing lineage may propose but never downgrade R3/R4. Use an approved Sonnet-class route for risk/data classification and taint labeling. Apply the current owner provider exclusions in `hermes-model-routing` before every auxiliary call, including classification and probes; configured accounts and historical recipes grant no authority. Sensitive ingress must bypass logged G0I and use an authorized route whose data ceiling permits it, or stop with `E-SENSITIVE-ROUTE`. Keep classification and implementation distinct. A default reviewer preference never authorizes protected-data transmission.

For protected R3 metadata/control-plane work, require a classifier pin before protected-source inspection or implementation. The pin identifies approved roots/source classes, exclusions, minimum output schema, inspection/privilege method, deny behavior, retention/output constraints, threat assumptions, gates, and distinct lineage roles. If the approved classification route is unavailable, stop protected classification, inspection, and implementation with `E-SENSITIVE-ROUTE`. Non-sensitive UI/static work using synthetic or explicitly public fixtures may continue.

The implementer may work after an external classification pin but cannot classify, verify, accept, enable, or expose the same lineage. The selected contract-satisfying verifier verifies read-only and never substitutes for classification or acceptance. Every material root, schema, data-class, scope, actor, or artifact change invalidates downstream evidence and returns to the earliest affected state.

## Ticket and pin

Pin observable requirements, risk dimensions, allowed/denied paths, side-effect authority, acceptance profile, verifier class, and stop conditions. Reject vague requirements until mapped to executable or inspectable gates.

Create an immutable session pin separating decisions/authority, protected invariants, observed facts, and hypotheses. Pin base/candidate identity, dirty-tree policy, toolchain/targets, scope, prior attempts, artifacts, and effect authorities. Hash canonical JSON with the top-level `pin_digest` field omitted, sorted object keys, compact separators, UTF-8, and list order preserved. Never silently edit a pin; issue a successor with `supersedes_pin_id`.

### Exact code-candidate pinning

For a correctness-sensitive repository change, create the candidate packet from the actual worktree after the final intended edit and hash the binary patch (for example, `git diff --binary <base> -- <scoped paths> > <artifact>.patch && sha256sum <artifact>.patch`). Record the base revision, branch/worktree, scoped paths, patch digest, toolchain/target, and gate commands together. Recompute the patch digest after every edit; any post-pin change, including formatting or test-only changes, creates a successor candidate and invalidates the earlier verifier result.

Run deterministic gates against that exact candidate and preserve the command's own exit status when teeing output (`set -o pipefail` plus the pipeline status), then parse the runner's summary for pass/fail/total. Do not accept a green-looking log whose pipeline status was lost.

**Reconstruct an exact candidate from a worker bundle before independent review.** A worker may report a commit/tree that exists only inside a Git bundle or an uncommitted worktree, while the branch ref remains stale. Do not treat the bundle header or worker prose as candidate identity. Fetch the bundle into a clean repository that already contains the required base ancestor, check out the exact advertised commit, and compare the reconstructed tree with the worker worktree. If the worker worktree contains untracked source or tests, copy the scoped tree into the clean repository, stage it, and compute the resulting tree hash; it must equal the advertised tree before review. Keep generated caches and build output excluded from that comparison. This produces a reproducible read-only verifier target without mutating the branch ref.

## Dispatch and candidate packet

Give workers the ticket, pin path/digest, allow/deny scope, output contract, gates, artifact directory, and failure protocol. Route by risk and verifiability using `hermes-model-routing`.

**An enumerated finding list is not a mandate.** When the owner says "review and fix the whole codebase", "get it production ready", or "make sure my system is capable", handing the strongest available model your own inventory of gaps caps it at your imagination — and the inventory was produced by keyword scans and diffs against reference implementations, which only find what they were pointed at. The model then faithfully completes a mediocre list and reports success.

Split the two kinds of instruction:

- **Constraints are yours to state and non-negotiable**: gates stay honest (never edit a test to pass), mutation-prove any new gate, preserve the design language and licensing boundaries, stay inside the named repository, commit as you go, do not deploy.
- **Scope is theirs to judge**: what to fix, what to build, what to *delete*, and which of your items are not actually problems. Say explicitly that your findings are examples of the *kind* of thing wrong, and invite pushback on them by name — "if something I listed is not a genuine problem, say so and explain why" is the sentence that makes a competent model disagree with you instead of performing compliance.

A release pass that can only add is not a release pass; name deletion as a valid and expected move. When the model is stronger than the inventory, the inventory is the ceiling.

**A worker that dies mid-pass may have already finished the work.** A provider quota or payment
error kills the process without a report, and the assumption that a failed run produced nothing
is wrong often enough to cost a full re-implementation. Forge's own shutdown message is not
status: inspect the tree before deciding. Read `git status` for uncommitted files, run the
workspace check, and run the suites the task was supposed to satisfy. Work that compiles and
passes its gates is recoverable regardless of how the agent exited, and committing it with an
truthful message about *how* it arrived is correct — but verify first, and never commit an
unverified agent's leftovers as though the exit code proved something. Record the distinction in
the commit: authorised recovery of in-flight work, not a blind commit.

## Measure the baseline before the change, or you cannot prove the change

Before accepting a large replacement — an overhaul, a rewrite, a new implementation of a
subsystem — run the suite the change must satisfy **on the untouched tree first** and record
the count. A suite that is already red makes every later regression indistinguishable from
pre-existing breakage, so the acceptance question ("did this break anything") becomes
unanswerable no matter how green the post-change run looks.

1. Run the gate twice before starting. Identical results mean deterministic; differing
   results mean the suite itself is unreliable, and that is the first finding.
2. Record `pass / fail / total` as the baseline, and name the failing suites explicitly.
3. Classify each failure from the exact assertion and full stdout/stderr. If the runner only prints suite names or a tail, rerun the affected suite on the pinned base and candidate before changing code or scheduling another full sweep. Compare finding identities, not just counts, to attribute inherited failures.
4. If a suite's own mutation or restore step hits a read-only mount, run that unmodified suite on writable disposable copies of both pins. Require the positive case, mutation rejection, and byte-for-byte restore; keep the reviewed source read-only. Distinguish harness errors and incomplete runs from product defects.
5. Restore the baseline (fix, or explicitly quarantine with a listed reason) *before* the replacement work, or record the baseline as the accepted comparison point in the plan. Preserve the original red aggregate; after triage and correction, rerun the complete suite on the exact successor. Report whether each run preceded or followed the checkpoint commit; matching bytes do not make a pre-commit run post-commit.

**Quarantine must be explicit and listed; a silent skip is the fail-open version.** A suite
that disappears from the run is worse than a red one, because the next reader counts the run
as passing. And a shell runner's exit status is not the suite's: piping a summary through
`tail` returns the pager's status, so a failing run reports exit 0. Read the runner's own
summary line and its exit code.

**A test that fails after a merge may be describing an older product.** When a merged branch's
suite goes red on correct behaviour, read the assertion's own reasoning before touching either
side: it often encodes an implementation detail that legitimately changed while the test's real
purpose is narrower. Narrowing the assertion to its intent — with a comment naming what is now
true and citing the production site that emits it — is legitimate. Deleting the test, or
adjusting the product to satisfy a stale expectation, is not. The distinction is whether the
assertion's *stated purpose* still fails; if only its incidental detail changed, the detail was
never the test.

**A branch's purpose may already be implemented by a different route.** Before merging a stale
branch, grep for the *behaviour* rather than the branch's own symbol names. A directive like
"memory should be lookup-driven" can be satisfied by a comment and a code path that predate the
branch and share none of its identifiers — reading the subsystem's own statement of its
invariants is the check, not grepping for the branch's function names. Likewise a capability can
be present-but-broken rather than absent: a guide constant documenting a tool is not the tool's
injection path, and conflating them produces a confident "still not implemented" that is false.

Workers may return only `candidate_complete`, `blocked`, `needs_escalation`, or `failed`. Require pin/candidate digests, changed artifacts, requirement disposition, exact commands/probes, target/cwd, timestamps, outcomes, exit codes or structured results, artifact hashes, assumptions, unresolved items, side effects, and next action. Confidence is never evidence.

### Privileged channel-route admission and execution

For a privileged channel or forum route, resolve the transport's real event thread/channel ID and verify the exact guild, configured parent, forum relationship, actor access, and effective bot permissions **before** the public allowlist, attachment download, typing indicator, provider call, or reply. A failed or unavailable candidate must be dropped, never reclassified as public; parent-channel IDs are not substitutes for forum-post thread IDs.

Revalidate at the final executor boundary, not only in the pipeline: enforce the enabled tool allowlist, exact schema, canonical arguments, tenant/object/file scope, and serial admin-call policy there. Reject malformed, missing, alias, batch, deferred, or replay-wrapped arguments; provider decoding must never normalize malformed input into `{}` because no-argument tools could then accept an invalid call. Keep public concurrency policy separate from admin serialization.

Give privileged turns a distinct session/history/telemetry namespace containing guild, parent, thread, and actor. Do not write admin prompts, tool results, or replies into public/player history or review lanes, and do not let retries or compaction collapse that namespace into a user-only key. Readiness must depend on the actual verifier and adapter instances/capabilities that will run, not a compile-time installed flag; fail closed when either is absent.

For privileged channel routes, classify the raw transport event before optional parent/thread enrichment and before the public allowlist. If a candidate could belong to the privileged surface, missing parent evidence must deny or quarantine it; never let the disabled or unavailable privileged verifier turn it into an ordinary public turn. Test the raw event shape, not only an enriched fixture, because enrichment can hide the bypass.

When the same independent gate rejects two successor candidates for the same boundary, stop the repair loop and escalate with the exact rejected pin, findings, and missing runtime prerequisites. An explicit owner instruction may reopen a bounded successor loop, but it must name the remaining defect class, preserve the rejection state, and require a fresh independent review after each successor; it never lowers the contract or turns a source-only foundation into acceptance. If the same high finding persists after the reopened pass, escalate rather than repeating broad rewrites; report the active path and drill as incomplete when the verifier, adapter, or executor needed for the requested path is absent.

A worker's "tests pass, mutation-proven" is a claim about the tree it built, not about integration. Three failure shapes recur and each costs a review cycle:

- The feature compiles and its unit tests pass while **nothing in production calls it** — a registry entry left at `unconfigured()`, a constructor only invoked in tests. Grep for the production bind site.
- The crate that received the new type passes and **a sibling consumer does not compile**, because an exhaustive match elsewhere never got the new arm.
- A guard is validated on the path the worker tested but the same data reaches a client through a second, unvalidated path.

Require the worker to name the production call path, not just the test names, and run the workspace-wide gate — not only the changed crate's — before treating integration as green.

## Stopping a session does not drain its queue

An interrupt ends the **running turn**; it does not necessarily cancel admissions that were
already accepted behind it. A session with queued prompts keeps draining them — calling the
provider and billing — after the operator believes work has stopped. This is the mechanism
behind "requests keep arriving when I am not running anything": the visible conversation is
idle while a session still holds work.

After interrupting anything that had more than one prompt in flight, prove quiescence rather
than assuming it:

1. Read the session's pending admissions and its running flag over the gateway RPC
   (`session.resume` returns `pending[]` with per-admission `admission_id`/`status`, plus
   `running` and `execution_generation`).
2. Cancel every `queued` admission explicitly (`prompt.cancel` per `admission_id`) and
   interrupt the `started` one (`session.interrupt` with the current generation).
3. Re-read and require `pending == []` **and** `running == false`. Only then is the session
   quiescent enough to reuse its writable root.
4. Record the before/after admission ids in the run's evidence folder.

A session whose queue was never drained can also silently **re-run discarded work**, so treat
"cancelled" as unproven until step 3 passes. When cancellation cannot be proven, dispatch into
a separate successor tree and carry the unresolved-queue risk explicitly rather than reusing
the root.

## Independent verifier

A valid verifier:

1. runs in a separate execution without hidden worker reasoning;
2. uses another model family or a human;
3. is read-only and lacks deploy/publish/effect authority;
4. starts from the pinned candidate;
5. records an expected check plan before reading worker conclusions;
6. reruns gates and does not reuse worker exit codes;
7. checks regressions, forbidden effects, and activation/runtime paths;
8. preserves rejection until the candidate changes or an adjudicator documents a false positive.

For a locked verifier contract, use only its currently authorized independent route and record the exact provider/model. Do not use a forbidden provider, a Hermes role label, role-play or a native child as a substitute for the required independent execution.

**A peer lane re-deriving your numbers is corroboration, not independent verification — and it is never acceptance.** When the reviewer is a collaborating lane rather than a pinned read-only verifier, two limits apply and both must be stated in the report:

- **Scope the corroboration to what the peer could actually reach.** A reviewer with access only to public repos can confirm published figures and nothing about your private tree, your live service, or your running process. When they say so ("your measurements I take as reported"), record that boundary explicitly rather than letting a paragraph of agreements imply the whole candidate was checked. Separate *reproduced by the reviewer* from *asserted by you* in the evidence table.
- **A peer's correction is a lead to re-derive, not a verdict to paste.** Apply the same test you would to a worker's self-report: re-run the check yourself before adopting their narrowing. A reviewer can be right about the mechanism and still understate the defect, so the corrected claim usually differs from both the original and the review.
- **Peer agreement does not move the state machine.** The candidate stays `CANDIDATE_COMPLETE`; only the acceptance path (deterministic gates on the exact pin, then the contract-satisfying verifier) advances it. Record the peer review as evidence *input*, not as a verification event.

When the owner is absent and a peer lane is carrying the review, the honest posture is: report what you measured, what they independently reproduced, what each side took on trust, and what remains unrun.

**Verifier requirement follows the current immutable review contract and constitution.** The default for review-required candidates is parent deterministic gates on the exact pinned candidate followed by one independent read-only verifier; a parent-gates-only exception must be explicit in the pin or owner direction, not inferred from provider availability or a model preference. A second reviewer requires an explicit owner request, a named lane contract, a genuine unresolved conflict, or a high-impact security/production dispute. Whichever state applies, deterministic gates on the pinned candidate stay mandatory and the owner still authorises every consequential effect separately.

## Acceptance and effects

**EGY workflow (owner directive): build → owner review → swarm fix loop.** When the owner names an EGY gate, the build lane produces a candidate, the candidate is presented for owner visual/functional review, and a repair swarm is dispatched only after owner review findings. No deploy or swarm fix runs before the owner's review disposition is recorded. Treat "deploy locally on .78" as an owner-review sandbox, not a production release.

Accept only if every required property and gate passes at the exact candidate digest, verifier independence is valid, unresolved blockers are empty, and observed effects remain within authority. Hermes records acceptance; it does not authorize effects.

Deploy, publish, message, destructive operation, irreversible migration, credential action, billing enablement, DNS/public cutover, broad production change, and permanent service retirement each require separately pinned named owner authority. Acceptance never implies it.

**"Deploy on preview" is not EGY review.** The word deploy in a build brief does not authorize a preview cutover. When the owner redirects to EGY, undo means: verify the live preview target is untouched (readlink + release mtime + unchanged symlink), kill orphaned discovery probes, and report the untouched evidence. Never stage a successor onto the preview root before the EGY review gate clears, even if an earlier instruction said "deploy on preview."

**A binary built over a dirty tree matches no commit, so it cannot be reviewed.** Before a release build, confirm the tree is clean or build from a fresh worktree detached at the exact pinned commit — otherwise the artifact you deploy corresponds to no state anyone can reproduce, and "it works on the tree I tested" is unverifiable afterwards. Then prove the running process is that artifact rather than the file on disk: compare `sha256sum /proc/$(systemctl show <unit> -p MainPID --value)/exe` against the built hash. A copy that landed but failed to start, a unit that restarted into a rollback, and a service reporting `active` all look identical from the filename alone.

**A deployed binary is stale until a no-op rebuild says so.** Running the release build again and getting `Finished ... in 0.3s` is the cheap proof the artifact matches the current tree; a rebuild that actually compiles means the artifact was older than the code. Build timestamps also mislead across a starved machine, so treat a command that *reports* it finished as stronger evidence than an mtime.

## Evidence quality and escalation

Good evidence is reproducible, candidate-bound, durable, and independently rerun. Source presence, prose confidence, a screenshot without a pinned target, service-active without readiness, and a worker test summary are insufficient.

**A security boundary claim needs an adversarial probe, not a review of the guard's intent.** Writing a validator, listing the keys it refuses, and reporting "forbidden keys are rejected" is not evidence that hostile input is stopped — the guard can be correct about keys and blind to values. Before claiming a boundary holds, construct the bypass yourself and watch it succeed or fail: a payload that passes the check it was supposed to fail is the finding, and it is cheaper to find it than to have it found later. Negative tests named for the guarantee ("injection is refused") prove nothing when they only exercise the shape the author anticipated.

- `E-RISK-AMBIG`: elevate classification; at least R3 meanwhile.
- `E-RISK-RAISED`: stop effects and issue successor pin.
- `E-SENSITIVE-ROUTE`: retain the data ceiling; use a currently authorized classified route or an explicitly permitted sanitized envelope, or stop. Never select an owner-excluded provider.
- `E-STATE-OWNER`: normalize worker acceptance to candidate.
- `E-SOL-PREFLIGHT`: stop a misrouted review; resolve the currently authorised verifier route without using an owner-excluded provider.
- `E-EVIDENCE`: reject and rerun the named gate.
- `E-CONFLICT`: Sonnet arbitrates; high risk gets fresh evidence.
- `E-AUTHORITY`: stop and request named authority.
- `E-REPEAT`: escalate repair tier after two same-gate failures.
- `E-PROVIDER`: use same-risk approved fallback; never lower risk.
