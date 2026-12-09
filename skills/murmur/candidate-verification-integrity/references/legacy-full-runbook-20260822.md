# Preserved full runbook

This file is the pre-optimization body of the skill. It is lazy-loaded; the compact router retains the always-loaded authority, safety, stop, and acceptance rules.

# Candidate Verification Integrity

Use this class-level skill whenever a worker, reviewer, or verifier reports PASS/FAIL against a candidate that may have changed, been mirrored, regenerated, or partially inventoried. It complements risk/acceptance skills; it does not authorize effects.

For dirty multi-loader candidate completion, use `references/vonixguardian-candidate-completion-gates.md`: select only current-version primary artifacts, expand untracked directories before identity hashing, distinguish historical generated artifacts from current outputs, and write/read back a durable candidate report.

## Core rule

A verifier result is valid only for the exact candidate, path set, and runtime/config state it inspected. Worker prose, exit codes, timestamps, confidence, and source presence are not candidate identity proof.

### Source-root and deployed-release lineage

When a task has an original checkout and a new candidate, treat source-root identity as an acceptance gate, not an implementation convention:

1. Record separate immutable tuples for the canonical/original root, candidate root, build workspace, staged release, active `current` target, service unit, process command line, and public hostname. A shared `HEAD` or release label does not prove shared content or correct lineage.
2. Never launch an editing worker with the canonical/review checkout as its `cwd` when the task calls for a new candidate. Create a detached worktree or byte-preserving isolated copy first; make the worker pin name, `cwd`, allowed paths, and effect exclusions agree. A worker's “candidate-only” prompt cannot compensate for an editable original root.
3. Before staging, re-read `git status --porcelain=v1 --untracked-files=all`, `HEAD`, `HEAD^{tree}`, and per-file hashes for every dirty/inherited path in both roots. Classify inherited owner changes explicitly; overlapping paths are not proof that the worker edited the original, and a clean `HEAD` is not proof that the dirty tree is clean.
4. Bind the build to the exact candidate root and record the build directory and build identifier. Materialize dependencies in an isolated build workspace when needed. Record a source manifest or equivalent per-file artifact manifest; without it, exact source-to-artifact content lineage is `UNVERIFIABLE` even if the release starts successfully.
5. Before any effect, compare candidate manifest → staged release → `current` symlink → service `ExecStart`/working directory → running PID/start time → public marker. A service-active state, HTTP 200, release name, or matching commit alone cannot close this chain.
6. During an incident, reconstruct four separate facts: source mutation, artifact build, release staging, and release activation/public exposure. Correlate session/tool history, exact commands, Git status/mtime/reflog, release metadata, symlink read-back, service journal, and public-edge evidence. Do not collapse them into “deployed” or infer attribution from timestamps alone.
7. If a historical release was activated without a source manifest, preserve it for read-only forensics and report the path mistake plus the exact-content uncertainty. Do not reset the original tree, overwrite the release, or roll back automatically; those are separate owner-authorized effects.

Use `references/source-root-and-release-lineage.md` for the reusable incident matrix and evidence recipe.

For disjoint security/control-plane successor candidates, copy the deployed implementation before editing and preserve unrelated owner changes. Treat every `server_id` read/effect path—including list, info, utilization, power, console, files, databases, backups, and internal post-effect verification helpers—as an authorization boundary. Apply the allowlist guard before context, filesystem, or network work; preserve the explicit truth table (unset/`*` wildcard, empty deny, nonmatching deny); and use fake-client negative probes to prove denial occurs before network access. When a dangerous mutation must remain source-compatible, hard-block it at entry without inspecting or interpolating sensitive arguments. Require a complete artifact manifest, exact changed paths, tool/capability inventory, rerunnable local probes, and explicit unresolved blockers before independent verification.

For the reusable Pterodactyl-specific matrix, including explicit-star coverage, filtered pagination metadata, and fail-closed `PTERODACTYL_LOCAL_UPLOAD_ROOTS` parsing, see `references/pterodactyl-mcp-allowlist-hardening.md`. For read-only `/mods` inventory/mod-metadata candidates, including FastMCP schema introspection, result-boundary checks, archive/parser probes, provenance checks, and non-Git scope evidence, see `references/pterodactyl-mcp-mod-tools-review.md`. For exact pinned v4 Sol-verification and report/root-integrity checks, see `references/pterodactyl-v4-sol-verification-notes.md`. For the reusable Minecraft crash-repair evidence fast path, see `references/pterodactyl-crash-repair-evidence.md`.

See `references/scoped-control-plane-candidate-repair.md` for the reusable offline probe and evidence pattern.

## Durable worker/verifier output and same-session recovery

For post-worker parent-gate repetition, concurrency-boundary regressions, exact packaged-artifact resource preflight, and authorized swap handling, use `references/parent-gate-repetition-and-runtime-resource-closure.md`. The reference is part of this skill's acceptance procedure, not optional cleanup advice.

A worker's clean exit, `exit 0`, progress sentence, session notification, or transport success is not completion evidence. Require a durable structured result at a parent-readable path, schema validation, exact session/lineage identity, candidate/pin digest, and artifact read-back. If the result is absent, empty, partial, or only a progress/cancellation envelope, classify the run as `E-EVIDENCE` / no verdict.

