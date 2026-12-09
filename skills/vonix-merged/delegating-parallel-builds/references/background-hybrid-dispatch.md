# Background and hybrid dispatch checklist

Use this reference for multi-lane work where external CLI workers and Hermes native subagents run together.

## Pre-dispatch

1. Classify the work. R3/R4 or unknown risk loads the evidence-gated orchestration and model-routing skills first.
2. Freeze a canonical pin. Hash canonical JSON with the top-level digest omitted, sorted keys, compact separators, UTF-8, and preserved list order. Do not compare that digest with the raw file SHA-256.
3. Create all result directories before shell redirection. A missing directory can make a worker fail before the model starts.
4. Give each lane an absolute workspace, exact ownership, forbidden paths/effects, output report path, artifact/hash contract and recovery/checkpoint policy. Do not add a wall-clock agent timeout unless the owner or named lane contract requires one; bound disposable tests and notification watchdogs separately.
5. Resolve the owner-selected implementation mechanism, provider/model/reasoning and designated review role from the current packet and live routing configuration. Do not substitute a historical model example or collapse an approved fleet into a serial finisher. Use native children only when that mechanism and data class are eligible; prompt wording alone does not select their model.
6. If the owner excludes a provider/model, do not use it for implementation or verification. Native delegation follows configured routing, so inspect the actual child route in the dispatch result/completion metadata before treating the output as eligible evidence.

## Dispatch

- Start one tracked background process per long lane with completion notification enabled.
- Use a unique log path per lane and a unique candidate/report path per wave.
- Do not use manual polling loops. Do not call repeated `process list`, `poll`, `tail`, or `stat` merely to watch a quiet job. Wait for the completion notification.
- Do not launch a duplicate because a log is empty; an external CLI can buffer output while working.
- If a command immediately reports a setup error (missing directory, wrong cwd, permission, bad executable), fix that setup issue once and rerun with a fresh report path. Record it as dispatch failure, not candidate failure.

## Move an existing serial worker into a fleet

1. Preserve the current root, session and partial implementation. Ask the existing worker for a handoff at a safe command boundary, not another finish-all pass or a new architecture survey. Do not start parallel writers on its live tree.
2. Request a file-backed handoff containing exact HEAD and tracked/staged/untracked paths; completed entrypoints and actual test logs; remaining modules; reusable toolchains; and proposed lanes with explicit allow/deny paths, dependencies, first concrete edit, focused tests and artifact paths. Reserve shared registries, root manifests and service/API contracts for the integrator. Request outstanding owned PID/cwd/build information and `ready_to_freeze` separately from completion claims.
3. Submit the instruction through the live session control and read back its receipt. Record a queued request as queued, never delivered. If live transfer is unavailable, retain the intended queued handoff for the next safe turn; cancel only obsolete probes. Replace the automatic continuation objective with handoff-only so an already-running controller does not later resume the superseded serial task. A changed prompt file does not alter an active model invocation.
4. Attach a completion consumer to the handoff, but treat file creation as availability only. Verify the worker and its owned source-writing/build processes have quiesced before freezing. Do not kill an active worker merely to speed the transition; use a supported safe control within owner authority.
5. Reconcile the handoff against live source and logs. Freeze one reversible common baseline without changing the predecessor branch/index; create isolated lane workspaces from it. Verify file and test ownership do not overlap, especially shared HTML/CSS and browser regression fixtures. Keep completed components intact and delegate only remaining gaps.
6. Dispatch eligible disjoint lanes concurrently on the approved per-run route. Preserve the already-designated reviewer and effect boundaries. Rebind the existing status notifier to fleet state rather than creating competing senders. Report requested, queued, executing and candidate-returned lane counts separately; count neither the controller nor the notifier as a builder.

## Confirm startup before announcing the fleet

1. Build one row per requested lane: pinned base/tree, owned root, session ID, client PID, observed provider/model/reasoning, successful tool evidence, changed paths and scope violations. Use actual runtime/session metadata, not the worker's model self-description or launch argv alone.
2. Check unique sessions and isolated roots, exact route compliance and real tool execution for every lane counted as executing. Record wrappers still waiting for admission as queued/starting. If only some lanes execute, report that split rather than confirming the requested total.
3. Check changed paths against each lane's allowlist and compare ownership across the baseline plus proposed new filenames. Give common registries, root manifests, HTML/CSS and test helpers one owner; request other lanes' shared corrections as patch data.
4. Save the startup matrix and its observation time. Startup confirmation does not prove edits, a useful candidate, passing final gates or acceptance. Subsequent updates must show actual source/test/artifact progress, not repeat tool counts as productivity.
5. Rebind the live progress sender to this matrix and per-lane deliverables. Test the rendered fleet card and reload only the owned notifier if its implementation was already loaded; changing its script on disk does not update a running process.

### Reuse dependency outputs without a shared mutable target

On a verified copy-on-write filesystem, seed each isolated build target from a quiescent compatible dependency cache with `cp --reflink=always -a <seed-target>/. <lane-target>/`. Create the destination first and verify clone success before claiming cache reuse. Keep each lane's target and application homes distinct; retain per-lane source/build identity checks because cached outputs are not proof of current-source correctness. If reflinks are unsupported, select a verified copy/cache strategy rather than silently falling back to hardlinks or a shared writable target. Limit compiler jobs independently of model-worker concurrency so resource management does not silently serialize the fleet.

## Expand a running fleet and gate final integration

