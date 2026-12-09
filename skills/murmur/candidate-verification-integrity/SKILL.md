---
name: candidate-verification-integrity
description: Use when verifying changed candidates or recovering worker/verifier outputs. Preserve exact candidate identity and durable evidence.
license: MIT
author: Oro / Vonix
version: 1.1.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/candidate-verification-integrity sha256:8bf31ac4eee9d9b2; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: category -->
# Candidate verification integrity — compact router

Use whenever a worker, reviewer, or verifier reports against a candidate that may have changed, been mirrored, regenerated, partially inventoried, or resumed after interruption. This skill complements risk and acceptance controls and never authorizes effects.

## Always-loaded contract

- A verdict is valid only for the exact candidate, path set, runtime/config state, and evidence it inspected.
- Before treating a failed required check as a code defect, read the check's provider details and classify it as code failure, provider-unavailable, rate-limited, or account/billing state; preserve that classification and never bypass a security gate merely to turn the status green. A provider-unavailable review is missing independent evidence, not an approval.
- Before deployment, run production readiness with the supervisor's real environment loaded and separately read back each dependency endpoint it requires; an interactive shell that omits `EnvironmentFile` can report false missing-path/MCP failures, while a host PASS does not waive candidate audit or reviewer requirements.
- Worker prose, exit codes, timestamps, confidence, source presence, process state, and stale manifests are not identity proof.
- Preserve original checkout and unrelated dirty changes; distinguish source, candidate, artifact, runtime, deployed, and release identities.
- **A clean `git status` at the start of a session is not evidence the tree is yours.** Where more than one agent session shares a checkout, another session can commit between your first read and your write. Re-read `git log --oneline -1` and `git status --porcelain` immediately before every commit, and re-read `git log` before any deploy, rather than trusting the check you made when you started. If `HEAD` moved, your work is still yours to commit, but the base for any rebuild changed underneath you and every gate you ran is now against a different tree.
- **Check whether the DEPLOYED artifact was built from `HEAD` before promoting anything.** Build the current `HEAD` (with your changes stashed) and compare hashes against the live binary. A mismatch means deploying your candidate ships every commit between the deployed baseline and `HEAD` — other people's unverified work goes to production inside your change. Measured: a deployed binary sat seven commits behind, including a prefilter rewrite, a session-TTL change and a 1,600-line feature; promoting a one-file formatting fix would have carried all of it. The honest options are to deploy only after those commits are separately gated, or to leave the fix undeployed and prove it on a scratch port.
- Reconcile canonical repository lineage from live Git state before hashing or promoting: read `git remote -v`, `git worktree list --porcelain`, branch/ref, `git rev-parse HEAD^{tree}`, and actual version metadata. Treat stale generated guidance as advisory; if the requested release exists on another exact ref/worktree, stage an isolated successor from that ref rather than rebuilding or mutating an older checkout.
- Recompute manifests and dependent evidence after every material repair, support-file change, generated-file change, or cleanup artifact.
- Pin manifest identity with two unambiguous digests: write the final manifest first, set `manifest_sha256` in the pin to the raw manifest-file SHA-256, and store the canonical sorted-item digest separately as `manifest_items_sha256`; never overload one `sha256` field with both meanings, because a verifier cannot reconcile a self-referential raw-file hash with an internal canonical digest.
- Build compiled candidates from an explicit `--manifest-path` and a unique target directory when multiple worktrees exist, then hash the resulting executable and read back `/proc/<pid>/exe` or the deployed path; a successful Cargo run in a neighboring worktree can otherwise produce a plausible but wrong artifact.
- When integrating an isolated worker built from an older tree, compare each changed path against the live successor before copying. Transfer only the minimal applicable hunk with a three-way merge; copying the worker's entire file can silently revert newer security repairs. Re-pin and rerun the affected build and tests on the merged bytes.
- For direct parent recovery of interrupted, dirty candidate trees, hash each owned changed and untracked source path, compare its `HEAD` baseline with the chosen successor per path, and copy byte-identical-baseline paths into a fresh isolated tree. If a failed three-way merge may have clobbered the successor side, reset that tree to its pinned successor HEAD and clean only the isolated tree before transferring files; direct whole-file transfer is acceptable only when the path is explicitly pinned and the parent-owned deltas are enumerated and reapplied immediately. Transfer a diverged path by its smallest applicable hunk; never overlay an older security-sensitive file. Record source roots and hashes in the pin, run independent workspace roots' gates separately, and check the pin before each gate. On a repair or format change, stop accepting predecessor gates, create a successor pin and rerun fresh checks; a formatter that changes files while a verifier is reading them invalidates that review.
- For generated visual or packaged asset candidates, inspect the files themselves
  and verify provenance, exact path inventory, dimensions, byte sizes, hashes,
  responsive/crop variants, and rendered behavior at required breakpoints. A green
  asset-generation gate does not prove product integration; run the served/runtime
  gate separately and record integration defects on the downstream card without
  changing the pinned candidate under review.