For long-running CLI builders, supervise the live process before considering recovery: inspect process state, candidate diff, and workflow artifact inventory, and do not launch a duplicate while the original worker remains active. Empty or uncaptured stdout is not itself a stall if the process is making file/build progress or durable artifacts are appearing. A worker may finish with a structured result and jars even when its stdout log was not captured; reconcile all evidence channels rather than relying on one log path. After the worker quiesces, rerun every required build independently from the exact candidate roots, inspect the log endings for explicit success markers, and validate artifact filenames, metadata, sizes, and hashes. Parent-owned reruns establish candidate reproducibility, not final R3 acceptance; explicitly hand off to the contracted independent read-only verifier.

After interruption, orphan recovery, cancellation, or a tool-output/permission failure, inspect the exact process, prior artifact, logs, session lineage, workspace, and candidate state before retrying. Do not duplicate the worker or silently start a fresh session. Prefer native same-session resume with a bounded prompt requesting the missing final artifact. If the resumed worker repeatedly tries to read a large pinned packet through a gated tool, construct a parent-owned embedded sanitized context from the already-pinned artifact and resume the same lineage with tools disabled; include only evidence-bearing fields, hashes, findings, and the required output schema. Never embed credentials, private session contents, or debug logs.

For independent Sol review, a provider error, timeout, partial output, missing durable verdict, or clean transport exit without a complete structured result is no verdict. Preserve the candidate as unaccepted. Retry only after inspection; issue a successor pin when source, scope, route, risk, or artifact identity changes. Never let a worker proceed from an unreviewed recommendation.

## Whole-codebase performance/concurrency audit route

For a read-only R3/R4 audit of response time, concurrency, server-thread work, queue pressure, database contention, or player impact, use one immutable Grok candidate audit → one independent exact-Sol review → same-lineage Grok synthesis. Keep the worker packet advisory: static source findings may identify correctness risks and candidate fixes, but cannot prove speed, MSPT, or no-lag behavior.

The reusable exact `grok-4.6` / `xhigh` / `200000` context dispatch, post-launch configuration check, multi-turn CLI recovery, SOL handoff, and synthesis gates are in `references/long-running-grok-audit.md`. A successful process exit, orientation sentence, empty report, or transport notification is not a completed audit. Revalidate the pinned HEAD, clean status, report hashes, model/provider identity, reasoning effort, context guard, and same-session lineage before synthesis.


1. **Freeze the claim** — record the report's inspected roots, path inventory, candidate/base identifiers, reference count, and any stated digests.
2. **Compare live scope** — enumerate the current candidate and calculate symmetric differences in paths, mirrors, references, generated files, and relevant configuration.
3. **Classify freshness**:
   - `current`: exact path set and candidate identity match;
   - `stale`: older inventory, missing/extra paths, or different mirror;
   - `scope_mismatch`: report inspected a different root, capability boundary, or runtime state;
   - `unverifiable`: identity cannot be reconstructed.
4. **Fail closed** — stale or mismatched reports cannot justify edits, acceptance, or rejection of the current candidate. Rerun the review from the current pinned candidate.
5. **Verify mirrored state** — for global/profile, source/generated, or canonical/mirror trees, compare content hashes for every acceptance-relevant file. Patch the canonical owner, synchronize the mirror, then re-read/hash both copies.
6. **Verify inventories** — every declared reference or artifact must exist; every relevant file must be declared; metadata headers and version/source stamps must be complete where required.
7. **Separate capability evidence** — configuration, skill prose, and historical maps are hints. Current signed/runtime manifests and live tool inventory override them; disagreement uses the narrower effective boundary.
8. **Report tersely** — disposition, candidate identity match, scope mismatches, fresh gates required, changed paths, and effect-authority status.
9. **Close the live candidate** — re-enumerate the live path set after edits and compare it with every manifest, backup, and prior report using symmetric differences. Recompute hashes for all acceptance-relevant files, detect unmanifested/new files, and compare parsed names, duplicate names, aliases/shims, and the runtime skill catalog. A matching count is insufficient when paths or routing differ. If any path, hash, reference classification, or catalog entry changed after a report, mark that report stale and rerun the relevant gates from a successor pin.

### Packaged-artifact provenance and runtime closure

Treat source-set/dev boot, packaged-JAR boot, and user-path execution as separate gates. A dev run that logs a mod loaded from `build/classes` or `build/resources` does not prove that the candidate JAR is loadable or active. Inspect the generated launch script and JVM arguments for source-set injection such as `fml.modFolders`, `InDevFolderLocator`, or equivalent; record those paths in the evidence and classify the run as source-set evidence. For packaged verification, stage an isolated temporary runtime containing only the exact hashed candidate JARs and required runtime dependencies, remove source-set injection, launch through the generated/declared server entrypoint, exercise at least one real user-visible path, and require a clean shutdown. If any of packaged boot, user-path execution, or clean shutdown cannot be run and observed, return `BLOCKED`, not `ACCEPTED`. If the runtime harness is unavailable, record the precise boundary and do not upgrade source-set evidence into packaged evidence. See `references/packaged-artifact-runtime-closure.md`.