1. Reconcile current owners, changed paths, checkpoints, actual artifacts and remaining requirements before adding workers. Separate uncovered work from a slow existing lane; additional writers on the latter's files create reconciliation cost, not parallel progress.
2. Assign independent product surfaces or operational-readiness deliverables their own roots and ownership. For example, a product-site/docs candidate can run separately from application UI, while speech-host readiness can inspect metadata and stage service templates without activating services. Reuse existing handoffs and source; do not ask each new worker to rediscover the full project.
3. Pin an explicit first deliverable and focused check for each added lane. Code changes, an executable regression, a real package or an evidence-bound readiness artifact can satisfy that milestone; activity counters alone cannot. Require a checkpoint before an open-ended audit or long build.
4. Provision the final integration/package lane separately and publish `WAITING_FOR_CANDIDATES` with exact prerequisite lane IDs. Do not start its model or shared-source writes while prerequisite writers are active. Dependencies mean captured terminal packets, not automatic acceptance of their contents; unrelated deliverables remain separate unless a real interface/artifact dependency connects them.
5. Give every prerequisite a durable terminal envelope, including failures before inference. Make the dependency gate detect missing/invalid envelopes and controller failure rather than waiting forever on a success-only file. A blocked prerequisite is a named blocker or scoped repair input, never silently equivalent to success.
6. Before the integration writer starts, validate each input's root, base, scope, patch bytes/hash and changed paths against its owner. Reject out-of-scope or mismatched inputs; preserve valid partials with explicit missing work. Keep unfinished component implementation assigned to its lane; importing a partial is not permission to drain the fleet into one serial finisher. Import checked disjoint patches, retain shared corrections as data, and capture any late predecessor delta for three-way reconciliation rather than replacing a leaf's files wholesale.
7. Issue the integration assignment pin after importing its inputs: record the starting tree, permitted preexisting dirty paths and input-manifest hash. Keep the predecessor branch/index untouched. Rebuild final packages and rerun whole-source gates against the merged bytes; leaf artifacts from an earlier baseline are not final integrated artifacts.
8. Confirm newly started workers through the same runtime/tool-evidence matrix as the original fleet. Report executing and dependency-gated counts separately, and extend the existing status source to include the new lanes. Do not create competing senders or present a provisioned integrator as an executing agent.

## Hermes native subagents

Use native subagents to keep the parent productive while Codex is busy: read-only inventory, local test design, independent path audits, report normalization, and non-sensitive documentation research. Give them the exact same pin and a strict candidate/audit-only contract. Their summaries are data for parent triage, not acceptance. Never ask them to handle credentials, protected payloads, live mutations, acceptance, or independent verification of work derived from their own lineage.

A native child may resolve to the configured planner model rather than the requested role. Model identity comes from the actual route, not prompt wording. If that route violates an owner exclusion or the work is sensitive, stop using the result for that lane and report the routing mismatch.

## Completion and verification

When notification arrives:

1. Read the durable report and the actual tool exit result.
2. Verify changed paths, candidate identity, hashes, and side effects independently.
3. Update the parent ledger/state machine; never infer `candidate_complete` from a clean exit alone.
4. If the report is missing, stale, scope-mismatched, ambiguous or `PARTIAL`, keep the evidence incomplete and do not advance it as a completed feature. Classify the cause: ordinary implementation/wiring/test/report failures return to the owning lane's next concrete repair; scope/identity mismatches require reconciliation; genuine provider/safety/authority failures enter a typed held state. A clean CLI exit is never the mission's completion predicate.
5. Apply the owner-designated review arrangement against the exact candidate pin; do not infer an extra reviewer merely from a model name. Prepare a read-only check plan before worker conclusions and obtain the evidence required by the active verification contract. If Oro is explicitly assigned the review, do not silently spawn a second SOL/Terra reviewer; keep any unmet independence requirement explicit rather than relabeling self-review.
6. If the verifier fails before a verdict, record verification incomplete. Correct the invocation or route once and rerun with a new log/verdict path. Do not verifier-shop or accept from a worker report.

## Large artifacts

For multi-gigabyte package/transfer work, use a dedicated transfer skill. Keep the source preserved, write a unique `.part` candidate, and promote only after complete size/hash/archive/read-back gates. A stale partial, zero-byte log, process exit, or worker claim is not completion. One integrity/package job at a time avoids NFS contention. Separate packaging from publication/share authority.

## Practical failure patterns

- **Redirection failure:** `.../results/report.log: No such file or directory` means the shell failed before Codex started. Create the directory, then rerun.
- **Quiet but running CLI:** do not poll or duplicate; wait for `notify_on_complete`.
- **Verifier no report:** status is incomplete; stop old duplicate attempts, correct the packet/route, and run one bounded fresh verifier.
- **Wrong child route:** native delegation metadata shows a model excluded by the owner. Keep the audit as clearly labeled triage data only; do not let it implement or verify.
- **Canonical-pin confusion:** the canonical digest intentionally differs from the raw JSON file hash because the digest field is omitted before hashing.
- **Effect confusion:** candidate acceptance, staged upload, package creation, or a worker’s “done” message never authorizes deployment, restart, release, sharing, announcement, cleanup, or promotion.

## Minimal completion report

```text
status: candidate_complete | blocked | failed
pin: path + canonical digest
route: actual provider/model/mechanism
scope: workspace and owned paths
changed paths:
commands/results:
artifacts + SHA-256:
blockers/residuals:
side effects:
acceptance: not claimed
effect_authority: none
```