- Before dispatching a verifier that must run a designated gate script, compare the script's expected data paths and keys to the pinned schema and preflight the exact command. A helper exception or missing summary is verifier evidence unavailable—not a candidate defect or acceptance; preserve the output, correct only the helper/packet in a successor, rerun affected gates, and obtain a fresh exact-pin review.
- A verifier must be independent, read-only, fresh, exact-candidate-pinned, and durable; missing, partial, malformed, or transport-only output is no verdict.
- Make verifier launchers fail closed on packet/setup errors: use `set -euo pipefail`, validate the brief and candidate paths before launching, capture the actual verifier exit status separately from wrapper cleanup, and require a non-empty parseable verdict whose candidate identity matches the pin. A wrapper that exits zero after failing to read its brief or producing an empty output file is transport/setup evidence, not an independent verdict.
- Preflight the delegation backend before dispatching a route-pinned verifier. If it rejects optional fields such as skill pins or runtime caps, retry only without those unsupported fields while retaining the explicit model/provider route; never silently fall back to a profile default, and record any route mismatch as unavailable evidence.
- Treat provider quota, billing, authentication, or transport rejection as unavailable verification, never as a candidate verdict. Preserve the failed transcript, then use one preflighted independent route (prefer a read-only CLI lane for a bounded review) without changing the candidate or weakening the contract.
- Keep deterministic build/test gates parent-owned when the verifier is read-only. Do not require a read-only reviewer to run Cargo or another tool that writes package locks, target caches, journals, or generated files; attach the parent’s exact full-log result for that gate and have the verifier inspect source and evidence instead. A reviewer-side write failure is unavailable evidence, not a code failure or a pass.
- When reviewing a routing change, enumerate every existing match arm for the tool name before accepting an insertion. Add one authoritative production arm and prove the exercised entry point reaches it; duplicate arms can compile while remaining unreachable and falsely suggest coverage.
- For API-parity candidates, compare not only success SQL but also validation order, stable error codes, audit names, and redaction. Return a stable write error without database detail, and make safety guards fail closed when their prerequisite query errors; a green path that leaks diagnostics or treats an unreadable guard as zero is not parity.
- Inventory callable coverage from the authoritative production catalog and a live `tools/list` response, then inventory HTTP routes and their actual handlers separately; permission-scope strings, grep hits, source-present names, and a count inferred from one layer are not tool coverage. A scope can exist without a callable tool, and a tool can be routed through a separate internal plane, so reconcile name, schema, scope, dispatcher arm, handler, and live response before reporting parity.
- Before implementing an admin-parity tranche, resolve the execution surface for each capability (site MCP catalog, API dispatcher, internal Discord plane, or direct service handler) and record the mapping. Do not add a plausible implementation to a neighboring surface merely because its module has a similar name; the candidate must exercise the same entry point the owner will call.
- When the requested tool count and endpoint grouping do not arithmetically agree, preserve the exact contract and stop to reconcile it before declaring coverage. Grouped operation tools are acceptable only when their schemas, authorization, audit, and error behavior explicitly cover every named endpoint; never use a convenient partial read tool as evidence that its related write endpoint is covered.
- Derive an MCP JSON schema from the full accepted REST round-trip, including nullable values emitted by existing dashboard/list payloads, not only from the happy-path create example. Represent accepted nulls explicitly (for example a string/`null` union) and add a catalog regression assertion; a server that deserializes `null` is still incompatible with clients that validate the advertised schema before sending it.
- For async write paths that check a safety condition before mutating, use the database driver's owned transaction object and lock the guarded parent row when the schema permits it; a hand-issued `BEGIN`/`COMMIT` sequence can leave cancellation or dropped futures with an open transaction, while a non-atomic check/delete admits a race. Lock the child rows whose mutable status can invalidate the guard before counting them too: a parent-row lock blocks new foreign-key references but does not block an existing child from reopening through a status-only update on another connection. For refusal results, preserve the structured error and safety count, set the MCP error envelope, and make text-only output say refusal/error rather than `PARTIAL` or completed work.
- When a verifier contract names a concrete CLI/route, execute that route literally and prove it from the launcher banner; a native delegation child, model label, or prompt claim is not route evidence. If the pin, manifest, brief, launcher, transcript, and verdict disagree, preserve the mismatch, issue a metadata-only successor when bytes are unchanged, and rerun the named route.
- Audit every producer-to-consumer channel and detached task on a hot path. Bound heartbeat, handoff, command, and payload queues or give critical control events an out-of-band slot; a nonblocking send only hides backpressure and can turn a stalled consumer into heap growth or stale control state.
- Never expose credentials, protected payloads, or raw sensitive logs in packets or diagnostics.
- Treat model names in filenames, prompts, reports, and candidate IDs as claims; execution provenance requires an exact route pin plus independent runtime evidence.
- Keep builder, reviewer/verifier, repair author, and deployment/effect lineage separate; a successor inherits bytes or findings, not the predecessor's builder identity.
- Do not treat a process-local mutex as proof of a one-per-durable-key external effect. When two processes share the durable state and the effect is awaited externally (for example, first-message creation), reserve the key atomically in durable state before the await, bind the result only from the reservation owner, and define crash/failure handling that cannot silently permit duplicates; if the adapter cannot provide that contract, fail closed and label the cross-process property unavailable. After binding, keep the recovery generation bound to the same external identity before clearing the reservation; a stale unbound backup can reopen the slot after primary loss. Refresh the bound presentation after the first await so concurrent accepted mutations cannot leave the initial durable message indefinitely stale. Treat a generic external-send error as ambiguous unless the adapter proves no effect occurred: retain the durable reservation for reconciliation rather than releasing it and permitting a duplicate. A comment admitting that synchronization is process-local is a scope limitation, not acceptance evidence.
- When an independent verifier identifies a repair, the verifier (not the parent orchestrator) authors the complete repair brief from the exact pinned candidate and verdict; pass that brief verbatim to the builder. Require the packet to include the exact reproduction path/hash, observed failing assertion or values, invariant-level acceptance criteria, and required focused controls. For command/control-plane parsers, recognize the reserved command prefix before tokenization so malformed ordinary chat is not intercepted, reject unknown flags before mutation, and reject a flag-looking token used as a value; permissive parsing silently turns malformed input into an authorized action. For state machines, test repeated terminal transitions as normal refusals rather than relying on assertions or duplicate history. If the verdict lacks that complete repair packet, request a verifier-authored continuation/companion packet; do not silently paraphrase the finding into an implementation brief. A parent may add only transport metadata (such as absolute paths and output filenames) without changing the repair contract. Any resulting edit creates a successor pin and requires fresh parent gates plus fresh independent review.
- Preflight builder-tool capability against the brief before dispatch: if a native-only builder cannot compute hashes, byte counts, git status, or executable gates, perform those identity checks in the parent immediately before dispatch, persist the exact evidence and scope, and have a verifier-authored continuation explicitly consume that evidence. Do not let the builder stop on an already-proven identity gate or silently downgrade missing checks to pass.
- Define rendered-output acceptance over the complete response, including shared footer, navigation, helpers, sidebars, serialized data, and dynamic routes—not only the target component. A card-count test can pass while forbidden titles, links, or assets leak through a shared layout path.

