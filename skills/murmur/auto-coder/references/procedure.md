<!-- part of the murmur merged skill 'auto-coder' (cluster OC3); extracted verbatim from the merged body for on-demand loading -->

## Procedure

1. **Normalize the ticket.** Define one observable outcome, target/cwd, exclusions, deliverables, risk, data class, authority, and final report schema. Convert vague “best” or “production-ready” language into named gates.

2. **Inspect before delegating.** Use `read_file`/`search_files` for `AGENTS.md`, `CLAUDE.md`, project instructions, package manifests, test/build configuration, and current diffs. Preserve unrelated changes. Use `terminal` only for scoped read-only probes until the pin is complete. For a ground-up language port, inventory the real source tree, submodules, entry points, build graph, and licenses before writing a scaffold; a README or repository description is not a source map.

   **Build deployable artifacts from an exact clean candidate, not a dirty authoring tree.** If the selected checkout contains inherited or unrelated modifications, create a detached clean worktree at the pinned commit (or use an isolated target directory), build there, and record the worktree commit plus artifact hashes. A successful build from a dirty tree can silently include unreviewed changes, so a matching branch name or source checkout is not enough. Keep the authoring tree and the release-build tree distinct until the artifact is frozen. When consolidating an isolated worker, export the worker diff from the pinned base, hash that patch, apply it to the clean final worktree, and re-read the resulting path set before any gate; never copy an entire dirty worktree over a newer candidate.

3. **Create the pin.** Record ticket ID, base identity, allowed paths, forbidden paths/effects, toolchain, commands, acceptance profile, worker/verifier roles, stop conditions, and artifact directory. Hash the canonical pin when the risk procedure requires it. Any material scope or candidate change creates a successor pin.

4. **Choose the smallest capable route.**
   - **Direct Hermes/Luna:** very small, low-risk, clearly scoped edits with an obvious deterministic check. Do not delegate solely to avoid parent editing.
   - **Hermes/Grok Build:** non-sensitive planning, research, reversible R0–R2 iteration when live and policy-allowed.
   - **Codex Terra:** narrow schema-bound implementation.
   - **Codex Luna:** correctness-sensitive, large, multi-file, auth/RLS, billing, control-plane, migration, or concurrency candidate work.
   - **Claude Code Sonnet:** approved classification/risk or implementation lane where policy permits; escalate-only classification does not accept.
   - **Claude Code Opus 5:** design and elevated cross-family/cross-provider review through Claude Code only; do not route Opus through Routera Hermes or impersonate it in a prompt.
   - **Codex Sol:** actual read-only independent candidate-pinned verification through approved Routera/Codex; never `delegate_task`, a Hermes Sol profile, or prompt role-play.
   - **Native `delegate_task`:** bounded child candidate/research work, not independent verification.

   Route health is proven by a live launcher probe, not configuration text. Provider failure preserves risk and yields `E-PROVIDER`; only a pre-authorized same-contract fallback may run.

5. **Write the worker brief.** Include:

   ```text
   Mission: one observable outcome.
   Ticket/pin: immutable ticket ID, pin path, pin digest.
   Route/mechanism: actual launcher, provider, model ID, API mode.
   Role: planner | implementer | researcher | read-only verifier.
   Own: exact files/modules.
   Do not touch: sibling paths, secrets, live systems, effects.
   Inputs: source-located facts and artifact paths.
   Requirements: R1...Rn mapped to gates G1...Gn.
   Steps: inspect → plan/implement → gates → read-back.
   Budget: max turns/tools/time and STOP-AT.
   Output: candidate/review packet with exact schema.
   Failure: blocked/needs_escalation; never guess forward.
   Authority: allowed reads/writes/checks; forbidden effects.
   ```

   Make pin, input and output paths inside the brief absolute as well as the CLI's query-file path. Changing `--in` changes the worker's tool working directory; the directory containing the prompt is not an implicit base for its referenced files. When exact upstream/source snapshots or prior review artifacts were fetched into scratch, pass their absolute paths and hashes in the brief; do not make the worker rediscover them through network access or let it record a verified source as unavailable merely because its own workspace lacks the snapshot.

6. **Use warm lineage correctly.** Prefer one warm/resumed worker for related inspect → repair → verify work when scope and role remain valid. For Codex work that may need follow-up, omit `--ephemeral`, capture the startup session ID, and resume it with `codex exec resume <session-id> - < brief.md>`; a new process or a copied model name is not continuity. After a candidate change, ask the same session for a fresh delta read against the current candidate; verify session ID, cwd, route, and candidate identity. Do not reuse a worker as an independent verifier. Start a new pinned session when role, risk, scope, or lineage changes materially.

   **Honor the owner's dispatch mechanism.** If the owner says regular delegation, use the native delegation route and do not silently switch to Codex CLI or another launcher. Pass only options the active delegation backend accepts; an unsupported goal-loop/runtime/model field is a dispatch failure, not a running worker. For an owner-requested monitoring cadence, execute exactly `sleep → inspect worker status and durable transcripts → inspect candidate tree/commits → report`; otherwise prefer notification-backed background work over blocking sleeps. Never report a worker as active from a stale handle, and never report implementation progress from a self-report without a changed path, commit, artifact, or executable evidence. For long-running gates or workers, each status update must include the exact process ID, command, durable log path, last observed progress, and candidate/local/remote identity; “still running” alone is not evidence. Research counts as research until it produces a durable artifact or code change.