When independent builds are possible, rerun them from the exact candidate roots and recompute artifact hashes afterward. A successful build and matching hash prove reproducibility of the artifact, not packaged runtime activation; retain the runtime gate separately. Treat `test` tasks reporting `NO-SOURCE` as a limited build sanity result, never as regression-test coverage.
10. **Inspect secret handling semantically** — verify that helpers and probes do not read raw credential-bearing URLs, environment values, credential stores, or token files merely to report metadata. Hidden output is not evidence of a no-read boundary; inspect intermediate variables and command arguments too.
11. **Treat static assembly as a separate freshness gate** — when a candidate includes a saved prompt-size or catalog artifact, rerun the exact command independently and compare the complete relevant metrics, not only counts. A count/hash match does not clear drift in prompt assembly, runtime catalog, or activation state. Report metric drift as a stale-artifact blocker until the successor artifact is regenerated; never infer provider cost or billing savings from character counts.

## Durable attachment-archive candidate checks

For ticket, Discord, or other remote-attachment archive successors, treat the durable byte store—not the metadata ledger or source URL—as the acceptance boundary:

- Recompute the exact pin's per-file hashes and sizes before and after review; keep inherited dirty-tree scope separate from candidate scope.
- Trace both normal sync/import and close/archive paths to the byte-capture function. Verify that remote downloads are HTTPS allowlisted, redirect-limited, timeout-bounded, size-bounded, and revalidated after every redirect.
- For storage safety, sanitize the final filename, constrain ticket/message components, and validate every parent component and the storage root with realpath/no-follow semantics. A lexical `startsWith(root)` check plus final-file symlink check does not protect writes through a parent symlink.
- Model the ledger as untrusted metadata. Before deleting the only remaining source, revalidate every attachment's actual regular-file existence, root containment, expected size/hash, and stored status. A non-null `storage_path` or migration backfill must never be treated as proof that bytes exist.
- Verify failure semantics at the destructive boundary: any missing, failed, unverifiable, or stale attachment must prevent source/channel deletion and leave a retryable reconciliation state. Do not accept a close path that commits a friendly success while deleting the source after metadata-only checks.
- Authenticated byte routes should require ownership/scope, explicit stored status, and realpath containment; transcript/JSON projections should prefer those durable routes and only expose source URLs as an explicitly labeled fallback when policy permits. Keep projection matching robust for missing/legacy attachment IDs.
- Check normal-sync error propagation separately from close fail-closed behavior. Swallowing byte-persistence errors while marking sync fresh creates silent archival gaps even when close later detects some failures.

See `references/durable-attachment-archive-review.md` for the reusable evidence matrix and failure cases.

## Interaction-surface candidate checks

When a candidate adds a Discord or other interactive UI surface, extend exact-candidate verification beyond render/send coverage:

- trace producer → permission setup → delivery → interaction dispatcher → authorization → mutation → response → cleanup;
- reject visible buttons, menus, or modals whose custom IDs have no registered handler;
- verify every component family used by the UI is routed (buttons, modals, string selects, user/role/channel selects); a handler branch without dispatcher coverage is unreachable behavior;
- verify owner/tenant authorization against persisted state, not only the displayed mention or button payload;
- preserve existing optional companion surfaces and tracking fields unless removal is explicitly required; direct owner-delete paths must perform the same companion cleanup as automatic cleanup;
- test fallback identity/permission lookup and delivery failure paths; mock-only send success is not live delivery evidence;
- for Discord voice-channel integrated chat, verify the installed library's concrete send behavior and, when its normal message-manager path is not valid, test the REST message route and returned message identity explicitly;
- verify the requested UX contract, not merely that a message exists: enumerate expected controls, payload validity, and functional semantics such as private/public visibility and member invitation;
- for room-management controls, distinguish room-scoped ACL operations from server-wide moderation: persist allow/deny state, deny room access with the complete relevant permission set, disconnect an actively banned member, protect the owner from self-management, and test partial-side-effect/failure paths;
- bind persisted authorization to the live resource boundary, not only the resource ID and actor: compare the stored guild/tenant identity with the fetched channel/resource identity before every mutation;
- treat Discord-plus-database actions as partial-failure workflows. For invite/ban/unban and privacy toggles, test API-success/database-failure, database-success/API-failure, mid-batch failure, disconnect failure, and rollback failure. Return explicit partial-result text and preserve/reconcile state rather than claiming success from one side effect;
- use tri-state permission updates (`true` = allow, `false` = deny, `null` = clear only the managed bit) when removing a room ACL. Do not delete the entire member overwrite, because that can destroy unrelated feature/category permissions. Verify the exact managed-bit read-back when available;
- constrain member-management actions to the intended room membership. A user selector may select any guild member, so kick/mute/disconnect flows must reject targets not currently in the room; unban may be allowed for an absent member. Never let a room panel become an accidental guild-wide moderation surface;
- validate failure reporting for movement/mute operations: count successful and failed disconnects, do not report “kicked” or “muted” when the Discord mutation failed, and keep the owner protected from self-management;
- audit every mutation entry point, not only the owner interaction handler: publish/interface, companion-thread, admin-delete, reconciliation, and cleanup paths also need the same guild/tenant boundary checks before Discord side effects;
- treat cleanup deletion failures as first-class state: do not silently delete tracking rows or report success when Discord deletion failed unless an explicit orphan/retry policy is proved and surfaced;
- validate Discord component limits and layout (maximum five action rows and five buttons per row), keeping destructive/member-management actions separate from basic room toggles;
- invalidate the review on every material source change and rerun the full relevant matrix. A review of an earlier candidate cannot accept a later patch, even when the patch only appears to fix a small routing or cleanup defect.
- when the owner authorizes planned feature waves back-to-back, continue from each accepted candidate wave directly into the next bounded implementation wave without an interim confirmation pause. This changes pacing only; retain successor pins, fresh independent review after every material edit, and separate final acceptance/effect-authority gates.
- after repeated same-lineage rejection waves, do not treat the growing chain as independent evidence. Repair only findings reproduced against the current pin, then stop for the contracted independent verifier; if the candidate keeps expanding or verifier evidence remains blocked, leave it rejected/blocked rather than running an unbounded loop.