## Builder-model provenance

Use this before reporting who or what produced a candidate:

1. Read every exact candidate pin in the lineage and record candidate ID, root, superseded parent, route mechanism, model ID, and route probe.
2. Confirm the pin against execution evidence tied to that root: launcher/CLI logs showing model resolution and actual request/stream activity, plus a transcript or structured result naming the same candidate. A prompt, filename, or self-reported summary alone is insufficient.
3. Build a parent-to-successor-to-deployed table and label `builder_model`, `reviewer_model`, `repair_author`, and `effect_route` independently. Do not call a Grok-polished or parent-repaired successor Gemini-built merely because its base candidate was Gemini-built.
4. To exclude an alternate model, search the complete relevant evidence set—pins, route logs, transcripts/results, candidate tree, and retained archives—for exact and normalized model aliases. Report `no evidence in inspected scope` rather than an unscoped absolute negative.
5. Hash the provenance records and retain the evidence paths. If route identity, execution evidence, lineage, or exclusion scope is missing or conflicting, return `E-PROVENANCE` and fail closed.

## Canonical project gate

Verify the candidate root against the project boundary before hashing: one canonical folder and one GitHub lineage per project, with Home, Venary, and Social separate. Reject sibling/historical/generated/runtime roots or cross-project scope drift.

### Deploy-time divergence when the live checkout is dirty

A candidate that branched from the live checkout's `HEAD` is **not** necessarily current against that checkout's worktree. Before promoting it, resolve these separately — an ancestor check on commits proves only the first:

1. **Ancestry:** `git merge-base --is-ancestor <live-head> <candidate>` — confirms no divergent history.
2. **Worktree currency:** hash each uncommitted live path and compare against both the candidate commit and the candidate's *parent*. All-differ-from-both means the live worktree carries work the candidate lineage never received.
3. **History membership:** for the paths that differ, search the candidate's full history for the live bytes (`git -C <cand> log --all --format=%H -- <path>`, hashing each revision). Content found in an older commit is a stale copy the candidate would revert; content found nowhere is a live feature the candidate would delete.

Any path in the third category makes fast-forward promotion destructive regardless of a clean ancestry check. Committing the live worktree first, then rebasing the candidate onto it, preserves both; do not treat "the candidate builds and its tests pass" as evidence the live tree is current.

Before any promotion, capture a verified restorable backup of the uncommitted work (`git diff > patch`, preserve `git status --porcelain`, archive untracked paths excluding dependency and build-output directories) and prove restorability with `git apply --reverse --check <patch>` against the live worktree. A reverse-check pass means the live tree can be returned to its exact pre-promotion bytes. Confirm the patch write-path before relying on it; when you need `diff`/`patch` behavior rather than content, do not let a tool whose contracted use is reading files stand in for the writer.

## Gate accounting for workspace and integration runs