7.   **Build candidate-only.** Workers may modify only owned paths and return `candidate_complete`, `blocked`, `needs_escalation`, or `failed`. Require changed paths, candidate/pin digests, requirement dispositions, exact commands/probes, target, timestamps, exit codes or structured results, artifact hashes, assumptions, unresolved items, side effects, and next action. Worker confidence, prose, exit status, or claimed tests are not acceptance. If a worker exits after partial edits because of quota, turn, transport, or output-path failure, preserve the dirty tree and terminal error, inspect the exact diff, then issue a continuation brief against that same candidate lineage; do not reset, silently discard, or relaunch as if the first pass completed. If the worker reports all findings addressed but required parent gates are unavailable, retain `BLOCKED` until the parent reruns those gates; supplementary direct harnesses do not replace the required production build/test route.

8. **Run parent-owned deterministic gates.** Read back the diff and artifacts. Run the smallest relevant formatter, type check, unit/integration test, build, lint, migration dry-run, security scan, or runtime probe. For control-plane settings, trace the complete write→persist→read-at-effect path and test a round trip after mutation; a dashboard response that echoes a legacy row does not prove the live executor reads that row. For a language port, first run the original project's baseline configure/build probe, then run the new language's formatter/tests independently; keep baseline failures attributable to environment prerequisites and never present a compiling bootstrap crate as a completed port. Validate activation/user path, not source presence. Use `execute_code` to parse reports and compare expected structured fields without pasting large logs into context. Execute gates with fail-fast shell control or explicit per-command status capture; a compound command whose final build succeeds can otherwise mask an earlier formatter or lint failure. If a worker exits after partial edits, classify the tree as a partial candidate, inspect its exact diff, run these gates before resuming or routing it to review, and preserve the same candidate lineage unless scope or route changes materially.

   Re-hash every listed inventory member from the actual quiesced candidate, rejecting paths outside its root and reporting every mismatch. Exclude a report from the inventory it serializes: embedding its own complete-file hash produces a stale self-reference. Hash that report in a separate outer manifest, or define an explicit canonical payload digest with the digest field omitted. Give the generator a negative test that detects a changed inventoried file and a stale self-reference. After any repair, regenerate and independently re-hash the complete inventory; a successful generator exit is not an integrity check.

9. **Verify when triggered.** Follow the current constitution and immutable candidate contract: for review-required R3/R4 or owner-requested review, run parent-owned deterministic gates and one contract-satisfying independent read-only verifier by default. Cross-family/cross-provider is a property of that route or named-human arrangement, not an automatic second review; a second reviewer requires an explicit owner request, named lane contract, genuine unresolved conflict, or high-impact dispute. The verifier prepares a check plan before reading worker conclusions, reruns fresh gates, checks forbidden effects and regressions, and returns `accept`, `reject`, `escalate`, or `operator_action_required` with `mutations_made: false`. Hermes records acceptance; the verifier does not.

   **Honor an owner-specified review sequence as a state machine, not a loose list.** If the owner requires implement → self-review/polish → commit/push → fresh independent review → final polish/review, do not launch a later stage until the prior stage has produced an exact candidate commit/tree, complete gate evidence, scope reconciliation, and read-back local/remote identity. Any material polish creates a successor pin and invalidates earlier review evidence. If a final reviewer edits, treat that output as a new candidate requiring fresh gates; self-review of those edits is not independent verification. Hermes acceptance and separately authorized effects remain outside the worker chain.

10. **Apply effects separately.** Acceptance never authorizes deploy, publish, release, message, DNS/public cutover, credential change, billing, destruction, restart, irreversible migration, broad production change, or service retirement. Stop with `E-AUTHORITY` until each named owner effect authority is present.

    **When replacing a legacy implementation with an optimized shared kernel, preserve the external contract at an adapter boundary.** Inventory the old names, schemas, scopes, response envelopes, and audit behavior; map each to the new kernel's canonical operation; then test the adapter against the same request/response fixtures. Do not duplicate the remote-service implementation, silently rename public tools, or route an admin identity through a regular user's tenant. Keep identities, credentials, and authorization scopes separate while sharing the execution and safety code.

11. **Optimize output and cost without trading quality.** Keep stable role, safety, repository rules, and output contract early; put volatile diffs and task data late. Load no more than the triggered skills/references. Batch independent parent reads and reduce large outputs through `execute_code`. Measure fresh input, cache read, cache write, output, API calls, retries, latency, gate failures, rework, and escaped defects. Cache hygiene and warm sessions usually beat blind model downgrades; compare routes on pinned tasks, not sticker price or one leaderboard row.

12. **Finish and report.** Quiesce workers, preserve durable logs/result packets, verify every changed path, record exact candidate digest and gate outcomes, and report PASS/FAIL/BLOCKED plus blockers, uncertainty, owner actions, and artifacts. Label the implementation route and verifier route separately (for example, `IMPLEMENTER=Luna`, `VERIFIER=Sol`); a model used to build the candidate is not its independent verifier, and neither worker role is Hermes acceptance. Never claim deployment or publication without a verifiable external handle.