### Durable interactive-resource recovery gate

For Discord interactive candidates, green mocks are insufficient without a durable recovery story. Verify that orphan/cleanup retries have a schema-backed queue or restart-safe alternative; timestamps use one bound, database-compatible representation; retry consumers re-check configured guild, resource identity, known occupancy, and room emptiness before destructive deletion; replacement occurs only after confirmed-missing results; panel/thread/message IDs are persisted and reused; companion resources are validated for both guild and resource type; and rollback restores both the original permission baseline and any prior managed ACL overlay. Add executable negative tests for each partial-failure path, not only static token assertions.

### CLI verifier brief construction

For any exact-candidate CLI verifier, construct the prompt from the frozen manifest rather than from narrative memory. Embed the pin ID/digest, candidate root, artifact path/hash, every scoped file/hash, required and forbidden archive entries, exact callback owner/method/descriptor/injection sites, and the dirty-tree policy. Map every embedded field to its actual pin JSON pointer (`candidate.*`, `scope.*`, `source_sha256.*`, or another declared location); never flatten a nested pin in prose and then require nonexistent top-level keys. The launcher proves the exact model/provider; the prompt records observed route metadata and must not claim routing from prose. Use an ordered check plan with one pass per check: a readable mismatch is `DEFECT_FOUND`, missing/malformed/inaccessible evidence is `EVIDENCE_BLOCKED`, and later checks become `NOT_RUN` after either terminal state. Use recommendation vocabulary that cannot be confused with Hermes acceptance, require JSON-only output with fixed keys and per-check status/details, and include `mutations_made:false`, blockers, unavailable runtime evidence, and an explicit route/effects separation. Forbid broad exploration, substitute evidence, parent-report reuse, writes, builds, runtime launches, and retry loops. This is a prompt-quality and evidence-boundary gate; it does not authorize acceptance or effects.

### Exact-candidate Sol verdict packets

For R3/R4 read-only verification of a dirty-tree candidate, finish with a durable, schema-versioned verdict JSON rather than a chat-only conclusion. Pin the repository path, branch, `HEAD`, `HEAD^{tree}`, tracked-diff digest, source-manifest digest, report digest, dirty-tree policy, and effect authority. Recompute identity after fresh gates. If a manifest uses directory aliases, expand them to concrete status paths before comparing; separately hash every manifest-listed regular file and record any directory-entry expansion.

Rerun deterministic gates independently with exact commands, working directories, exit codes, and bounded evidence. Worker reports and parent exit codes are context only. `pg_isready` or service-active state is an observation, not migration, RLS, schema, concurrency, readiness, or user-path proof. Source-string contracts, pure in-memory tests, source presence, and explicit fail-honest `503` handlers do not close live activation or database gates.

Fail closed with `BLOCKED` when required migration/RLS/grant read-back, PostgreSQL concurrency proof, runtime activation, deployment, or launch evidence is unavailable; never reinterpret missing evidence as a source pass. Keep acceptance separate from migration, deployment, publication, billing, DNS, restart, and production authority, with effects explicitly withheld. Include unresolved security IDs such as `SEC-FLEET-001`, concrete evidence locations, missing proof, external blockers, and residual severity.

The verdict packet should include: exact pin and identity recheck; fresh checks; security/correctness findings; migration/RLS/concurrency status; runtime activation status; launch blockers; unresolved residuals; acceptance disposition; performed/not-performed effects; and durable artifact path. Parse and validate the JSON after writing it, including schema, verdict, pin consistency, and artifact status. Use `references/exact-candidate-sol-verdict.md` for the reusable packet shape and Tectonic fleet example.

## Read-only routing/doctrine successor packets and mid-review drift

For packetized edits to active routing doctrine, `SOUL.md`, profile config, or durable memory, verify the packet as a proposed successor without mutating the live profile. Hash every declared live file before inspection, compare those hashes to the packet, and take a final hash read-back after route probes and semantic checks. An initial all-green baseline is not sufficient: any later hash, size, line-count, or mtime drift invalidates the packet until the changed state is reconciled.

Keep three path sets separate:

1. **Proposed delta paths** — paths the packet says will change (for example, one config leaf, one SOUL sentence, and one memory append).
2. **Packet-baseline paths** — the exact files and hashes the packet was built from.
3. **Live drift paths** — every semantic path that differs between the packet baseline and the final live read-back, including unrelated authorization/MCP scope leaves.

For YAML, use a duplicate-key-rejecting loader and report only structural types and changed paths; never print scalar values, credential-bearing lines, or environment contents. Build the proposed YAML candidate in memory, diff it against the packet baseline, and separately diff the live YAML against that same baseline. A candidate delta that is structurally correct does not absorb or waive unrelated live drift.