- Discover every gate precondition from the test tree before naming the run: search each environment variable and classify it as a fixture root, process isolation (`TMPDIR`), browser override, or product setting. Do not replace a test variable with a similarly named runtime setting; import/setup tests may use a dedicated `TEST_SCRATCH`, while browser fixtures may use `ASTRON_TEST_CHROME` or PATH discovery rather than `ASTRON_BROWSER_BIN`.
- Run workspace tests from a fresh uniquely named scratch root and a private `TMPDIR` whenever any test uses `std::env::temp_dir()`; otherwise stale journals, browser profiles, or singleton sockets can create false counts and hide the actual candidate result. Record the complete variable set and the isolated paths in the evidence.
- Treat serializing a test as a concurrency repair only after the lock is present in the candidate and the focused test is run with multiple test threads. A serial-only command without the candidate lock is diagnostic evidence, not acceptance; hold the lock across the entire environment-mutating fixture lifetime, including teardown.
- Report the exact command and exit status from the full log. A truncated background notice, a commit-message summary, or an aggregate total without per-binary attribution is not enough to establish a gate. If a tool-layer timeout or transient single-test failure interrupts a run, inspect that no child compiler/test process remains, preserve the failed log, then rerun the same exact candidate command from the same isolated target; report the final complete rerun only after its full log passes, while retaining the interruption as unavailable/transient evidence rather than silently folding the two attempts together. **Bound every parent-owned build/test gate at launch** with an explicit wall-clock timeout appropriate to the suite and a completion marker that records the command's real exit status; a background process that remains alive without progress is a blocked gate, not a monitoring task. Treat a long-running parent gate with no terminal result as no verdict: capture its log tail, process tree, elapsed time, CPU/progress signal, and last test; do not edit, commit, or launch repair against the shared checkout while it executes. Once the timeout or a conclusive zero-progress diagnosis is reached, stop only the owned process tree through the approved process-control route, then verify that no compiler/test child, lock, or port remains. Preserve the incomplete run as blocked evidence, quarantine the dirty candidate in a separate worktree, and rerun the exact candidate gate from a fresh quiescent target before interpreting failures or repairing code, because stale test processes can hold build/worktree resources and edits can race the bytes under test. Repeated status checks without a bounded recovery action do not advance the gate.
- Treat aggregate passed counts as accounting, not behavior coverage. Name dedicated tests for cancellation, EOF/drain, refusal, persistence, and negative controls; if a path is only exercised by a smoke probe or source inspection, state that boundary instead of implying automated coverage.


Tests that pass are evidence only if they would have failed against the defect they claim to cover. Before
citing a suite as proof for a fix, run the fix **disabled** and confirm the test goes red; restore the fix
and confirm it goes green. A test that passes in both states validates nothing and is indistinguishable
from a passing suite in every report, which is exactly why it survives review.

Failure shapes this control exposes, all observed in practice:

- **Vacuous assertion.** A set relation like `all == claims + returns` holds trivially when all three are
  zero. Assert on a non-empty fixture, and state the count the test expects.
- **Count equality standing in for value equality.** A parity gate that checks row counts, symbol presence
  and byte totals passes while the bytes are wrong — verified by tampering one generated value and watching
  the gate stay green. Compare the value vector element by element, print the first differing index with
  both values, and keep counts *alongside* that comparison rather than instead of it. Prove the gate can
  fail before citing its green, and re-prove it on the final formatted tree, since formatting and generator
  fixes land after the first pass.
- **A gate that reads zero inputs passes vacuously, and the fix must not be leniency.** After rewriting the
  same gate to compare values, the next failure was `scalar tables were found but contained no integers` — a
  "tokens > 0" guard firing because the C sources spell entries as enum names. Relaxing the assert to accept
  empty would have restored the vacuity. Instead make the reader count *entries* rather than integers, and
  keep a non-zero assertion on both the table count and the entry count. A non-zero guard is only useful if
  the thing it counts is the thing that exists.
- **Unreachable helper.** A new classifier/validator is unit-tested but never invoked on the production
  path, so its tests pass while behaviour is unchanged. Grep production call sites for the symbol; a
  helper with only test callers is dead code. Test through the production entry point, not the helper.
- **Grep-satisfied no-op.** A change lands in a file that holds several same-shaped declarations
  (multiple constant arrays, several config structs, parallel term lists), and the edit goes into a
  neighbouring one. `grep -c <new value>` then finds it and reports success while the exercised
  behaviour is untouched. Never verify a declaration edit by grep: call the real predicate and print
  its verdict (`println!("{}", looks_offtopic(text))`) or assert through the production entry point.
  Before editing, list every same-shaped declaration in the file and confirm which one the call site
  reads.
- **Wrong-mechanism fixture.** The fixture never triggers the failure being tested — e.g. a stub whose
  error path is unreachable for the inputs chosen, so the "failure" never occurs and both implementations
  behave identically. Confirm the fixture actually reaches the failing branch before trusting a pass.
- **Self-inconsistent assertion.** A pinned invariant copied without checking the real value (an ordinal,
  an enum order, a constant) that happens to hold only under a coincidental ordering.
- **A checker poisoned by its own tree.** A validator that greps source text for a marker (`"ENV_PREFIX_"`,
  a forbidden symbol, a doc claim) is satisfied or defeated by whatever else lives in that tree — including
  test fixtures written by a different change. A fixture that needed a literal of the scanned shape taught
  the checker the marker existed, so the self-test that should have caught a falsely claimed feature passed
  silently. Two rules: give fixtures a value the scan does not match (build the literal at compile time),
  and when a self-test's PASS count changes without anyone touching the test, treat that as a defect until
  proven otherwise — the count moving is the only symptom.

The control is cheap and must be run whenever a fix is claimed on a defect class where a silent pass is
plausible: correctness, item/item-loss, money, state transitions, and any "the guard now prevents X".
Record both results — the disabled-state failure and the restored-state pass — as the evidence, not just the
final green run.

- Bound every live test double to the requests its test actually sends, or give it a short explicit timeout. A mock that waits forever for hypothetical extra rounds can make a valid integration path look hung and can prevent the suite from producing a verdict; exact request counts make missing calls fail visibly.

### A mutation that does not reach the code is not a control

A red mutation run is evidence only when it failed on an *assertion* naming the test you disabled. Two
non-controls both exit non-zero and read like success: a mutation that does not compile (references a
field/signature that no longer exists), and a mutation applied to a plausible-decoy symbol in the wrong
module while the exercised implementation sits elsewhere. Grep the log for the language's compile/import
error markers and require a named failing test; grep for *every* definition of the behaviour and confirm
which one the production entry point calls before choosing the site. When a mutation passes clean, suspect
When a mutation passes clean, suspect the mutation before the test. Full treatment, including the `\r?\n` and count-after-write traps:
`verification-before-claiming-done` → "Your own verification harness lies in three predictable ways".

- **Require an executed-test count when using an exact filter.** With runners that support exact-name filtering (including Cargo), use the fully qualified test name or omit `--exact`; then require `running N tests` with `N > 0` and a named failing assertion. A result such as `0 passed; 0 failed; ... filtered out` is an unexecuted control, because a short filter can miss module-qualified tests while still exiting zero.
- **Compile a Rust test binary once before running multiple filters.** `cargo check` and `cargo test` use different profiles, and a large channel crate can spend more than each per-filter timeout compiling dependencies before any test runs. Treat those timeouts as unavailable build evidence, not test failures; run one bounded `cargo test ... --no-run` against the same target directory, require exit 0 and a produced test binary, then run the focused filters and require each log to show `running N tests` with `N > 0`.

**Do not replace default-threading evidence with a serial-only pass.** When a timing-sensitive fixture flakes under normal workspace concurrency, increase its measured timing slack while preserving the intended expiry/order boundary, then repeat the focused test and the full default-threading workspace gate. `--test-threads=1` is a diagnostic control, not acceptance evidence, because it can hide contention and scheduler-dependent defects.

**Treat Rust static archives as a link-boundary decision.** If a host already links a Rust-bearing prebuilt library, do not suppress duplicate runtime symbols or assume a successful archive build proves linkability. Prefer a real shared Rust image for the production ABI boundary, then verify the final executable with `ldd`/`readelf -d`, verify required exports with `nm -D`, and prove there is exactly one Rust personality/runtime definition. A final native link and runtime-loader readback are required; Cargo success alone is insufficient. See `references/rust-native-link-boundaries.md`.

**A fired layout assertion is a data-integrity finding, not a portability nuisance.** When a
`_Static_assert`/`static_assert` on `sizeof`/`offsetof` fails — especially on a save file, wire format,
or on-disk struct — the realistic outcomes are corrupted user data, not a build annoyance. Never relax or
delete the assertion to reach green: fix the layout, then **prove it by compiling a probe that prints
`offsetof` and `sizeof` for the real struct** rather than reading the field order and concluding it is
fixed. A two-byte shift is invisible to inspection and fatal to a save file. Report both numbers as the
evidence. The usual cause is a bitfield storage unit: a compiler allocates the full declared width for
bitfields, so `u32`-declared bitfields that only need 16 bits push the next field out by two bytes, while
the same bits declared `u16` land correctly.

**Make offset/order mutations observable outside the inverse operation.** A wrong byte locator can still pass `decode → encode == original` when both directions share the same wrong mapping. Build a parent-authored fixture with an independently asserted decoded field, metadata, or checksum rejection, and require that assertion to fail under the mutation before citing the control.

**Find the implementation by symbol, not by filename.**
plausibly-named file (`sessions.rs`) silently proved nothing because the restore
path actually lived in `service.rs`; the test stayed green and the mutation had
simply never executed. Before mutating, run `grep -rn 'fn <symbol>' --include=*.rs`
across the tree and read the call site the production entry point actually reaches.
The mutation must also be *restored and re-verified green* — a leftover injected
`return` in a source file is a worse outcome than no probe at all, so `git status`
must be clean and the targeted test green again before you cite the evidence.

Two further non-controls read as success because they exit green rather than red:

- **Anchor that never applied.** The patch script asserts on an `old_string` that no longer matches,
  the write is skipped, and the suite runs against unmodified code. Read the mutation script's own
  output for its applied-marker before trusting the run; an `AssertionError` above a `test result: ok`
  is the mutation declining to run, not the test surviving it.
- **Semantically inert mutation.** The injected change still computes the original value — replacing
  an index expression with `index * 0` keeps returning element 0, so a read-after-write assertion
  stays satisfied. Before trusting green, confirm the mutation changes the value the assertion
  observes. When a mutation passes clean, suspect the mutation before the test.

## A skipped test is not a passed test

A test that returns early because its environment cannot satisfy it prints `ok` and is
indistinguishable from a test that ran. A worker sandbox that denies network, loopback bind, device
access, or writable scratch therefore converts the most valuable integration tests into silent green
no-ops, and the worker then reports `CANDIDATE_COMPLETE` on a suite that never exercised them. Expect
repeated identical false claims from this shape: the worker cannot discover the problem by running
more, because its environment is the problem.

- **Treat a skip as unexecuted, never as pass.** When a handoff says some tests "gracefully skip where
  the sandbox denies X", those tests carry zero evidence. Report them as unavailable, and do not let
  them inflate the passed count.
- **The parent environment is part of the gate.** Before accepting, run the skipped class yourself from
  a root that has the capability, and require the log to show the test names with no skip markers and
  plausible wall time. A loopback suite that finishes in `0.00s` did not open a socket. If the parent
  also lacks the capability, the gate is unavailable evidence — not a pass.
- **Require a non-privileged regression per privileged behavior.** Ask for tests that reach the same
  invariant without the blocked capability: drive the request handler with an in-memory frame instead
  of a socket, unit-test the error classifier directly instead of through the transport, call the
  parser instead of the CLI. A brief that only says "fix the bug" yields another unverifiable round;
  a brief that names the non-socket coverage yields a claim the worker can actually falsify.