For SOUL and memory text, construct the proposed replacement/append in memory only. Check exact stale-phrase counts, changed-line count, required safety-marker preservation, append-line count/length, and secret/URL-like matches. Do not treat the absence of the proposed memory fact in live state as a defect when the packet is explicitly pre-mutation; do treat any unrelated memory drift or baseline mismatch as a stale-candidate blocker.

Run exact route proof through a bounded, read-only probe with output filtered to exit status and non-sensitive identity markers. Then repeat all baseline hashes. If any file changes during the review, or if live drift includes paths outside the proposed delta, fail closed, do not apply the packet, preserve effect authority as withheld, and require a fresh successor packet with regenerated hashes and independent verification. State whether the drift was authored by this verifier; if not, report it as out-of-band/concurrent without guessing attribution.

See `references/read-only-routing-successor-drift.md` for the replayable metadata-only matrix.

## Candidate identity closure for dirty repositories

A path list without per-file hashes and immutable base/tree identity is not acceptance-grade. Record and independently recompute HEAD/tree, tracked diff hash, complete status manifest, and hashes for every scoped tracked/untracked artifact, including tests, migrations, and the pin itself. Treat unrelated dirty paths as inherited residuals, but do not call the candidate clean or release-ready.

### Generated-artifact closure and verifier hygiene

Enumerate the candidate root recursively immediately before and after verification, including ignored/untracked generated files such as `__pycache__`, `.pyc`, coverage output, build caches, and temporary probe artifacts. Every observed entry must be either (a) included and hashed in the acceptance manifest, or (b) explicitly classified as generated/non-acceptance-relevant with a deterministic cleanup or exclusion rule. An unclassified generated entry is an identity-closure blocker, even when source and test hashes match. Prefer `PYTHONDONTWRITEBYTECODE=1` for Python probes, but do not treat that environment setting as cleanup or proof: pre-existing bytecode still requires classification. After all probes, re-enumerate and ensure the durable verdict itself is intentionally included or explicitly excluded according to the packet's manifest policy; any new acceptance-relevant file invalidates earlier reports and requires a successor pin.

**Freeze the packet before independent Sol.** A candidate report is not immutable merely because its source/tests are unchanged: builders or later helpers can rewrite report metadata, self-digests, manifests, or timestamps while a verifier is inventorying it. Finalize the report exactly once, validate JSON and its canonical self-digest using a non-self-referential recipe, compute the external full-file SHA after finalization, re-enumerate the root, then stop all writers before dispatching Sol. Do not embed a full-file hash inside the file it hashes; if an external pin is needed, record it outside the candidate report. During verification, treat any report hash drift, internal digest mismatch, or change between initial and repeated inventory as `REJECT`/`BLOCKED` packet-integrity evidence even when all source security probes pass. Run Python verification with bytecode redirected outside the acceptance root, and require the exact pinned test runner to complete in a writable disposable workspace; equivalent read-only probes do not silently upgrade an incomplete runner to acceptance. If a worker/delegation summary claims Sol but its actual transcript header or structured output identifies Luna, an alias, or another route, discard it as non-Sol evidence and relaunch the exact `openai/gpt-5.6-sol` Routera/Codex path. Do not let a later result for a superseded candidate override the verdict on the current frozen pin. See `references/frozen-report-finalization.md` for the exact canonical JSON recipe and one-write/freeze sequence.

For a durable verdict, record both the declared manifest entries and the expanded live root inventory, with per-file hashes for regular files. Do not silently omit generated entries, report files, or probe scripts merely because they are not source code; either bind them to the packet or state why they are outside acceptance scope. For exact Sol/Codex invocation containment, output capture, launcher-error classification, and provider-balance/no-verdict handling, use `references/exact-sol-cli-preflight.md` and `references/exact-sol-substantive-availability.md`; the latter is authoritative for the current provider selector and parent-gate `cwd` checks. For configurable performance forks and successor artifact closure, use `references/performance-candidate-config-closure.md`: bump and pin the successor, update stale metadata assertions, stage a fresh runtime with exactly one successor JAR, parse Forge TOML tables correctly, and separate cadence semantics from unconditional optimizations. If the builder report's path list and live inventory differ, mark the report stale/scope-mismatched and rerun the relevant gates before assigning `ACCEPT`, `REJECT`, or `BLOCKED`.

For long verifier runs, use `references/frozen-candidate-verifier-timeout-recovery.md`: freeze a source-only packet, stop all writers, bound the verifier, inspect the process/output/path set before any retry or kill, and treat timeout, empty/partial output, wrong identity, or verifier-created files as no verdict requiring a successor pin.

**Exact-digest closure is mandatory.** A claimed candidate digest is independently verifiable only when the candidate packet supplies (a) the complete acceptance-relevant path manifest, including tracked and untracked files, (b) the per-file hash or canonical content used for each entry, and (c) the exact canonicalization/serialization recipe. If the manifest is empty, the recipe is absent, or the live path set cannot be reconciled, mark the digest `UNVERIFIABLE` and fail closed with `BLOCKED`; never guess a digest algorithm from a matching-looking value.