- **Make the skip loud and narrow.** A skip must print a marker and match only the specific capability
  error. A broad `if let Err(_) = bind { return }` also swallows genuine failures, so the one failure
  that mattered looks exactly like the capability the sandbox lacked.

### "N failures are pre-existing" is a claim, and a cheap one to check

A worker reporting *pre-existing* failures is asserting something about a tree it did not necessarily
build. Confirm it before repeating it, because the phrase functions as an exemption from the gate:
run the suite at the stated base and compare. Measured: a worker attributed 19 API and 10 Discord
failures to "sandbox socket-bind", while the base commit ran **0 failures** and its own branch also ran
**0 failures** — nothing was failing at all. An inaccurate pre-existing claim is more dangerous than a
plain failure, because it is the mechanism by which a real regression gets waved through under cover of
"that was already broken". Never carry the phrase into a report without your own baseline run.

The converse also holds: **do not conclude a test is absent from one name-guess search.** A grep for
`fn .*isolation|fn a_user_cannot` missed a test actually named
`panels_are_encrypted_write_only_and_isolated_by_user`, which looked exactly like a fabricated test
claim until searched by the API symbol (`add_panel`) instead. Enumerate tests by the function they
call, or grep the bare domain word, before accusing a worker of inventing coverage — and read the
body when found, since the question is whether it asserts the property, not whether a test exists.

## Derive counts from the full log, never from a window or an eyeball

Reported totals are claims, and the cheapest way to publish a wrong one is to count from a truncated or
unpaired log:

- **Never count from a truncated log window.** Gate wrappers that capture only the last few dozen lines
  contain only the final binaries' result lines, so summing them under-counts by an order of magnitude
  (observed: a 429-test run summed to 24). Either write the untruncated log to disk and parse that file with
  `read_file`/a script, or re-run the counting command with full output.
- **Pair each result line with the binary it belongs to.** Parse forward, remembering the most recent
  `Running …`/`Doc-tests …` line, and only then attribute the following `test result: ok. N passed`. A
  parser that regexes every `test result:` line without the pairing attributes counts to no crate at all
  and silently reports `0` or `1`.
- **Report per-crate and total separately, and say which is which.** "64 Famicom tests" and "429 workspace
  tests" are different facts; quoting one for the other is the error a reviewer will catch.
- **State the exclusion set for any source-line count.** `git ls-files rust` includes `Cargo.lock`, which
  changes both the file and line totals, and counting worktree bytes differs from counting `HEAD` bytes
  once there are staged or unstaged edits. Recomputed totals from a dirty tree are the working candidate's
  numbers, not the committed pin's — say which tree each figure describes, and never mix a stale figure
  from the previous pin into a successor's record.
- **Recompute from the artifact you are about to pin**, after the last edit. A count taken before a repair
  patch is predecessor evidence.

## Report what the suite cannot catch, not only that it passes

A suite's coverage boundary is part of the verdict. State which required properties no test exercises and
which were verified only by reading source, and require that distinction from independent reviewers too.
Passing tests plus an unrun scenario is a weaker claim than it looks and must be labelled as such.

Run the reviewer as **read-only** when its findings would otherwise be self-certified. A reviewer that
hot-fixes its own findings is no longer independent and its "fixed" claim is unverifiable by anyone,
including the parent. Take the findings, apply the repair in the parent, then re-run gates — and re-verify
against a freshly pinned tree, because a repair invalidates the review that preceded it.

### Freeze integrity during review

A review verdict is valid only for the bytes the reviewer actually read. If you run any mutation probe
(negative control, revert, A/B) **while** a reviewer is reading the tree, you have invalidated its pin: the
reviewer will report hash divergence and the verdict covers neither the old nor the new state cleanly. Do
not mutate the tree under review. Either run probes against a separate copy and hand the reviewer a pinned
snapshot, or wait until the reviewer has produced its verdict. Expect a careful reviewer to detect this and
report it — treat that as the correct outcome, not noise.

- Run negative controls in a separate disposable worktree before dispatching the final review, then remove
  the worktree and verify the reviewed checkout is clean. The control must fail on the named behavioral
  assertion, not merely fail to compile, and the exact candidate must remain immutable while the verifier
  reads it.

## Minimum workflow

1. Reconcile live source/candidate roots, base identity, dirty state, allowlist, and prior evidence.
2. Enumerate the complete acceptance-relevant path set, including untracked/support files and exact artifacts. Make semantic absence checks scope-specific: distinguish removed feature/data markers from generic UI tokens, CSS class names, input attributes, or unrelated routes.
   - Before delegating or packaging a copied source snapshot, explicitly reject runtime-state directories that entered through a literal-home fallback (for example `crates/**/~/.*`, account/session/device JSON, credentials, journals, logs, or user databases). A small delta pin is not a complete source manifest: compare the full copied path set against the baseline and deny unknown account-shaped state before any worker receives the root.
   - When the owner explicitly authorizes local classification of suspicious files, inspect only the minimum structure needed to distinguish synthetic fixtures from live state. Record hashes, schema keys, counts, and test-like identity classification without reproducing salts, verifiers, tokens, cookies, IDs, or payloads. Preserve the contaminated predecessor as evidence, create a sanitized successor that excludes the entire runtime-state directory, regenerate the complete manifest, and rerun every artifact/review gate; prior worker exposure remains a provenance note rather than an automatic compromise claim.
   - Before dispatching the final review, grep the candidate's README/CHANGELOG capability rows against the source for self-contradiction (for example one row saying an endpoint is implemented and another saying it is not, or an unsigned/unpublished claim that disagrees with the build evidence). Correct docs-only in a successor pin; a review of contradictory docs certifies the wrong claims.
3. When the pin itself is a freshly created baseline commit over a dirty live tree, reconcile the destination directory's ignore rules against your copy-tool excludes **before** the first `git add` — an `rsync --exclude` list and the real repo's `.gitignore` drift, and a blanket `git add -A` silently promotes an excluded-by-intent build-output tree into the lineage. The mistake is self-concealing: the tree reports a clean `git status`, and the now-tracked directory stops showing as untracked noise. See `references/baseline-commit-path-hygiene.md`.
3. Recompute hashes, sizes, archive contents, runtime/config identity, and evidence freshness. For compiled frontends, verify source-level calls and their compiled aliases separately; minification may rename imports/functions without removing behavior.
4. If anything changed or drifted, create a successor pin and regenerate dependent manifests/gates.
5. Validate the verifier artifact against the exact pin, route, read-only boundary, scope, and required schema. For artifact handoff, re-read the current pin and acceptance record immediately before attachment; stale, superseded, or route-mismatched acceptance blocks sending even when artifact bytes and hashes are unchanged.
6. Record confirmed findings, blockers, unavailable evidence, effects, and owner actions without relabeling candidate evidence as acceptance.

## Dirty-checkout lineage audit

When a live canonical checkout is dirty and the owner suspects lost or reverted work, audit lineage before restoring anything:

1. Capture both `git status --short` and `git status --short --untracked-files=all`; report the compressed Git-entry count separately from the expanded file count. A directory entry may contain runtime data, archived deploy bundles, rollback copies, or attachments rather than source loss.
2. Record branch, `HEAD`, `git branch -avv`, `git log --all -- <path>`, and relevant candidate branches before interpreting a modified file. Preserve the entire tree; never reset, clean, or overwrite mixed-workstream paths during diagnosis.
3. Build an exact path index from candidate manifests, pins, acceptance records, and deployment records. Hash the canonical file against the pinned candidate and its candidate checkout, then classify each path as `candidate_match`, `candidate_drift`, `candidate_missing`, `historical_artifact`, `runtime_data`, or `unmapped_work`.
4. Treat a canonical file that exactly matches an accepted/static candidate as preserved candidate work, not lost work. Treat a candidate whose records say `NOT_PERFORMED` or whose live artifact differs as unactivated or partially deployed; do not call it deleted without proving absence from the canonical tree and retained candidate/archive roots.
5. For a service that executes directly from an editable canonical tree, read the unit's `WorkingDirectory`, `ExecStart`, fresh `MainPID`, and `ExecMainStartTimestamp` (for example, `systemctl show <unit> -p WorkingDirectory -p ExecStart -p MainPID -p ExecMainStartTimestamp`), then compare changed source/support-file mtimes with that start boundary (`stat -c '%y %n' <paths>`). Treat pre-start bytes as runtime-loaded candidates only when startup/import evidence reaches the module; treat post-start changes as not loaded until a verified reload/restart. Mtime is freshness evidence, not candidate identity or acceptance.
6. For generated frontends, verify the served HTML entrypoint and exact referenced bundle hashes, compare bundle build/mtime with the source-change boundary, and scan the bundle for semantic source-level markers. A route or feature marker proves only that compiled bundle version; it does not prove newer dirty source is live. A failed-build bundle or rollback directory is evidence of an attempted effect, never proof of what is live.
7. When reporting a dirty mixed worktree, lead with confirmed not-live user-visible changes, then live-but-inactive or unproven capabilities, then preserved live changes, and finally tests, documentation, deployment archives, attachments, offsets, and other non-platform artifacts. State the exact source path, served/runtime artifact, marker or probe, and remaining uncertainty for each classification.
8. If canonical bytes drift from the exact pinned candidate, stop acceptance on that pin and issue a successor pin; do not silently absorb later repairs, generated output, or neighboring work into the old verdict.
9. Separate source and generated artifacts from durable runtime data such as attachments, offsets, logs, and backups. Preserve the latter and do not report it as missing feature implementation.

Load `references/dirty-worktree-lineage-audit.md` for the reusable classification table and command recipe.

## Incomplete worker or verifier output

- A worker that exits on budget or turn limit after modifying files yields a partial candidate, not a completed result. Preserve the pre-repair evidence, inspect the exact dirty tree, run parent gates, and issue a successor pin after any repair or cleanup.
- A read-only verifier may be unable to create its requested verdict file. Preserve its original transcript; recover a verdict only when a complete parseable contract object is present, write that exact object to a parent-controlled evidence path, hash the recovered file, and record the relocation. Missing or prose-only transcript output remains `BLOCKED`.
- Recompute candidate identity after recovery and distinguish unchanged baseline findings from candidate-introduced scope. Do not alter an inherited auth/data/production boundary without a separate owner-scoped decision.

## Environment-killed runtime gates and gateway recovery