**Scope aliases do not close inventory.** A report entry such as `changed_paths: ["mc-26.1/"]` is a grouping hint, not a complete path inventory. Expand directories and compare the report against a fresh `git status --porcelain=v1 --untracked-files=all` plus scoped tracked/untracked hashes. Any outside-scope dirty path must be explicitly classified as inherited and separately pinned, or the report is `scope_mismatch`/stale for acceptance.

**Conflict and artifact boundaries.** Recompute hashes for every report and auxiliary gate file, then compare candidate identity, path scope, disposition, and gate outcomes across them. A hash-current report can still be stale when its declared scope or digest conflicts with live state or another report. A matching production-jar hash proves package identity only; it cannot override candidate-digest, source-scope, runtime, or user-path blockers. Preserve `BLOCKED` when any required identity gate is missing or conflicting, and write a durable verdict that records the exact failed gate, evidence, and withheld effect authority.

Live Discord appearance, resolved permissions, interaction success, ACL persistence, and cleanup are separate runtime gates; unit/contract tests establish candidate behavior only, not production acceptance. A service restart proves only process activation—require module registration/readiness and fresh user-path evidence, and never infer current source loading from an active process in an editable tree without a restart/read-back gate.

For the reusable Discord/TempVoice review matrix and the integrated voice-chat REST caveat, see `references/tempvoice-interactive-surface-review.md`.

For same-session Claude Code continuation, parent-owned gate re-runs, readiness-blocker interpretation, and complete dirty-tree successor manifests, see `references/continuation-and-parent-gate-closure.md`.


For gateway candidates that preload skill bodies or planning contracts, verify the full activation and persistence paths—not just selector unit tests:

- The clean inbound message must be captured before injection and remain the only user-authored transcript value.
- Injected bodies must travel through an API-only or pinned ephemeral context and must not be appended to user text or persisted history.
- Verify that the first-turn-only gate actually pins the startup payload and that later turns reuse the pinned renderer without reinjection or system-prefix churn.
- On Discord, merge mandatory formatting/messaging skills with explicit channel skills, deduplicate, and enforce the cap; explicit bindings must not suppress baseline UX skills.
- Require focused tests for clean persistence, bounded selection, Discord baseline ordering, and activation-path coverage. A selector-only pass is insufficient evidence.

Keep these as candidate-verification checks; they do not authorize deployment, restart, or publication.

## Resume and incident-evidence discipline

When an owner supplies a screenshot, stack trace, or crash excerpt while an earlier candidate workstream is in progress, treat it as incident evidence for that pinned workstream—not as a new release/publication request. Recover the prior candidate and unresolved verifier findings first, map the excerpt to concrete source paths, and issue a successor pin when the candidate changes. Release, publication, and messaging remain separate effect-authority steps after fresh candidate-pinned gates and independent verification.

## Same-session patched-candidate reviews

When a candidate changes after review, resume the same external review session if its role, route, workspace, risk, authority, and read-only boundary remain unchanged. Ask for a fresh delta review against the exact current candidate, not a generic continuation. Before relying on the result, verify the session identity, current candidate/path scope, route/model mechanism, and read-only restrictions. Same-session continuation preserves useful orientation and cache context but is not independent verification; start a new pinned session when role, scope, route, risk, or lineage changes materially. Any patch invalidates acceptance evidence for the prior candidate.

For watchdog/performance incidents, require a structural hot-path check for unbounded iteration or queue work on the tick thread, plus a focused regression test proving the replacement remains bounded while preserving the functional cap. Do not accept a prose claim that an eviction fix is safe; verify the absence of the unbounded operation, the bounded replacement, focused tests, and the full relevant matrix.

## Unfinished dirty-candidate production repair

When a live service fails after an in-progress repository change, treat the dirty tree as an unfinished candidate—not as permission to revert it wholesale. First prove the failure boundary across the user path, proxy/upstream, service state, and source error; then create a byte-preserving backup of the exact failing file outside the candidate root. Compare the current file against `HEAD`, identify the smallest confirmed blocker, and repair only that blocker while preserving the surrounding work. Do not use a passing historical `HEAD` copy as the production fix unless the owner explicitly authorizes rollback.

For syntax/startup failures, run the language parser/checker before and after the repair, run the focused tests that exercise the changed module, then the full relevant suite, and only then restart the affected service under the named owner authority. Verify a fresh process lineage, listener, proxy/user-path response, CORS/preflight where applicable, and service journal startup milestones. Keep the backup path, exact changed path, pre/post hashes, restart evidence, and remaining dirty scope in the report. A service being active is insufficient; the live endpoint must return the expected contract. Any verifier result from before the repair is stale.

## Dirty-tree baseline and inherited failures

When a repository is already dirty, a failed full-suite gate is not automatically a defect in the current candidate. Bind the candidate's exact path set first, attribute each failure to touched paths or dependencies, and report out-of-scope failures as inherited residual blockers. Keep focused candidate gates separate from repository-wide status; do not patch sibling work merely to make the aggregate suite green. Any formatter, generated-file, documentation, or mirror change creates a successor candidate and invalidates prior verifier evidence.

## Credential-safe verifier and route diagnostics

Treat Hermes/Codex/Claude runtime state as potentially credential-bearing even when the requested task is read-only. Do not recursively content-search `/root`, `~/.codex`, `~/.hermes`, shell snapshots, session transcripts, environment dumps, auth stores, or cache trees to diagnose a provider/model route: snapshots and transcripts can contain raw bearer tokens, signed URLs, or exported environment values. Prefer a narrow, metadata-only probe of the exact launcher (`--version`, `exec --help`, provider/model names, config keys with values redacted) and a bounded route probe that returns a fixed marker. Never print, persist, or transmit environment values or matched lines from credential-adjacent paths.