**Diagnose the environment before re-running a failing gate. Retrying an unchanged command against an
unchanged environment reproduces the same failure and burns the budget.** When a copy, extraction, or
launch produces a wrong-looking result — a file that should have content showing zero bytes, a directory
that does not appear, a process that exits before logging — check free space and inode availability first,
and check whether a previous run left a resource held (a listening port, a lock file, a background
process). A silent truncation is the signature of a full filesystem: the tool reports its own error per
file, but a wrapped script can lose it and the parent sees only a missing or empty artifact.

- **Before rerunning a compiler after an I/O or disk-space failure, capture `df -P -B1 /` and `df -i /`,
  inventory the project target and verification scratch roots with byte counts, and confirm no cargo,
  rustc, or test process still owns them. Remove only exact, completed, regenerable target/cache paths;
  preserve source, evidence, runtime data, and active work. Re-read path absence and `df` after cleanup,
  then rerun the identical gate with a fresh log. This prevents a second compile from consuming the
  remaining blocks while leaving the original failure misclassified as a code defect.
- **Treat a live control-plane database separately from build caches.** A healthy SQLite `quick_check`
  plus a recovered filesystem does not prove compaction completed: record its size, WAL size, journal
  mode, and holder PIDs, and run VACUUM/optimize only through the application's offline maintenance
  command after every writer is stopped. If a live writer prevents maintenance, report disk write
  capacity as recovered but database compaction as pending; never delete the database or session history
  to make the gate green.
- **A gate that fails on infrastructure is not a candidate defect.** Report it as an environmental
  blocker and say which layer failed. Do not restate it as evidence about the code, and do not let an
  unverified gate quietly become verified because the code is otherwise green.
- **Clean up superseded scratch before blaming tooling.** Reclaim your own completed verification copies,
  temporary trees, and cache directories first; they are the reason the filesystem filled up.
- **Re-check the artifact the gate actually consumed after any retry**, since an earlier truncated copy may
  still be on disk and will make the retry look like it passed while testing nothing.

When a candidate runtime or wrapper ends with `Killed`, `SIGKILL`, or exit `137`, classify the termination before retrying or blaming the candidate. Exit `137` proves that the observed process received `SIGKILL`; it does not identify whether the kernel killed a host service, a cgroup member, the Forge child, or whether an external supervisor/user terminated it.

1. Preserve the wrapper output, child/runtime logs, timestamps, process status, and candidate/artifact hashes. Do not rerun an interrupted restart, stop, launch, installation, or other side-effecting command solely because the gateway or session returned.
2. Use read-only host evidence to attribute the kill: kernel `dmesg`/journal OOM records, service/cgroup identity, `memory.events`, `memory.current`, `memory.max`, `memory.peak`, `/proc/meminfo`, swap state, and the preserved process tree. Keep exact child attribution separate from wrapper attribution.
3. Distinguish at least four outcomes: global host OOM killed an unrelated/control-plane process; runtime cgroup OOM killed the candidate process; supervisor/user termination; or candidate-native crash/fatal error. If the evidence only proves host-wide pressure or cannot identify the Forge child, report `environmental runtime blocker`, not `candidate defect`.
4. Preserve partial loader evidence as partial: exact JAR discovery, metadata, entrypoint loading, Mixin configuration preparation, and pre-`Done` progress do not prove target-class transformation, server readiness, client rendering, or crash resolution. A server `Done` line would still not prove a client render path.
5. Mark the blocked gate explicitly in the manifest/disposition and list what remains unavailable. A new attempt requires a fresh, memory-safe disposable environment and a newly captured gate; do not overwrite the original failed evidence.
6. Before acceptance, re-read the exact candidate status/tree/artifact hash and ensure no source, support file, generated output, or verifier packet changed during diagnosis. Any material change creates a successor pin and invalidates earlier gates/reviews.

## Stop conditions

STOP on any hash/path drift, stale or incomplete manifest, missing support file, unknown alias/ownership, secret-bearing diagnostic path, verifier transport-only result, route failure, or effect beyond the allowed scope. Do not broaden search or silently absorb drift.

STOP on a fix whose test suite passes in both the fixed and disabled states; that is an unvalidated claim, not a verified one.

## On-demand references

| Need | Load |
|---|---|
| Reconcile ignore rules against copy-tool excludes when pinning a dirty live tree as a baseline commit, and keep the served artifact out of the pin | `skill_view(name='candidate-verification-integrity', file_path='references/baseline-commit-path-hygiene.md')` |
| Directly distinguish loader discovery from real packaged mod activation when application log markers are silent; probe a mod-owned command/path and verify disposable config/database side effects | `skill_view(name='candidate-verification-integrity', file_path='references/direct-packaged-activation-probes.md')` |
| Full lineage, generated-artifact, verifier, runtime, secret-safe, and recovery procedures | `skill_view(name='candidate-verification-integrity', file_path='references/legacy-full-runbook-20260822.md')` |
| Classify `Killed`/exit-137 runtime gates and preserve evidence after gateway interruption | `skill_view(name='candidate-verification-integrity', file_path='references/environment-killed-runtime-gates.md')` |
| Verify Rust static/shared link boundaries against a host with an existing Rust runtime | `skill_view(name='candidate-verification-integrity', file_path='references/rust-native-link-boundaries.md')` |

The reference is the preserved prior full skill, including branch-specific gates and exact procedures. Load only the branch required by the candidate.

## Verification

Return the exact candidate/pin identity, complete path-set disposition, manifest/hash checks, verifier artifact and route identity, findings/blockers, unavailable evidence, and effects. Never claim acceptance from a worker summary or clean process exit.