When a provider lookup fails, distinguish launcher/configuration state from candidate state. Do not search broad filesystem history for a working credential or infer route availability from old transcripts; record the exact sanitized launcher error as a verification-environment blocker and preserve the candidate unaccepted.

For provider-config inspection, never use a content search over `config.yaml` or another credential-bearing config merely to locate an alias or endpoint: a matching line can contain an inline `api_key`, token, signed URL, or secret value and the search tool may return it verbatim. Use a schema-aware, metadata-only read that emits only provider names, endpoint origin, API mode, model IDs, and secret-presence/key-reference state with secret fields structurally redacted. Prefer the CLI's redacted status/config output when available; do not print raw config lines. If a protected value enters tool/session output, stop route probing and verification, preserve the candidate unaccepted, and require the incident boundary before any further work.

When a stubborn safety rule appears to survive edits, trace prompt provenance before changing anything: distinguish the installed Hermes binary/defaults, the active profile `SOUL.md`, auto-loaded skill bodies/references, and the outer system/developer wrapper. Removing text from `SOUL.md` does not remove a rule supplied by a loaded skill. Use `hermes prompt-size --json` for active inventory/size evidence and `skill_view` for the exact loaded source path; treat the skills index or prompt-size counts as inventory, not proof that a body is active in every invocation. Do not mutate material safety guidance in place; freeze a successor packet and obtain the required advisory review first.

For the reusable Hermes-to-Codex route separation, `HOME`/`CODEX_HOME` preflight, protected `ROUTERA_CODEX_KEY` binding, fixed-marker route probe, and credential-incident boundary, use `references/codex-routera-cli-preflight.md`.

## Independent-verifier availability and closure

A verifier that cannot execute because its provider/model route is unavailable, returns an authorization/plan error, or exhausts its execution budget has produced **no verdict**. Record `verification_blocked`, preserve the candidate as unaccepted, and do not substitute parent-owned checks, same-lineage review, worker prose, or a different role/provider route that does not satisfy the original independence contract. Retry only with an explicitly approved route preserving risk, data-class, role, and verifier independence; otherwise stop with the route's escalation code.

**Substantive Sol availability is separate from route reachability.** A tiny fixed-marker `codex exec` probe proves only that the launcher can reach the requested route and return a minimal response. It does not prove that a substantive review has sufficient balance/entitlement, context capacity, or durable-output availability. For the owner's exact-Sol workflow, first launch the candidate-pinned review with exact model `openai/gpt-5.6-sol` and no explicit `model_provider`; record the transcript header's actual provider. If that default route fails, reconnects, times out, or returns no complete durable verdict, inspect the output/process state and retry the same frozen candidate with the Hermes provider override `model_provider=routera_codex`. Read back the substantive transcript and output-last-message file for either route. A `403 INSUFFICIENT_BALANCE`/entitlement error, reconnect exhaustion, missing output, partial output, or prose-only response is `verification_blocked`/no verdict even when the marker probe passed. Preserve the frozen candidate and do not convert parent gates into independent acceptance.

**Exact Sol identity is part of the gate.** For locked Sol verification, the expected identity is the configured exact model ID `openai/gpt-5.6-sol` through the approved Routera/Codex path. A worker, native child, Luna review, or a CLI alias such as `sol` is not Sol evidence. Before using the result, read back the verifier transcript/header and structured output and confirm the model/provider identity, candidate pin, read-only boundary, and complete final verdict. If the route returns a model-not-found/404, partial output, or a result whose model is `openai/gpt-5.6-luna` (or any other non-Sol model), classify it as `verification_blocked`/`no verdict`, discard it for acceptance, and relaunch only with the exact configured Sol ID. Do not let a non-Sol `ACCEPT` override a required Sol gate.

After any material repair—including support scripts, references, generated files, or cleanup artifacts—regenerate the manifest and prompt metrics, then dispatch a fresh verifier against the successor candidate. A verifier result for the predecessor is stale even when the new edit appears unrelated.

## Backup/service-unit artifact consistency gate

For read-only verification of backup or credential-wiring repair candidates, treat the candidate as an artifact tree even when it is not a Git checkout. Bind the exact candidate root, compare it against the named base checkout by expanded path and per-file hash, and classify base-tree dirtiness as inherited scope rather than silently treating the base as clean. Inspect the unit, checked-in executable, offline structural tests, checksum/restore helpers, and operational docs together; verify the exact `LoadCredential=` source, `%d` credential path, checked-in `ExecStart` path, and absence of broad control-plane environment imports or inline DSN assignments. Use only synthetic DSN text and fake `pg_dump`/`pg_restore` tools for local execution; do not read credential files, environment values, databases, or live service state merely to report metadata.

Run both semantic offline tests and `systemd-analyze verify`. A unit that parses but references an absent/non-executable `ExecStart` target is a blocked activation gate, not a pass; retain the exact missing-path evidence and keep installation/runtime backup, offsite sync, disposable restore, RPO/RTO, and owner-authorized provisioning separate. A structural test pass proves candidate behavior only and never closes credential provisioning or live backup evidence. Secret scans must be interpreted semantically: report only actual protected-value matches, while recognizing fixture/example/test patterns without emitting matched lines or secret-bearing content.

See `references/backup-service-candidate-gates.md` for the reusable contract and synthetic probe matrix.

## Pterodactyl server-pack candidate closure

For a production Minecraft server-pack update, treat the exact packaged candidate, not the source archive alone, as the acceptance unit. Freeze a successor pin after extraction and every injected production component. Record the source archive hash/ZIP integrity, Forge/Minecraft/Java launch identity, exact required JAR hashes and Forge metadata, isolated port/world settings, and the full packaged boot log. Required runtime activation must be evidenced independently for every named component (VonixGuardian online/bootstrap, Vonix Server Utilities load, LuckPerms enablement, and Viscord initialization); `Done` alone is insufficient. A post-`Done` dedicated-server client-dist exception is nonfatal only when fresh log evidence proves it occurred after `Done`, no crash report/fatal termination followed, and it is bounded/one-shot; do not generalize from a worker summary.

Keep Java requirements as an explicit acceptance gate. If the pack README requires Java 17 but the boot used Java 21, classify the mismatch as `OPERATOR_ACTION_REQUIRED` unless an independent review has concrete compatibility evidence. Do not silently promote a successful boot on a different JDK to production acceptance.

When native tool exposure is unavailable in a child session, a bounded local MCP stdio client may be used as a candidate/evidence collector only if it receives panel configuration through the approved environment, never prints credentials or signed URLs, performs only the explicitly scoped calls, and writes redacted durable evidence. A direct Routera Grok 4.5 review can provide advisory evidence when owner-requested, but it does not replace a locked exact-Sol gate; verify HTTP success, returned model identity, complete structured output, exact candidate pin, and read-only/effect-withheld status.

The candidate manifest must be finalized after all generated reports are present, or those reports must be explicitly outside the manifest scope. A manifest that is later accompanied by an unclassified `candidate-manifest.json`, boot report, or verifier artifact is stale for acceptance; issue a successor pin rather than relying on matching hashes for the previously declared files. See `references/pterodactyl-server-pack-candidate-gates.md` for the reusable packet and evidence checklist.

## Semantic doctrine closure

For orchestration, routing, policy, or public doctrine artifacts, structural green gates are insufficient. Treat role language as an acceptance surface and verify it semantically against the pinned contract:

1. Freeze the exact candidate, then scan both positive and negative assertions. Required labels, HTML validity, SVG/flow presence, and hashes do not clear contradictory prose.
2. Reject ambiguous or authority-leaking wording such as `LIVE trigger-only`, `Elevated accept`, `The gate that accepts`, or text saying Sol/Opus/a model seat performs acceptance. A model may provide evidence or triggered review; only the human owner accepts and separately authorizes effects.
3. Require explicit closure for each role: Luna live default; Grok candidate-only through Grok Build CLI and non-sensitive; Sol independent read-only evidence; Opus trigger-only through Claude Code CLI and not a standing/default/live seat; owner-only acceptance/effects.
4. Any semantic repair creates a successor pin and invalidates every predecessor verifier result. Recompute the complete manifest and candidate digest, then dispatch a fresh exact independent verifier.
5. Verify the verifier transcript/header model identity and provider path, not merely the requested prompt or final prose. A same-family worker, alias, or parent-owned check is not independent verification.

## Pitfalls

- Applying a negative review from an older candidate to the current tree.
- Trusting a verifier that inspected only one copy of a mirrored skill/config.
- Counting indexed files without checking unindexed files.
- Treating profile configuration as proof of registered runtime tools.
- Treating a service restart or skill write as proof that the live process loaded it.
- Repairing a stale report's alleged defect before checking whether the current tree already contains the fix.
- Letting a candidate remain “accepted” after any source, reference, generated artifact, or mirror changes.
- Treating a saved prompt-size/catalog report as current when a fresh rerun has metric drift; regenerate the successor artifact before acceptance.
- Treating `trigger-only` as automatically non-live: status words such as `LIVE trigger-only` can still imply an active standing seat and must be normalized or explicitly disclaimed.
- Accepting a flow chart because its nodes render while authority labels contradict the owner-only acceptance/effect contract.

## References

- `references/hermes-startup-skill-preload.md` — gateway preload review, clean-persistence, pin-lifecycle, Discord baseline, and regression gates.
- `references/freshness-and-mirror-gates.md` — reusable checks for stale reports, mirrored trees, inventories, and runtime capability conflicts.
- `references/durable-worker-output-and-resume.md` — durable-result requirements and same-session recovery after interrupted, cancelled, or tool-gated worker/verifier runs.
- `references/tempvoice-interactive-surface-review.md` — Discord interactive-surface lifecycle and acceptance gates learned from TempVoice review.
- `references/tempvoice-wave1-verification-notes.md` — mutation-entry-point, partial-failure, overwrite-rollback, and live-evidence checks from the Wave 1 verification.
- `references/back-to-back-wave-pacing.md` — owner-authorized continuous wave execution without interim confirmation pauses, while retaining fresh evidence and separate final acceptance/effect-authority gates.
- `references/tectonic-fleet-wave3-postmortem.md` — SQL ownership/append-only fact verification, revocation-boundary review, and limits of static migration tests.
