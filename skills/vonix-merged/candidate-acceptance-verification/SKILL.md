---
name: candidate-acceptance-verification
description: Use for evidence-gated candidate acceptance.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: software-development
tags:
  - verification
  - candidate
  - dirty-tree
  - release-gates
  - independent-review
---

<!-- provenance: hermes-oro:software-development/candidate-acceptance-verification sha256:4cac54add54f2b64; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Candidate acceptance verification — compact router

Use when a worker changed a repository and Hermes must accept, reject, or escalate the exact candidate on reproducible evidence. This skill never authorizes deployment, publication, commit, push, restart, migration apply, credential changes, or live mutation.

## Canonical project gate

Before pinning a Vonix candidate, bind it to the named project’s sole canonical folder and GitHub lineage. Home, Venary, and Social are separate; a sibling checkout, historical template, generated release, or runtime tree is not an interchangeable candidate root. Confirm the selected manager’s project registry contains the project slug, repository identity, and target lane before independent review or Hermes acceptance; an unregistered project may produce a candidate, but acceptance remains blocked until registry and lineage are resolved.

## Remote identity and push boundary

- Treat the checkout’s configured Git remote as live state that must be reconciled, not as proof of project identity. Verify the remote repository name, visibility, default branch/HEAD, and expected lineage before staging or pushing. For a forked port, also verify the authenticated parent relationship and preserve upstream license/attribution files; a renamed repository is not independent provenance.
- If the remote is bound to a sibling project, do not push. Resolve the intended repository from authoritative metadata, preserve the old URL under an explicit remote name when useful, bind the canonical remote, and read back the target before any write.
- If target and candidate histories are unrelated, push only a newly named, owner-authorized candidate branch without force, main-branch mutation, merge, or release. Read back the exact remote ref, commit, and tree. A branch push is an effect, not Hermes acceptance, deployment, or publication.
- **Never assume the integration branch is called `main`.** Read it (`git remote show origin | grep 'HEAD branch'`, or `git ls-remote --heads origin`) before acting on a request to "sync main". Acting on a guessed name either fails or, worse, creates a stray branch. Report the real default branch name in the same sentence as the result, so a request phrased against a nonexistent branch is answered rather than silently reinterpreted.
- **Advance a branch that is not checked out without touching the working tree.** When the owner wants the integration branch synced while a dirty candidate tree is live, do not `checkout` the target — uncommitted work follows you, and a conflict strands it. Confirm `<target>` is an ancestor of `<source>` first (`git merge-base --is-ancestor`), then move the ref in place and push it:

  ```bash
  git fetch origin
  git merge-base --is-ancestor <target> <source> && echo fast_forward=POSSIBLE
  git push . <source>:<target>      # local ref move, worktree untouched, HEAD unmoved
  git push origin <target>
  git ls-remote --heads origin <target>   # read back the remote sha, not the cache
  ```

  Verify afterwards that the dirty paths and their diff digest are byte-identical to what they were before the sync, and that the deployed commit is an ancestor of the newly moved branch (`git merge-base --is-ancestor <deployed> <target>`). A ref move is an effect on the remote, still separate from acceptance and deployment — state the old and new sha in the report.

## Proportionality guard

- MUST NOT use this workflow for small, non-security, non-functionality work such as a routine owner-authorized Discord announcement, copy-only update, or other low-ambiguity message.
- For those tasks, use the smallest sufficient path: validate the target/payload, send through the approved route, and read back the exact result.
- Load the full candidate/pin/verifier workflow only when the work changes security or functionality, modifies code/configuration/artifacts, affects production state, or carries material correctness, privacy, or external-control risk.

## Owner-scoped execution order

- When the owner explicitly prioritizes an upstream candidate operation (for example, staging, pruning, repair, or verification) before a downstream deployment or publication effect, freeze that order as the active scope. Do not spend the workstream on downstream identity discovery, transport planning, restart preparation, or publication ceremony until the upstream gate is complete or a concrete upstream blocker requires it.
- Treat frustration or a direct narrowing such as “focus on the prune first” as a workflow correction, not merely a reporting preference: stop speculative parallel work, keep updates to the active bottleneck, and report only the exact blocker, candidate/path, effect state, and owner decision needed.
- If the owner later pauses or abandons the work, stop related workers, verify no effect process remains, preserve failed candidates/evidence, and report effects actually performed rather than resuming or cleaning up implicitly.
- For an explicitly staged plan → owner approval → implementation workflow, stop after presenting the bounded plan. Do not edit, pin implementation work, or dispatch a worker until the owner approves that plan; approval of implementation does not grant separate authority for deployment, publication, or other external effects.

## Review-chain budget

- For material candidate work that changes functionality, security, admin control, protected-data handling, or production-facing behavior, the default is: parent deterministic gates → one independent read-only verifier → accept. The verifier is candidate-pinned, fresh, and separate from the implementing lineage.
- For genuinely low-risk copy-only or disposable-draft work, use the proportionality guard instead of dispatching a verifier. A second reviewer is not automatic: require an explicit owner request, a named lane contract, a genuine unresolved conflict, or a high-impact dispute.
- After a material repair, issue a successor and rerun the deterministic gates. Do not stack reviewers merely because the candidate changed.

### Owner-requested Oro self-review is advisory unless independently contracted

If the owner explicitly asks Oro to review a candidate because Oro is separate from the implementation lineage, run a fresh parent-owned **read-only self-review** against the exact frozen pin and label it `SELF_REVIEW`. Implementation-provenance separation is useful, but it does not silently replace a named external verifier route or convert the self-review into Hermes acceptance. If the self-review passes, record its residual status honestly; if it finds a blocker, reject the candidate immediately and do not wait for a provider review to agree.

For functionality or security boundaries, do not stop at a green suite or a client-side eligibility helper. Trace the real request from user input through the authoritative server/control-plane handler, identify the state that must be true for the effect, and author a disposable adversarial probe for the invalid boundary (for example out-of-range, wrong identity, replay, or missing state). Exercise the production entry point and assert the effect is rejected; keep the probe and result outside the candidate tree. A helper-level range check is presentation evidence, not server authorization evidence.

A self-review that finds a defect must preserve the exact reproduction, classify whether it is introduced or inherited, and block the candidate until a successor fixes the invariant with a regression test. Treat an inherited defect as a candidate blocker too: acceptance asks whether the exact bytes are safe to activate, not only whether the candidate caused the defect. A clean replacement of an unsafe live release is still unsafe. A self-review that finds no defect still does not satisfy a separately required independent verifier unless the owner explicitly waives that requirement for the named effect.

### An owner waiver is an authorization, not an ambiguity

The owner may explicitly decline the independent review for a named candidate and effect — "skip the review", "stop the read-only check", "just deploy". That is a decision about his own risk appetite, and it is his to make. Honor it in the same turn:

- **Do not stop the authorized effect to re-ask, and do not re-litigate the waiver on the next turn.** An owner who says "just deploy" after already declining the review has answered twice; a second block reads as not listening and costs turns on work he has authorized.
- **Record the waiver in the acceptance/deployment record**, naming what was not obtained (`independent_verifier: WAIVED_BY_OWNER`) alongside the gates that did pass. The report must say plainly that correctness rests on parent gates plus your own review, so the residual risk is visible rather than implied.
- **Stop dispatching verifiers for that workstream.** Leaving a subagent running after a waiver wastes the run and can produce a verdict that contradicts the effect already performed.
- **Do not weaken durable guidance in response to a one-off waiver.** When the owner says "just this deployment", leave the default review chain intact; a waiver scoped to one effect is not a policy change. If he asks for the rule itself to change, that is separate material work on the guidance, not a step in the deployment.

### Size the verifier to the diff, and stop a verifier that will not converge

A full read-only verifier subagent is the wrong instrument for a narrow, self-contained feature diff whose parent gates are green and whose UI has already been render-verified. Prefer the verifier when the change is broad, security-sensitive, touches auth or money, or you genuinely cannot reason about the blast radius.

- **A verifier that runs far past a bounded budget on a small diff has a defective packet, not a deep finding.** Small diffs complete in single-digit minutes; a run that passes that by an order of magnitude is re-reading the whole tree. Stop it, report it as no-verdict, and either shrink the packet or proceed under an explicit owner waiver — never let a hung review silently gate an effect the owner is waiting on.
- **Never let the review become the effect.** When the owner is waiting on a deployment, a blocked verifier is a real blocker to report in one line; it is not a reason to leave the workstream idle across turns.

## Always-loaded contract

- Workers produce candidates; Hermes owns candidate state and acceptance.
- A worker report, exit code, test summary, confidence statement, or source presence is not acceptance.
- A background build/test result is candidate-mismatched until its reported source commit, working-tree identity, artifact paths, hashes, and runtime roots are read back from the canonical live checkout. Reject stale predecessor worktrees even when their commands exit 0; parallel process output is transport evidence, not candidate identity.
- Apply the same provenance gate before booting a candidate: bind the executable to the exact source root, commit/tree, build target directory, and binary hash. A `git rev-parse` read from the source checkout does not prove a binary built from that checkout when sibling roots share a `CARGO_TARGET_DIR`; label such a run predecessor or unknown runtime evidence and rebuild in an isolated target before claiming candidate boot.
- Do not launch a broad post-acceptance workspace/test-profile build merely to obtain a boot binary when parent gates already passed. Boot the exact existing artifact first; if no candidate-bound artifact exists, run one bounded candidate-specific build in an isolated target and record it as a separate gate. This avoids hours of duplicate dependency compilation while preserving exact source-to-binary provenance.
- Any material candidate, metadata, artifact, runtime, support-file, or scope change invalidates downstream evidence. Issue a successor pin; never silently update a pin.
- The verifier is independent, read-only, candidate-pinned, fresh, and separate from the implementing lineage.
- Accept only when every required property and gate passes for the exact candidate, unresolved blockers are empty, and effects remain within authority.
- Acceptance never authorizes deployment, publication, messaging, credentials, billing, destruction, migration apply, DNS/public cutover, broad production change, restart, or service retirement.
- Never read, print, persist, transmit, or place credentials, protected files, or protected payloads in prompts, transcripts, logs, packets, or reports; inspect protected state only through an approved secret-safe metadata route.
- If protected material enters an ineligible route or contaminates candidate evidence, STOP, preserve the contamination as a blocker without copying it, and issue a successor pin before continuing.
- Missing, stale, malformed, partial, scope-mismatched, or candidate-mismatched evidence fails closed.

## Minimum workflow

1. Pin target, base/candidate identity, dirty-tree policy, allowed/forbidden paths, risk/data class, toolchain, gates, verifier, and effects. For a Git-less source snapshot, a changed-file hash list is not a full release identity: record the originating Git tree plus a complete source inventory (including unchanged auth, journal, and service files); require reviewers to verify every file they inspect against that inventory. A missing reviewed file is an evidence-scope blocker, not proof of source drift.
2. Inspect live source, tests, artifacts, runtime activation, and inherited changes. Preserve unrelated work.
   - If a mixed dirty file must be committed, stage only worker-owned hunks (`git add -p` or `git apply --cached`), then inspect `git diff --cached --check`, `git diff --cached --stat`, and the cached diff against the allowlist. Never stage a whole mixed file or use `git add -A` to publish a scoped feature; a valid implementation commit can still leak unrelated work.
   - **A tree carrying another session's in-flight edits is the normal case, not an obstacle.** Enumerate the dirty set first, separate your paths from the inherited ones, then stage by explicit path (`git add <path> <path> ...`) and require `git diff --cached --name-only` to list exactly your files before committing. Inherited churn is often a repo-wide formatting pass touching a dozen files you never opened; committing it inside a feature commit attributes someone else's unverified diff to your message and makes the change unreviewable. Leave it dirty, say so, and report the exact count so the owner can see what is still outstanding.
3. Run parent-owned deterministic gates and read back exact commands, outcomes, artifacts, and hashes. For every background or parallel job, reconcile `git rev-parse HEAD` and the canonical checkout after completion; if the job reports a different commit or release directory, preserve the result as rejected stale-candidate evidence and do not let it overwrite the frozen packet.
4. Freeze the exact candidate and dispatch one independent read-only verifier with a predeclared check plan.
5. Read and validate the structured verdict; reject missing or incomplete verdicts. When a verifier envelope contains both a final response field and an internal reasoning/thought field, judge the verdict from the completed final response plus `stopReason` and candidate provenance; never promote an internal draft or thought line into the verdict. If the completed final response itself contains conflicting verdicts, fail closed and obtain a clarified fresh review.
6. Record Hermes acceptance separately from owner effect authority, then report blockers and owner actions.

## Candidate matrix and artifact handoff

- Pin the exact build/runtime matrix before implementation, including language/runtime, game/loader, and dependency or platform patch versions; compare the built artifact and metadata with that target before delivery, because a build against a nearby patch version can pass tests while missing the requested compatibility cell.
- For Minecraft candidates that register structure pieces, entities, blocks, or other vanilla/global registry entries, include the exact live peer-mod composition in the runtime matrix—not only an isolated candidate gate. Inspect registration timing and peer bytecode/source, then run candidate and no-candidate controls through `Done`, clean save/shutdown, and world reopen/readback; boot success does not prove reverse registry mappings or persisted IDs survive.
- For server-only tab-ordering candidates, inspect the exact client comparator for the pinned Minecraft cell and prove the client-visible order with multiple disposable players plus an observer. Do not use packet arrival order or source-side player iteration as ordering evidence. When the comparator consumes scoreboard team names, use fixed-width descending weight keys, one team per equal-weight bucket for alphabetical tie-breaking, and an explicit unknown-last policy. Load/connect test users before assigning LuckPerms groups, keep all protocol clients alive, and honor negotiated compression on keepalive replies so the observer snapshot is complete. Treat prefix rendering alone as insufficient proof of ordering.
- Verify release identity at both layers: loader metadata and the public runtime version constant/class in every source lane and selected JAR. Metadata and filenames can be current while `/version` or compiled public identity remains stale, so metadata-only parity is not an acceptance gate.
- Reconcile every worker-changed path against the allowlist, including untracked files. Treat an out-of-scope path as scope drift; remove only worker-owned out-of-scope changes or issue a successor pin that explicitly expands scope before verification. For incremental ports, report the migration slice as `SOURCE_PRESENT`, `TESTED_IN_ISOLATION`, or `USER_PATH_INTEGRATED`; never promote a standalone Rust crate or source translation to full-port status without an exercised integration path.
- For generated content, run the canonical source generator in `--check` mode before trusting downstream artifacts. When a worker edits generated layout files, pin the edit, update the generator and vocabulary/schema deliberately, and regenerate only owned outputs; otherwise the next generation erases the work or introduces unsupported tokens. Validate the built artifact's internal IDs/positions independently of the generator's success message.
- When an evidence report inventories its own directory, exclude the report and its outer digest manifest from the inventory, store the report hash in a separate outer record, and independently hash every listed entry. Self-inclusion creates a stale/circular hash that cannot prove the candidate's identity.
- Treat any parent rebuild or correction to source, metadata, dependency versions, packaging, or product version as a new artifact identity even when the filename is unchanged. Stop the predecessor acceptance path before writing its acceptance record; reconcile live build properties, loader metadata, public identity tests, artifact names, and active documentation references, while preserving historical changelog references. Recompute artifact and manifest hashes, issue a successor pin, rerun affected gates and packaged runtime checks, and obtain fresh candidate-bound verification; never carry predecessor hashes, runtime evidence, or verdicts forward.
- When the owner requests only a compiled artifact, keep the final report artifact-first and concise, but do not skip parent gates, independent verification required by risk, or the separate effect boundary; send only the exact verified artifact.
- Recompute every declared artifact field immediately before freezing the packet—path, byte count, SHA-256, metadata version, loader/game contract, and source-manifest digest—from the exact bytes being reviewed. Treat any mismatch, including a harmless-looking size discrepancy, as a packet defect: correct only the packet, issue a successor pin, and rerun candidate-bound verification without changing the source or carrying the predecessor verdict forward.
- Do not treat removal of one named API family, a broad worker scan, or an intermediate `common` JAR as proof of a complete public-surface boundary. Build an explicit selected-artifact set that excludes sources, dev/shadow/all variants, and intermediate transform outputs; then enumerate every entry under the forbidden namespaces plus source imports, metadata dependencies, and service descriptors for each exact production JAR in every cell. A residual sub-API or SPI can survive while the originally reported API is gone, and intermediate artifacts can produce false positives or false negatives; record selected and rejected artifacts separately, and fail the candidate on any residual forbidden entry until the owner scope explicitly permits it.

## Numeric claims in candidate docs must be re-derived, in every written form

A port/status doc that states file counts, line counts, per-crate test counts, and a workspace total is a
set of independent numeric claims, and a repair that changes the suite silently falsifies several at once:

- **Recompute every figure from the exact post-repair tree, then grep each one and update every occurrence.**
  The same number is routinely written in two forms (`29,051` in prose, `29 051` in a table), so a scan for
  one format misses the other and leaves the document contradicting itself; scan both.
- **One long paragraph can carry three separate stale figures** (a per-crate count, a per-crate list, and a
  grand total). Patch the count and the total independently; fixing one does not imply the other.
- **Close the loop with a stale-value scan** over `docs/` and the README for the superseded numbers, and
  require zero matches before committing. Then confirm the new values are present with a fresh-value scan,
  so "no stale hits" cannot be satisfied by having deleted the line.
- **A doc-only correction belongs in its own commit** after the code commit, with the code candidate's
  commit/tree named inside the doc update. Mixed code-plus-docs commits make the reviewed bytes ambiguous
  when the review pins a commit.

## Live deployment readback: prove the deployed bytes, not the source

When the question is "does the live service have feature X", source presence answers a different question.
Resolve the running artifact and read its identity:

```bash
readlink -f /opt/<app>/current            # release dir behind the symlink
sha256sum /opt/<app>/current/<binary>
systemctl show <unit> -p ActiveState -p MainPID -p ExecMainStatus -p NRestarts -p ExecMainStartTimestamp
```

The binary is the source of truth for what tools/routes exist, and string-scannable for literal names —
flip the polarity and you have both a presence and an absence proof:

- **A deployment wrapper's non-zero exit is not an effect verdict.** If the wrapper can switch the release before a fixed startup/health timeout, preserve its log, then independently read back the current release, service state, running PID/executable hash, loopback health, and public route before classifying the cutover. Do not retry or roll back merely because the wrapper timed out; do not report success from the switch alone.  The effect disposition is the reconciled live state, while the wrapper exit remains a gate/harness defect to repair separately.

- **Separate runtime proof from regression-test proof when a verifier finds a non-blocking test-quality gap.** A deployed candidate may be accepted only when the independent review confirms the production path and fresh live user-path checks prove the behavior; report the test gap as unresolved coverage, and never present the weak test as evidence that the fix would fail without the repair. Strengthen the test in a successor rather than silently upgrading the coverage claim.

```bash
python3 - <<'PY'
s = open("/opt/<app>/current/<binary>","rb").read().decode("latin1","ignore")
for n in ["known.tool.one", "suspect_new.tool"]: print(n, s.count(n))
PY
```

A zero count for a claimed new tool name, beside a non-zero count for established ones, is direct evidence
the feature is not deployed. Report the release path, binary and service state with it so the claim is
checkable and the next session can tell whether the deploy happened since.

- **Expect the public edge to be gated.** An unauthenticated probe of an authenticated endpoint returning
  403 (CDN/WAF) or 401 is the endpoint working; it is not evidence about the tool catalog. Do not report an
  auth rejection as "the endpoint is broken", and do not ask the owner for a live key merely to enumerate
  when the deployed binary already answers the question.
- **A missing binary name is not a defect.** Unit files often exec a differently-named path than a release
  listing suggests (`ExecStart=/opt/<app>/current/api`, not `.../vonix-webapp`). Read `systemctl cat` for the
  real `ExecStart` before concluding the artifact is absent.

## Live-server-constrained performance candidates

Read the deployed control first. Record the live mod version, exact artifact hash, runtime/config identity, resource state, and observation time before comparing a newer candidate; if production is still on an older release, it is the control, not evidence that the requested candidate is live. When a full disposable A/B cannot be run and the owner elects to try a code change on the main server, do not turn that constraint into an unbounded production experiment. Freeze one minimal, reversible candidate that changes only the suspected variable; preserve the prior artifact, configuration, and rollback path; and keep the result labeled as an owner-authorized live test rather than a proven fix.

For ground-up RAM/CPU work, inventory every existing Mixin/helper and classify allocation sites, repeated lookups, cache growth, lifecycle invalidation, and server/client separation before editing. Prefer bounded, allocation-free hot-path changes with explicit lifecycle ownership; forbid global scans, unbounded retention, hot-path logging, speculative threads, and unrelated gameplay/data changes. Treat structural review, package correctness, measured performance, and release readiness as separate dispositions.

For cache or retention candidates, prefer a configurable setting over a new hard-coded constant. Preserve the cache's existing reference/eviction semantics unless the candidate explicitly targets them, load the value through the platform config lifecycle into a safe snapshot, and test the declared default, inclusive bounds, and out-of-range clamping. Change one suspected variable per candidate and run conservative paired experiments before increasing retention; for the Isle of Berk structure-cache lane, prefer 32 entries, then 16, over blindly raising the bound. A bounded soft-value cache is a workload/performance experiment—not evidence that RAM retention is fixed. Do not modify persistent gameplay data, world-generation definitions, Lootr-like UUID/score state, fluid-recursion behavior, deadlock-fix behavior, or third-party JARs as part of the same experiment.

Before any live effect, require the exact artifact hash, a verified pre-change artifact/config backup, a read-back of the remote byte identity, explicit target/effect authority, a safe restart or maintenance boundary, abort thresholds, and post-change boot/load/runtime evidence. “Try it” may justify preparing the candidate; it does not silently authorize deployment or restart when the exact effect is ambiguous.

## Transport and observation evidence

For candidates that dispatch commands through an external API and verify effects through a stream, prove the transport and observation paths separately:

- Reconcile the exact method, route, and request body against the operator's trace, source, mocks, and active runtime; an API-visible command is not proven by a logically equivalent WebSocket frame. When the contract names a REST command route, dispatch the target through that route and use the WebSocket only as a fresh read-only observation channel.
- For save barriers, require an explicit completion matcher whenever the target is `save-all flush`; observe a fresh matching completion line before dispatching the unique marker. Do not let an omitted matcher, a historical/buffered line, or a marker alone weaken the barrier.
- Require the marker through the declared transport, track request-started separately from request-accepted, and accept only after both marker transport acceptance and fresh marker output. This closes the race where output arrives before a rejected or unresolved marker request.
- Require a deterministic test that records the real outbound method/path/body and asserts ordering. Cover target rejection, marker rejection, missing/stale completion, missing marker, authentication failure, observer closure, and output/transport ordering; a mock that records only WebSocket frames can pass while production never uses the required route.
- Establish a fresh read-only observation channel before dispatch and ignore evidence received before the accepted request when freshness matters. A final success row, clean power response, or worker summary does not prove each command stage; retain per-stage transport and observation evidence.
- Treat an operator-provided screenshot or API trace as transport evidence. Do not downgrade a missing request to a logging/display issue without proving the alternate transport path and reconciling the active deployment.

## Test adjudication and detached-gate reporting

When a candidate suite is red, adjudicate it before committing rather than carrying a raw
failure count forward. Record the exact command, working tree/base commit, exit code, and
relevant environment variables for both the untouched baseline and the candidate. Run the
required legs independently rather than chaining them with `&&`: a failing first leg must
not suppress the second leg or leave its result unknown.

Use a managed temporary directory and a fresh fixture root for each run when tests allocate
names in the system temp directory. Otherwise a process-local counter can reuse stale paths
from an earlier run and manufacture duplicate records; if a clean managed run turns green,
report the stale-fixture mechanism and preserve the unclean run as harness evidence, not as a
candidate defect. Compare baseline and candidate under the same variable set, and classify
failures by the failing assertion: inherited fixture/setup failures are not candidate
regressions, while a new failure in the changed path remains blocking.

Reconcile denominators before comparing totals. Read each run's `running N tests` line and
final result, then enumerate the tests added or removed between the baseline, adjudication,
and hygienic snapshots. A later green run with one extra test is not a contradiction: identify
that test and explain which earlier snapshot predates it. Keep runtime and server binaries as
separate populations; do not use a green server total to adjudicate a runtime failure count.
When a fixture uses `std::env::temp_dir()`, setting an application scratch variable may not
isolate it; isolate the OS temp directory as well, or explicitly report that the journal/fixture
leg is still state-dependent. Preserve the exact failing assertion values and name the test
that flips between runs rather than summarising both as generic stale-state failures.

A detached-task handle, finish notification, PID, or wrapper exit is not the test result.
Read the task's actual log/status artifact and report its identity, command, whether each leg
ran, exit status, and exact pass/fail/ignored totals in plain prose. If the result artifact is
missing, truncated, or only says that work finished, leave the gate unresolved instead of
reconstructing a pass from context.

## Content-renderer security and corpus closure

For Markdown-to-HTML or other untrusted-content renderers, filter parser raw-HTML events into escaped text after normalization instead of deleting source text with a line/regex pre-pass. Source pre-stripping misclassifies nested-list indentation, multiline tags, unmatched code delimiters, autolinks, comparison operators, and inline/fenced code; parser-event filtering preserves Markdown semantics while neutralizing the raw HTML channel. Disable heading-attribute parsing unless the full attribute allowlist is explicit, because heading attributes can emit event-handler, style, class, or id channels outside ordinary raw-HTML filtering.

Use provenance markers for HTML the renderer itself must generate: mark opening wrappers and internal closing sentinels before parsing, allow only exact markers in the raw-HTML event filter, then restore/remove the markers after rendering. Never allow a bare closing tag such as `</div>` merely because the renderer emits one; authored prose could then close the application shell and escape the intended layout.

Escape `<`, `>`, and `&` in JSON embedded inside `<script type="application/json">`, not only quotes and backslashes; otherwise a corpus title containing `</script>` can terminate the data node. When the application has a shared process, an empty or missing corpus must fail closed at the wiki route boundary (for example HTTP 503), not panic the whole service; startup diagnostics may record the condition, but unrelated routes must remain available.

After renderer changes, run the exact full-corpus generator and scan generated article bodies—not only unit strings—for raw script/iframe/meta/style/object/form tags, remote image sources, unexpanded internal markers, and unmounted links. Keep intentional application-shell SVG/form/script elements out of the article-body scan. Treat a verifier `ACCEPT` that still reports high/medium findings as unresolved until each material finding is independently classified and either repaired in a successor or explicitly accepted by the owner.

## Candidate evidence packet closure

Evidence-producing wrappers are part of the candidate gate. A coordinator `PASS` is insufficient unless each cell log contains the real command exit and a semantic success marker. If a wrapper reports a failure before the real command runs, or reads a hard-coded/stale checkout, preserve it as harness evidence, discard the aggregate, repair only the wrapper, and rerun from the exact tree. Serialize Gradle tasks that share a checkout: concurrent matrix/test tasks can overwrite `build/classes` and manufacture `NoSuchFileException` or bad-class-file failures.

For command-driven runtime probes, validate each response at the command boundary and require an independent state readback; reject explicit failure text such as `No entity was found`. Never count the request text, an echoed field name, or a wrapper's own `PASS` line as effect evidence, because a failed command can still contain every requested token. Preserve the raw response and make the wrapper exit non-zero when the fixture was not found or the expected state was not read back.

**A launched gate is not a running gate.** Shell redirects to a directory that does not exist fail the whole command before the gate executes, while the launcher still returns a success-looking background handle. `cmd > $E/workspace.log` with no `$E` produces no log, no process, and no tests — and a parent that reports "gate running" from the launch status alone has reported a fiction. Create the evidence directory first, then require positive liveness (log file exists and is non-empty, or the PID is alive) before describing the gate as running, and read the exit line from the log rather than from the job handle. This applies equally to wrappers that fail fast for a missing binary or a bad cwd: verify the first line of output, not the fact of dispatch.

**Never write the brief into the frozen candidate tree.** A read-only snapshot (`chmod -R a-w`, or a reviewer-facing freeze) is the right way to pin a candidate and the wrong place to stage the instruction packet: `cp BRIEF.md ./` fails with `Permission denied`, and because the copy is chained into the dispatch command the reviewer never executes while the job handle still looks healthy. Observed shape: the brief copy failed, the CLI exited 1, the output file stayed at 0 bytes — and the parent reported the review as in progress. Keep every packet file **outside** the snapshot and pass its contents in at invocation (`--print="$(cat /abs/path/BRIEF.md)"`). Then treat a zero-byte or absent output file as `NOT STARTED`, never as "still running": preflight the dispatch by reading the first bytes of the log, and only describe a review as running once the process is alive **and** its output file has grown. Likewise, do not report a review as complete from an envelope when the file is empty — a non-zero exit with no transcript is not a verdict.

For a multi-cell runner, make every result JSON serializable before writing the aggregate; convert path-like and other non-JSON values at the boundary. If all raw cell files pass and only final aggregation fails, preserve the cell evidence, repair the coordinator, and rebuild the summary from the exact raw files instead of rerunning valid workloads. Parse a canonical harness log for sampled commands; concatenating run/latest/debug logs can duplicate the same measurement and falsely inflate counts, so deduplicate or report the source-specific sequence explicitly.

Before freezing or dispatching a verifier brief, resolve every listed path against the exact pinned snapshot with a bounded filename/symbol search and require each path to exist. A verifier path typo is a packet defect: preserve the blocked/incomplete evidence, correct only the packet, issue a successor evidence pin, and obtain a fresh review; do not broaden to a sibling tree, silently substitute a similarly named file, or modify source in response to a path-resolution failure.

Every candidate pin must point to an existing, exact base pin and include a reproducible source-manifest file or method. If an independent verifier finds a missing base reference, missing manifest, or other identity defect, preserve that blocked verdict, issue a successor pin, and run a fresh review—even when the artifact bytes are unchanged. Do not repair the reviewed pin in place. The packet must also list unavailable runtime/performance gates explicitly so static acceptance cannot be mistaken for RAM, MSPT, leak-resolution, or production readiness.

For Git repositories, distinguish an annotated tag object from the commit it names. `git rev-parse v1.0.3` may return the tag object; use `git rev-parse v1.0.3^{commit}` for the exact base commit recorded in a candidate pin, and retain the tag name separately. A verifier must reject a packet whose base identity is semantically correct but encoded with a conflicting object type or unreconciled hash.

Define pin digests unambiguously. If a pin contains its own digest, compute the canonical digest from the compact, sorted-key JSON payload with the digest field omitted, then record the raw file SHA-256 separately. Never compare a canonical payload digest to a raw file hash or silently recompute a reviewed pin in place.

Any material successor change—including a last-minute null-safety correction, metadata change, parser/gate change that changes the claimed evidence, or rebuilt artifact—invalidates downstream artifact/runtime/verifier evidence. Freeze a successor pin and rerun affected gates from the new bytes; do not carry forward a predecessor result because the code change appears harmless.

## Long-running CLI verifier and worker discipline

Do not impose artificial wall-clock timeouts on long-running implementation or independent-review CLIs. Launch with detached PID/lease ownership, duplicate protection, progress capture, status-only polling, and explicit stop authority. Preserve active runs and failed partials; retry only with a fresh candidate or a fresh packet when the contract permits it. Keep verifier-specific bounds only when the named acceptance contract requires them for safety.

A worker exit code or gateway timeout is a transport/no-verdict event, not proof that implementation failed. Before discarding the worktree, inspect its dirty paths, diff, commit, and result artifacts; if partial implementation exists, treat it as a new candidate requiring the normal deterministic gates. Never report the worker as complete from its process envelope, and never erase a useful partial candidate merely because the final structured response is missing.

The verifier route, model, client, sandbox, candidate identity, and required checks are acceptance properties—not descriptive metadata. A worker, leaf subagent, different model, different provider, or local self-review may provide useful advisory findings but cannot satisfy a pin that requires another named verifier route. Compare the completed transcript and execution metadata with the pinned contract before accepting; reject a route/model mismatch even when the opinion says `ACCEPT`.

Preserve failed, timed-out, empty, and mismatched verifier outputs as blockers. Never synthesize a verifier record from a worker’s final message, copy a wrong-route verdict into the expected verifier path, or hash an empty/failed transcript as if it were completed evidence. A structured verdict file is valid only when it is a faithful read-back of the exact authorized verifier output, its provenance path is retained, and its hash is nonempty and reconciled. If the correct route later completes, bind a new evidence record to that transcript and rerun any affected acceptance-record generation before touching the durable ledger.

When the verifier's final response explicitly confirms the required command grammar, treat a conflicting internal reasoning field as non-verdict metadata rather than silently changing the acceptance contract. If the final response is silent or contradictory, fail closed; do not let a reviewer reinterpret an owner clarification from an internal draft.

Apply the same provenance test to runtime harnesses: a successful gate command is not proof when the script launches a hard-coded predecessor root or reads stale `Done` logs. Inspect the script, require the exact current root and artifact hash in the log evidence, clear copied sentinels/FIFOs/PIDs/logs, and treat an immediate completion as suspicious until independently reconciled. Do not register acceptance until the acceptance record points to the actual verifier transcript and the exact current runtime evidence.

Runtime gate parsers must use exact, semantic allowlists. Do not fail a negative optional-dependency test on a generic `ClassNotFoundException` count when the missing target is the intentionally absent optional class; identify the exact expected target and still fail on unrelated missing classes, linkage errors, injection errors, fatal errors, or incomplete boot/shutdown.

For the worked Minecraft cache-successor pattern, see `references/minecraft-performance-cache-successor.md`. For the Minecraft companion deadlock-hardening and evidence pattern, see `references/minecraft-companion-deadlock-hardening.md`. For stable Forge companion closure and generated-callback guards, see `references/forge-companion-release-closure.md`.

## Composition gates for multi-worker merges

When several workers built disjoint slices of one feature and the parent merged them, a green merged build plus a green unit suite is **not** proof the feature works — every worker's tests exercise only its own slice, and the seams are exactly what nobody tested.

For protocol/tool ports, require a second inventory beyond the advertised catalog: enumerate every listed operation, resolve its dispatch arm, and classify it as `EXECUTED`, `INTENTIONAL_NEGATIVE`, or `UNIMPLEMENTED`. A matching tools/list response is discovery evidence only; do not report the feature complete while any required operation reaches a not-implemented branch. Run the inventory on the merged tree, because parallel workers can each pass locally while their combined dispatch tables still leave gaps.

Run a composition gate on the merged tree:

1. Read test totals from the **merged** tree, never from a worker's report.
2. Delete every stub a worker reported creating before overlaying the real sibling file, then confirm the real implementation is the one compiled (a surviving stub compiles fine and silently does nothing).
3. Boot the artifact and **drive the new surface through its real user-facing entry point** — for a command feature, issue the new subcommands from the server console and read the actual output. This is the first end-to-end exercise of registration and wiring. For nested integrations, test the actual parent surface that invokes the hook (for example, the host loot table), not only the referenced child table; direct child execution proves its contents, not parent registration or dispatch.
4. Treat "requires a player", "unknown subcommand", an empty result set, or a missing usage line as a defect until explained. A read-only listing that demands a player source, or a command that registers but never appears, passes every unit test and is still broken for the operator.

Budget parent time for this gate as part of the merge, not as optional polish.

## Honest performance evidence

A clean packaged startup or a small matched timing delta is a smoke result, not proof of server-performance impact. Report startup readiness separately from MSPT, GC, allocation, entity-count, world-generation, and in-world stress measurements. If those workload gates were not run, state them as unavailable and make no quantitative performance claim. Structural constant-time review can support a low-overhead boundary assessment, but it cannot replace matched workload evidence.

For scheduler-sensitive synthetic microbenchmarks, collect multiple independent samples and enforce the declared target on the median (or another predeclared robust statistic); do not lower a threshold to make one noisy outlier pass. Preserve the raw sample distribution and the exact target in the evidence packet so test stability does not erase the performance claim.

## Verifier packet sizing and provider-failure recovery

- Keep independent-review briefs compact and candidate-pinned: provide exact paths, hashes, identity, required checks, and bounded commands. Avoid recursive repository listings, huge diffs, or dumping unrelated historical evidence into the verifier context.
- A provider/route failure before a structured verdict is not acceptance evidence. Preserve the failure transcript, verify that the candidate did not mutate, and retry once only when the failure is plausibly transient or the packet can be materially reduced without changing the check contract.
- Deterministic quota, billing, authorization, or repeated provider failure makes the verifier unavailable; mark the candidate blocked and fail closed. Never replace the missing independent verdict with a worker self-report, parent-only review, or a stale verdict from a predecessor pin.

### Credential-ingress boundary candidates

When a candidate removes a fixed environment-key allowlist, do not replace it with syntax-only trust and call the boundary preserved. Inspect the real downstream writer denylist and every adjacent control-plane consumer; protect authorization, provider/model/base-URL routing, tool/session posture, and relay-control names with a narrow denylist while leaving integration credential names non-enumerated. Test both a positive arbitrary integration key and negative control-plane keys before review. Keep the command write-only and reject reads, lists, echoes, and raw values.

Redact sensitive command arguments before every log, warning, expiry diagnostic, and operator-alert path—not only the normal success log—because an authorization or fallback path can otherwise leak the same secret that the handler itself suppresses.

### Compact verifier result integrity

Require the independent verifier's final result to be compact, machine-valid JSON with bounded output size, exact candidate identity, per-gate status, findings, blockers, mutation state, and effects. If the result is truncated, contains a truncation marker, is partial JSON, or is only a process/transport envelope, classify it as no verdict; never reconstruct acceptance from a partial transcript or infer missing fields from tool chatter. Issue one fresh compact review packet with the exact hashes and preserve the incomplete output as a blocker.

### Frozen-candidate test hygiene

Run candidate tests with `PYTHONDONTWRITEBYTECODE=1` and avoid `py_compile` or other commands that write generated files into the frozen candidate. If a diagnostic gate created `__pycache__` or another unmanifested artifact, remove only that generated output and re-read the manifest/pin before dispatching review; generated residue is candidate drift, not harmless noise.

## Compact successor-review recovery

For a rejected material candidate, the named verifier may first provide a read-only repair advisory; that advisory is implementation guidance only and never acceptance evidence. After the worker repair, issue a successor pin and rerun parent gates before any fresh review.

When a broad verifier packet times out or disconnects without a complete structured verdict:

1. Preserve the failed/partial transcript and classify it as no verdict; do not infer acceptance or rejection from process exit, progress text, or a partial inspection.
2. Verify that the candidate, manifest, pin, and artifact did not drift.
3. If the original external session is resumable, continue it with a bounded prompt. If it is ephemeral or resume returns no rollout, preserve that transport failure and do not treat it as review evidence.
4. Issue at most one fresh compact review packet without changing the candidate or check contract. Include only exact paths/regions, candidate/pin/artifact hashes, parent-gate ledger identity, required invariants, residual unavailable gates, and an exact JSON output schema.
5. Compare the completed transcript's model, provider, client, sandbox, reasoning level, candidate digest, and verdict path with the pin before acceptance.

For VonixGuardian lanes whose contract names Terra, use Terra for the independent review. SOL may provide questions/advisory planning, but does not satisfy the Terra verifier contract. A separate Terra advisory and a later Terra verifier are independent only when they are distinct read-only executions; advisory prose remains non-acceptance evidence.

Parent gate wrappers are evidence-producing code: preflight that environment assignments are invoked as `env NAME=value command`, not passed as an executable argument. If a wrapper defect returns `127` or equivalent before the real command runs, preserve it as wrapper-error evidence, repair only the wrapper, and rerun the actual gates fresh.

Reusable packet pattern: `references/compact-terra-repair-review.md`.

## Semantic negative-path closure

For candidates that validate identities, permissions, request state, caches, idempotency keys, replay protection, or other security/correctness boundaries, acceptance requires a semantic negative-path matrix—not only a happy-path test or the last verifier-reported example.

At minimum, exercise and read back:

- missing, blank, malformed, and foreign identity values;
- same-identity replay and cross-identity replay using an already-accepted key;
- enabled and disabled feature states, with and without a prior stored result;
- expiry, cooldown, rate-limit, and other ordering-sensitive branches;
- rejection before cache/idempotency lookup when identity is required;
- preservation of the original accepted result and storage state after every invalid request.

The implementation must validate the request boundary before returning a replayed or cached result. A rejection must not call the success/result-memory path. If the verifier finds two failures in the same validation/replay family, escalate the next repair brief from a single-case patch to a complete ordering/matrix audit and require regression coverage for every observed class. A verifier `ACCEPT` is not sufficient when the matrix is incomplete or stored-result preservation is unproven.

## Negative control for every fix-verifying test

A test written alongside a fix is an instrument, and it is the easiest place to fool yourself: a test that passes with **and without** the fix proves nothing while looking exactly like proof. Before citing a passing test as evidence a defect is fixed, disable the fix, re-run that exact test, and confirm it **FAILS**; then restore the fix and confirm it passes. Report both counts whenever the fix is presented as verified. An unproven test is `E-EVIDENCE`, never a verified repair.

#### A test comment that admits it cannot reach the code is a documented gap, not a justification

The most dangerous inert test is the honest one. Its author knew the path was unreachable and wrote
the reason as a comment, then asserted a nearby proxy property instead. The comment reads as care;
the assertion reads as coverage; the feature ships broken. Observed shape: a suite carried *"the
close happens on the bridge's reply path, which needs a live turn transport; what can be asserted
here is the invariant that path depends on"** — and the proxy it asserted ("the function exists
inside the same scope as the renderers") was itself false, while the real defect threw a
`ReferenceError` on **every** completed turn.

Rules:

- **Treat "requires a live transport / a real server / a browser" as a challenge, not a boundary.**
  The path is usually reachable: the module's own entry point is exported, the network call is
  stubbable, and the page can be booted in jsdom with the dependency replaced. Check whether the
  production entry point is already on `window`/the module exports before declaring the path
  untestable.
- **Grep the test tree for admission comments** — `needs a live`, `cannot be tested here`,
  `what can be asserted`, `for now we only`, `TODO: actually`. Each is a place where the proxy
  assertion may be standing in for the real one.
- **When the tested property is `X`, the assertion must be about `X`.** A proxy for `X` ("the draft
  bubble is removable") can pass while `X` ("the reply closes the draft") is dead. Name the proxy as
  a proxy in the test, or replace it.

#### Assert the reachability invariant the bug actually violated

When the defect is a scope/reference failure rather than a logic error, the durable gate is an
assertion about reachability from the **calling** scope, not inside the defining one:

```js
check('the closer is reachable from the reply path\'s scope',
  typeof win.hudCloseDraft === 'function', 'is ' + typeof win.hudCloseDraft);
// and, in the source: no bare identifier call that would bypass the guard
/^\s*hudCloseDraft\(\);\s*$/m.test(source)   // must be false
```

A cross-`<script>`-block reference cannot be caught by any test that runs inside the defining block,
because inside that block the identifier resolves fine. Only a check made from the calling side, or
a source-level scan for the bare call, observes the defect.

The usual cause of an inert test is a fixture that never reaches the failing branch: a healthy input exercises the happy path, both the broken and fixed implementations behave identically, and the case passes for the wrong reason. Reach the defective path deliberately — inject a dependency that actually throws, corrupt the persisted state the branch reads, or construct the already-failed condition — rather than assuming a normal input exercises the failure. When the defect lives in an error path, the test must be shown to enter that error path.

**A test helper that re-implements the logic under test makes the control inert.** The commonest way a mutation still passes: the test's own probe copies the production behaviour instead of calling it. Observed shape — a probe module exposed `prompt_for()` which rebuilt the same string as the shipped `system_prompt_for()`; mutating production to drop a rule left every assertion green because the test compared the mutant's output to its own duplicate. The control proves nothing and looks identical to a real one. Rule: a test helper may only *bridge* (parse a value, adapt a type, return a path); anything that reproduces the logic, the arithmetic, or the string under review must be deleted in favour of calling the shipped function. After wiring the probe to delegate, the same mutation failed correctly with the named rule missing. If a control passes on the first attempt, suspect duplication before suspecting a weak assertion.

**Do not stop at the first red control if the control itself is unproven.** A negative control that fails
for a *different* reason than the defect (a compile error, a stale results file, a mis-set fixture) gives
the same red signal as a real one. Read the failure message and confirm it names the defect's consequence,
not a harness problem. The sequence that actually establishes a verified repair is: control red → read the
failure reason → repair the fixture → control red for the right reason → fix enabled → green.

**A control that fails to fail is a broken harness, not a strong guard.** If every one of N planted
defects passes, the most likely cause is that the checker never read the mutated copy: it resolved its
target from its own location or a compiled-in default, so it validated the pristine artifact and
reported the same green result each time. Make the input path an explicit override
(`CAND_OVERRIDE` / a documented argument) and have the checker **exit non-zero with a FATAL when the
override path does not exist** — a silently-ignored override turns the whole control set into theatre
while printing a confident `PASSED`. Prove it with one call against a nonexistent path before trusting
any planted-defect run, and require each control to fail for the *named* reason. A checker that passes
all of its own controls on the first attempt has not been exercised; treat it as unverified until one
control is red for the right reason.

**A green suite is not evidence the new branch was exercised.** An injected dependency that the code path
never calls produces a passing suite that proves nothing: the branch has to be crossed for the stub to
matter. Trace whether the failing state is actually reachable from the tested entry point — a method that
only touches the money/economy boundary when a bidder exists cannot be made to fail by breaking the economy
for an entry with no bidder.

**Check whether the pass is bounded before trusting a green result.** A retry/drain loop that spins never
returns, and a test that hangs is reported as infrastructure slowness rather than a defect. Assert
termination explicitly (submit to a worker, fail on timeout) so a loop defect surfaces as a failure.

Two further traps in this shape:

- **A test double that fails forever hides the loop.** A dependency stub that always throws keeps the retry queue permanently non-empty, so the code's termination is never exercised and an infinite retry presents as a slow test rather than a failure. Fail a bounded number of calls and then succeed.
- **A bounded-termination assertion is part of the contract for any retry/drain loop.** Submit the pass to a worker and fail on `TimeoutException` (for example `future.get(10, SECONDS)`); a spin inside the test JVM otherwise consumes the whole budget and reads as infrastructure flakiness rather than a defect.

When a fix-verifying test cannot be made to fail against the broken implementation, do not report the fix as verified and do not weaken the assertion to get green — report the test as unable to exercise the defect and treat the repair as unproven.

**Negative controls must not run against a tree a reviewer is reading.** Disabling a fix to prove a test is a write to the candidate. If a verifier is mid-review, either wait for its verdict or freeze a separate copy for the control — otherwise the reviewer's own hash check will report drift and its entire set of findings becomes unusable, forcing a second review. A freeze that the parent breaks is not a freeze.

**Mechanism that satisfies both constraints: control in a throwaway tree.** You usually want the control to run *before* dispatching the reviewer, which means the live worktree must stay untouched anyway. Copy the committed tree, overlay the current working sources so the new tests exist, then revert only the specific fix with a scripted string replacement and run the one test:

```bash
CTRL=./scratch/negctl; rm -rf "$CTRL"; mkdir -p "$CTRL"
git archive HEAD | tar -x -C "$CTRL"          # committed baseline, no .git
cp <changed sources> "$CTRL/<same paths>"     # bring in the tests
python3 - "$CTRL/<file>" <<'PY'               # revert ONE fix, assert the anchor exists
import sys; p=sys.argv[1]; t=open(p).read()
old = "<exact fixed span>"; assert old in t, "anchor not found"
open(p,"w").write(t.replace(old, "<pre-fix span>"))
PY
cd "$CTRL" && CARGO_TARGET_DIR="$CTRL/target" cargo test -p <crate> <test_name>
```

Rules: pass the target dir inside the control so it cannot pollute the real `target/`; assert the replacement anchor exists (`assert old in t`) so a silent no-op cannot produce a green "control"; read the panic message and confirm it names the defect's consequence; delete the control tree afterwards. One control per fix, each reverting only its own span.

### Vacuous assertions pass without exercising anything

Inspect every new assertion for whether its values can be non-trivial. A disjointness check such as
`assertEquals(all, claims + returns)` on an empty fixture evaluates `0 == 0 + 0` and can never fail, yet it
reads as coverage of the exact property under review. Construct the fixture with real entries first, and
assert explicit non-zero counts so the test cannot silently degenerate. The same trap applies to any
identity, count, or set-equality assertion written before the objects exist.

**A test whose NAME describes behaviour it does not assert is worse than no test.** `assertTrue(true)`,
`assertEquals(1, 1)`, or a fixture-free self-comparison sitting under a name like
`partialDeliveryIsTreatedAsFailureNotSuccess` reads as verified coverage to every future reader — including
the author — and will be cited as evidence the property holds. Treat a descriptive test name as a claim
that must be backed by a real assertion, and delete or implement it rather than leaving a placeholder.
Grepping the new test bodies for tautologies (`assertTrue(true)`, `assertEquals(<x>, <x>)`, literal-only
comparisons) is a cheap mechanical check to run before citing any suite as evidence.

Two related shapes that also pass while proving nothing: a test that compares two independently generated
values (two fresh UUIDs, two timestamps) under a name implying a recovery or parity check — it asserts only
that two random generators differ; and a test that asserts a constant is unchanged (`X.ordinal() == 0`
where `X` is not the 0th constant) which is simply wrong and passes only until someone reads it. For enum
constants, assert the specific expected ordinal of the specific named constant, never a bare literal.

### A helper-level test does not prove the production path reaches the helper

A classifier, mapper, or dispatcher can have full passing unit coverage while production never calls it —
the suite passes, the property is still broken, and only an independent review finds it. After adding any
such helper, grep for its production callers and confirm the real path invokes it; if the helper is only
reachable through a path the tests construct by hand, that is dead code, not coverage.

**The projection/filter case is the important one, because the leak is invisible from inside the helper.**
A test that calls the sanitizer directly proves the sanitizer is correct and says nothing about whether the
response is built from it. Measured shape: replacing a list arm's `map(sanitized)` with a raw
whole-struct serialization — which exports the internal credential-mapping columns the feature exists to
hide — left the entire suite green, because the only leak assertion called the helper. **Assert on the
tool's actual response payload**, driving the real dispatcher and walking every returned key; a leak test
that never sees the response object cannot fail no matter what the wiring does.

### Mutation-test the new tests themselves, as a review step

Running the suite proves the tests pass, not that they would catch the defect they name. Attack the new
code in a throwaway copy and see whether anything goes red — the unasserted property families are highly
predictable, so this converges fast:

- **Half a field type.** For a partial-update surface, text fields usually get a test and the booleans,
  numbers and ordering fields get none. No-op the boolean/`sort_order` assignments and re-run: if still
  green, that half of the contract is unverified.
- **A preserved field nobody asked to change.** Replace a `to_input(row, row.hidden)` with
  `to_input(row, false)` — a plausible refactor that silently republishes every hidden record on any edit
  — and confirm a test fails. If not, preservation across an unrelated edit is untested.
- **The wiring, per the projection case above.** Swap in the unsafe serialization and confirm red.

Report each surviving mutant as a named coverage gap with the property it leaves unguarded, not as a
general "tests could be stronger". A gap you can name is fixable in the successor; a gap you cannot is
noise. Distinguish it from a **blocking defect**: behaviour that is correct today but unasserted is a
caveat that permits acceptance and requires a test, while behaviour that is wrong is a rejection.

### Reviewing a partial-update (PATCH) surface

A patch endpoint is correct only when it distinguishes three states per field, and reviewers should test
all three directly rather than inferring from the happy path:

- **Absent leaves the value; explicit null clears; a blank/whitespace string clears.** Anything that
  collapses absent and null into one branch either cannot clear a field or silently wipes every field the
  caller did not send. `COALESCE`-style SQL is the usual culprit.
- **An empty patch is refused by name**, and an unknown key is refused rather than dropped. A silently
  dropped field reports success while changing nothing, which reads downstream as "the tool worked and the
  display is wrong" — the expensive direction to be wrong.
- **Server-owned fields are refused, not ignored.** Values the client does not own (timestamps, derived
  slugs, internal foreign mappings) belong in an explicit "not settable here" error. Accepting and
  discarding one is the same silent-drop defect wearing a whitelist.
- **`changed[]` must be the real delta, not the supplied set.** Echoing back every field the caller sent,
  including ones already at that value, produces a false confirmation and a lying audit row; emit the
  fields that actually differ and expose a `no_op` flag when nothing moved. Keep the supplied set separate —
  it is what decides `empty_patch`.
- **Validation must precede uniqueness/collision checks.** The reverse order reports a conflict for an
  invalid input whose derived key happens to collide (`alpha!` slugifies to `alpha`), sending the caller to
  hunt a naming clash instead of a malformed value. Keep one order across create and update so the same
  input does not produce two different errors.
- **A destructive operation states what it did not destroy.** When deleting a row deliberately retains
  history or audit evidence, return that explicitly (`history_retained: true`) and prove it in a test that
  writes a record, deletes, and re-counts — a caller must not infer "all data gone" from a delete call.

### Never trust a boolean-returning delivery API to be all-or-nothing

Some APIs insert **part** of a payload and still report failure — for example a stack insert that fills an
existing partial slot, cannot place the remainder, and returns `false`. Treating the boolean alone as
"nothing was delivered" leaves the inserted part in the recipient's inventory while the caller keeps the
full amount queued: an unbounded duplication exploit for stackables, and the error text ("nothing was
claimed") is false. Check the leftover/remainder object as well as the boolean, roll back anything already
inserted on failure, and only journal and remove state after delivery is known complete. Grep the codebase
for an existing all-or-nothing pattern (a shop purchase or trade path usually has one) and mirror it rather
than inventing a second convention.

When counting what actually landed, derive it from the **leftover remainder**, not from a count of
fully-accepted batches. A batch loop that increments a counter only on full success under-counts the
partially-inserted final batch, so the rollback removes less than was inserted and the shortfall becomes a
free-item exploit. Compute inserted = requested − remaining for every attempt, including the failing one.

### Adding a quantity/multiplier parameter means auditing every upstream bound

When a path that handled exactly one unit gains a `count`/`multiplier`/`bundles` parameter, the parameter
itself is the easy part — the defect lives in the **clamps, caps, and thresholds that were written when the
unit was implicitly 1**. A limiter of the form `Math.min(offer.count(), headroom / price)` silently caps
the new multi-unit request at a single batch: the call succeeds, the feature reports success, and the
quantity is wrong. This is a feature that does not work while every test is green.

After adding such a parameter, grep for every use of the batch/unit size in the settlement path and ask of
each one whether it was a per-batch constant or a genuine limit. Restate limits in the **unit the caller
now controls** (total units), keep only the true ceilings, and add an assertion that the maximum legal
request actually reaches settlement rather than being clamped to one batch. Test the arithmetic and the
route separately: a router/destination test proves which target was chosen, never how much was settled.

### Replay real production data through the real crate to inspect an unobservable effect

When the candidate's effect is not directly observable — audio played into a voice channel, a rendered string, bytes sent to a provider — do not settle for reading the code and do not require a live end-to-end call to say anything useful. Build a throwaway harness crate that **links the real crate** and feeds it **real production data**:

```toml
[dependencies]
<real-crate> = { path = "/abs/path/to/crates/<real-crate>" }
```

```bash
CARGO_TARGET_DIR=<real-repo>/target cargo run --release   # reuse the real target, no rebuild of deps
```

Then pull the actual inputs out of the production log (the real reply text, the real payload, the real stored row) and pass them through the real public functions — the same `split`, `normalise`, `format`, or `render` calls the service makes. Print what the consumer would actually receive.

Why this is the right instrument:

- It cannot drift from production the way a hand-copied reimplementation does — it *is* the production code.
- It needs no credential, no account, no live connection, and no deployment, so it runs before dispatch and inside a read-only review budget.
- It converts "the code should strip the markup" into "here is the exact string the speaker hears", which is evidence a reviewer can check and an owner can read.

Feed it the awkward real shapes, not tidy fixtures: a reply that puts the answer on the header line, a numeric header, a bullet run written on one line, an emoji-only answer. The harness output is also the cheapest source of the assertion strings for the permanent unit tests.

## The platform's own validator is not the contract

A config-file gate that delegates to the platform's validator (`systemd-analyze verify`, `nginx -t`,
`sshd -t`, a JSON schema checker) inherits that validator's blind spots. It can report exit 0 while the
file is wrong in ways the validator does not model. Do not treat "the platform accepts it" as "the
contract holds" — assert the contract's own properties separately.

Worked case: `systemd-analyze verify` accepts `${VAR}` in `Exec*=` arguments and does **not** flag a
variable with no definition. `systemd.service(5)` says unknown variables expand to an *empty string*, so
deleting a unit's `Environment=ZEON_WHISPER_PORT=9000` default yields a unit that passes verification and
then runs `healthcheck.py --host 127.0.0.1 --port --timeout 30` — where `--port` swallows `--timeout` and
the readiness probe fails for a reason unrelated to readiness. A 32-check gate passed this until a
check was added asserting that every `${VAR}` in `Exec*=` has an `Environment=` definition (and, per the
same paragraph of the man page, that the program path is never a variable).

To apply this generally: for each external validator in the gate, read its manual for what it does *not*
check, then add explicit assertions for the properties the candidate actually depends on. Prefer citing
the manual page in the check's docstring so the next reader can see why the assertion is not redundant.

## A reviewer is never authorized to patch its own findings

A packet that instructs the reviewer to "apply hotfixes directly to the code if issues are found" destroys the review. A reviewer that edits the findings it reports is no longer independent, its edits are unreviewed, and its "I fixed it" claim is unverifiable by anyone including the parent.

When a task packet requests self-repairing review:

1. Keep the reviewer **read-only** and state that constraint in its brief, with an explicit prohibition on writes, patches, `git` mutations, and file creation outside its own result file.
2. Route every fix to the **parent** lane: the reviewer reports findings, the parent applies repairs against the pinned candidate.
3. After any parent repair, issue a **successor pin**, re-run parent gates, and obtain a **fresh** review of the new bytes. The predecessor verdict does not carry forward.
4. **State the substitution in the owner-facing report** — that the requested self-repairing review was reduced to an advisory one — so the deviation is visible rather than silent. A silent substitution is how an unverified patch becomes an accepted one.

A read-only reviewer brief should also require the reviewer to re-verify the candidate pin itself (tree hash, artifact hashes) before reading findings, and to report `files_edited_by_reviewer: NONE`.

## Media/artifact candidate closure

For generated or owner-supplied media, treat the source asset, derived web assets, and application behavior as one candidate packet with separate evidence for each layer. Preserve the exact original before transformation and record its raw hash; never overwrite or edit the source attachment. Derivatives must be created in an isolated candidate tree, with explicit stream selection and audio policy, then checked with media metadata and hashes.

Do not infer video-generation capability from a model selector, text success, image success, or CLI exit code. Require a real requested video artifact and verify its duration, dimensions, frame rate, codec, stream count, and intended audio state. A short source may satisfy a longer application hold only when looping is explicit and a focused browser check proves playback continues through the hold; report the source duration and UI hold separately. Manual Skip and reduced-motion behavior remain acceptance gates, not optional polish.

Use the reusable procedure in `references/video-candidate-gates.md` for uploaded/generated video candidates, derivative creation, poster/fallback validation, and browser-loop checks.

## Spec premises are claims about the codebase, not facts

An owner-authored defect spec is a **hypothesis about the source**, not established truth. Verify its
premises against the code before dispatching a worker or accepting its framing of the work.

- **Read the described surface first.** If the spec says two commands overlap, open the command wiring
  and see whether one calls the other's helper. If it says an event is untracked, find the handler and the
  scheduler call. A spec whose premise is wrong produces a worker that "fixes" a non-bug and regresses
  working behaviour — the operator then sees a new defect where none existed.
- **Re-classify the work the premise implies.** A spec may request a separation that does not exist at
  all (a build, not a refactor), or a listing that already exists in another form (an extension, not a
  feature). Say which, so the estimate, the packet, and the gates match reality.
- **Surface contradictions between owner answers instead of averaging them.** Where two answers cannot
  both hold, name the conflict, state the consequence of each branch, and ask which wins. Own the conflict
  when it is yours: a question that presumes two mutually exclusive answers is a parent error, not an
  owner ambiguity.
- **A spec's numbers are claims too.** Bounds like "max depth 6, max 5,000 entries, a sane timeout" are written without measuring the data, and a too-tight cap does not fail — it returns a correct-looking answer that is wrong. Measure the real cardinality, ship the measured bound, and state the deviation with its evidence. On a file-tree walk the supplied 5,000-entry cap returned 8.7 GB against a true 21 GB on a tree of ~41,700 entries, at `isError: false`.
- **A symptom report outranks a diagnosis.** When the owner reports what they *observed*, adopt it as ground truth and find the mechanism; when they report what they *believe caused it*, verify before
  building on it. The observed symptom is the acceptance criterion; the proposed cause is a hint. A quoted
  metric in a spec ("it reports 62 GB") is a third case: re-read it from the live source before explaining a
  gap that may no longer exist.
- **When two places in one tree claim different OWNERS for the same data, settle it before building
  against either.** Doc comments are claims, and a tree mid-migration carries both the old and the new
  one — each plausible, each committed, both shipping in the same binary. Measured on `vonix-webapp`:
  `registry.rs` said "the server list is owned here… the database is the only source of truth" while
  `mcp.rs` said the authoritative panel mapping "lives in Postgres… reads it there rather than
  duplicating the column." A new admin field was wired to the SQLite copy, so the operator saved a value
  the control plane never read and asked the question a reviewer owed him first: why is it still pulling
  from Postgres?

  Resolve ownership from **live consumers, not the comment that matches the task**:
  - grep every reader of the field across *all* services sharing the store, and separate those that
    perform real effects (power control, scheduled actions, billing) from those that only display;
  - treat the column existing in two stores simultaneously as the signature of a half-finished
    migration, not as a licence to pick the newer-looking one;
  - when the shared store also backs another live service and holds a credential store for the same
    feature, "move it to its own DB" is a cross-service migration with its own candidate, gates and
    authority — never a side effect of a UI fix. Say so, and let the owner choose the direction (port
    the consumers vs. correct the stale comment and keep one shared authority) before writing code.

## Multi-round review: hand the successor the LEDGER, not the verdict

For a material candidate that fails review, the second round is where reviewers stop being useful — a
reviewer handed only "here is the fixed tree" re-reports the same findings or invents adjacent ones, and
the work never converges. The shape that does converge, observed across three rounds on a 150-page
content deliverable:

1. **Encode round 1's findings as a numbered ledger with the repair claimed against each.** Table rows:
   `<id> | <finding> | <repair claimed>`. Include the non-blocking rows — they are the cheap wins.
2. **Ask explicitly for a per-row HOLDS / PARTIAL / DOES-NOT-HOLD with evidence**, plus "do not trust the
   ledger, check it against the files". A reviewer that merely re-reads the tree misses a repair that is
   claimed, plausible, and absent.
3. **Predeclare what is NOT a new finding.** Repairs that are deliberately deferred pending separate
   authority (a schema registration, a deploy step) will otherwise be re-reported as fresh blockers every
   round, and the candidate can never pass. List them as known-deferred in the brief.
4. **Ask what the repairs broke.** Repairs that restructure link topology, split pages, or delete records
   reliably create a *new* class of defect in the same area. Expect it: the round that closes an
   orphaned-content finding is the round that introduces wrong-destination links.
5. **Fix the whole class named by a finding, not the named instance.** A finding of "48 of 91 pages are
   orphaned because one filter is too strict" is a class; patching one page guarantees the next round
   finds the other 47.

### A decision duplicated across call sites will diverge, and the repair is ONE predicate

When a finding says "this filter/predicate is wrong", the fix is not to correct the line it named. The
same decision is usually re-implemented at every consumer, and they drift: observed shape — three sites
each decided "does this entity get its own record" with a slightly different condition (`emit if archive
== 0`, `index if not internal`, `list if it has beats`). Each looked correct alone. Together they wrote
records to disk that no index or table listed, so the objects existed but were unreachable — and the
round that fixed one site moved the gap to another.

- **Grep for every consumer of the decision, not just the line in the finding.** Search the flag/field the
  decision reads and the outcome it produces (`disposition`, `include`, `eligible`, `visible`), and for
  each branch that writes, indexes, lists, or links.
- **Collapse to one computed classification consumed by all of them**, e.g. a single map from entity to
  `page | table | omit`. A consumer that recomputes the rule is a future divergence.
- **Add a reconciliation assertion**: the partitions must sum to the total inventory. "141 of 141" is a
  checkable property; "the counts look right" is not. The gap of three items was only visible as
  `57 + 12 + 72 = 138 ≠ 141`.
- **Re-check a claimed repair against the same test the finding used.** A repair described as "exclusion
  applied before the datapack test" that lands in only one of three functions is a DOES-NOT-HOLD, and the
  next round will say so.

### A repair that adds an early return must close every paired lifecycle it crosses

When a repair inserts a `return` / `continue` / early-exit into a function that owns a **start/end pair** — a playback window, a lock guard, a transaction, a span, an in-flight counter — the new exit path leaves the pair half-open, and the failure is worse than the original defect because it is permanent instead of per-request.

Observed shape: adding an early return for "nothing to say" between `window.note_start()` and `window.note_end()` left `started=Some, ended=None`, so `is_capturing_for_reply` returned true forever and the bot went mute for the rest of the call. The same path also skipped the failure counter, so it logged a clean completion while saying nothing.

Rules for any repair of this shape:

- **Enumerate every exit path after the `start` call** and confirm each one reaches `end` — including the ones the repair newly created. Prefer a guard/scope-drop that cannot be forgotten over a manual `end()` per branch.
- **An early return is also a semantic claim.** Returning early from a round that produced no output is a *failure*, not a silent success: increment the failure counter and warn, or the operator sees `complete=true` for work that never happened.
- **Assert the pair is closed in the test, not just the return value.** Cheap assertions: `!window.is_playing()`, and `is_capturing_for_reply(now + long_timeout, tail)` is false. Asserting only `failures == 1` still passes if the window leaks.

### A narrowing repair reproduces the original defect in the shape it forgot

When the finding is "this input shape is mishandled", a repair that adds a condition for the reported shape and leaves the neighbouring one uncovered moves the bug rather than fixing it. Observed twice in one candidate: a parser fixed for `## Name: answer` on one line still spoke a bare `## 1` (answer on the next line) as the name "one" — the exact class of defect being repaired, one shape over.

- **Write the test for the shape the code's own prompt/docs produce, not for the shape in the finding.** If the prompt asks for the answer on the next line, the bare header is the *expected* production input.
- **Enumerate the input matrix before choosing the condition**: bare label, label+inline body, label+colon+body, numeric label, unknown label, multi-word non-label, headerless. A condition covering two of seven is a partial repair.
- **Prefer validating against known-good data over inferring from syntax.** Matching a label against the round's actual speakers settled every one of those cases at once; punctuation and length heuristics could not.

### Re-verify the reviewer's own factual claims against the source

A reviewer's finding is a hypothesis about the code or data, and its supporting numbers are as likely to
be wrong as yours. Resolve every factual dispute against the **primary source**, not the reviewer's
summary or your own prose:

- A flagged error ("this says ants; it is termites") is settled in the task/config text that ships the
  behaviour, not by re-reading the page that was flagged.
- A count dispute ("134 vs 141 modids") is settled by re-deriving it from the artifact with a correct
  parser. Both figures were wrong in that round — the real number came from parsing only the `[[mods]]`
  block and unpacking nested jars.
- Record which side was wrong in the ledger row. "HOLDS — and the earlier count was also wrong" is a
  more useful entry than a silent correction.

**Expect the findings to be real.** On a content candidate the first verdict was FAIL with seven blocking
findings, and every one was a genuine defect — including a factual error a downstream reader would have
acted on, and a parser bug that published a component under the wrong identity. Treat a first-round PASS
on a substantial candidate as more suspicious than a FAIL.

## Ask about decisions, not about your own confidence

Ask only when an answer **changes what gets built**. A question whose answer would not alter the
implementation is noise, however well-intentioned.

- **Batch decision-changing questions** into one call rather than a chain of single questions.
- **Stop asking once the load-bearing answers exist.** When the owner indicates they have already
  answered, any remaining item is either derivable from the answers already given or was never
  load-bearing — resolve it from the code, state the assumption explicitly, and proceed. A repeated ask is
  a defect in the workflow, not diligence.
- **Do not convert an answered item into a fresh question.** Re-asking something already settled, even
  reworded, reads as not listening and burns the owner's attention on the thing they just resolved.
- **A repeated non-answer is an answer.** If an interface makes the options unreadable, re-format once
  with numbered options under a clear header; if it still does not land, choose the branch that matches the
  code's existing behaviour, state it, and move on rather than looping.
- **Prefer the clarifying question over a confident wrong build** when a premise is wrong — a question at
  dispatch time is the cheapest correction available.

## Stop conditions

## Source-derived feature inventory (what the tree actually contains)

When a card asks for a feature manifest, never hand-count symbols. Enumerate, then grade:

- Three tiers, never collapsed: `SOURCE_PRESENT` (definition at file:line), `WIRED` (production call
  path outside `#[cfg(test)]` and outside the defining module), `EXECUTED` (a recorded execution
  artifact). Source reading must be structurally incapable of producing `EXECUTED` — that is the
  only thing that stops a manifest from becoming an advertisement.
- A `--help` listing proves a subcommand is *compiled and dispatched by clap*. It does not prove the
  subcommand's effect, and it must not promote a whole family. Promote only the CLI entry itself.
- Two counting traps that produce confidently wrong numbers, both real:
  - An authorization predicate and a dispatch arm are identical as literals
    (`("POST", "/x") => authenticate(...).is_ok()` inside a `match (method, path)`). Classify arms
    by whether the body produces a response, or the route count inflates and auth checks appear as
    features.
  - A sub-dispatcher matching a *suffix* (`strip(path, prefix)` then `match (method, rest)`) yields
    fragments like `POST /claimable`. Report those separately; never fold them into the absolute
    pair count a README states.
- Cross-check the count against an independent existing gate (e.g. `check_docs.py` re-derives route
  pairs and panel counts by its own method). Two implementations agreeing is the strongest evidence
  available without a server.
- A documented figure can legitimately have an alternate basis (`20 assets` beside 24 files = the 20
  non-HTML files). Check alternate bases before crying stale, and record which basis matched.
- When the tool writes its report *inside* the tree it pins, exclude that path from the dirty hash
  and record the exclusion, or every run perturbs the pin it describes (non-deterministic output).
- Verify the scanner catches real failures by mutating a `git archive HEAD` copy — never the
  worktree — and re-running. Plant: a wrong documented count, and a registry with every
  `register(...)` removed (the empty-discovery case, which must not look like a tree with no tools).
- Scan every filesystem probe through `root`-relative joins. A CWD-relative `os.listdir` inside a
  fixture test will silently inventory the *real* repo and make the test pass for the wrong reason.
- Rust literals hold the payload (`"/api/x"`, `"tool_name"`); a comment-stripping mask must blank
  literals for brace matching but keep a second view that preserves them for payload regexes. Two
  index-aligned views over the same text is the cheap way to get both.

## Successor pins and record lockstep

- Recompute source equivalence every time; never assert it from recollection. `git diff --stat <reviewed> HEAD -- src/` must be empty for the earlier review to cover the current tree, and any commit after the reviewed pin that touched `src/` is a fresh-review trigger even when the change looks behaviour-preserving.
- A successor pin changes the candidate commit, tree, and release path. Update the acceptance record, the ledger entry, and the handoff in the same pass, then grep every record for the old digest and release path so no stale identity survives. A docs-only successor still needs a commit, a fresh tree, re-run gates, re-publication, and a read-back of the new release path and public status.
- Keep the reviewed source commit recorded separately from the published candidate commit; the equivalence claim stays checkable only if both identities are present.
- When a verifier flags a threshold asymmetry, measure the effective value against the real rule instead of reasoning about comparison operators, and prove whether both sides call the same shared function before calling it a client/server disagreement. If both sides share one gate, the asymmetry is consistent and fail-closed by construction — record it as a measured non-blocking note, not a defect.

## Stop conditions

STOP on identity drift, missing required evidence, unresolved scope, failed gate, provider/route failure, verifier non-independence, protected-data route failure, ambiguous authority, or any forbidden effect. Do not repair a rejected candidate in place; create a successor and rerun affected gates.

## On-demand references

| Need | Load |
|---|---|
| Dirty-tree candidate copies and isolated builds | `skill_view(name='candidate-acceptance-verification', file_path='references/dirty-tree-candidate-pinning.md')` |
| Shared-gate threshold boundaries, byte-identity re-checks, and successor-pin record lockstep | `skill_view(name='candidate-acceptance-verification', file_path='references/shared-gate-boundary-and-byte-identity.md')` |
| Full historical branch runbook, exact commands, examples, and troubleshooting | `skill_view(name='candidate-acceptance-verification', file_path='references/legacy-full-runbook-20260822.md')` |
| Static Home status-refresh candidate gates and service-worker cache closure | `skill_view(name='candidate-acceptance-verification', file_path='references/home-status-refresh-candidate-gates.md')` |

The reference preserves the prior full procedure. Load it only for the branch needed; do not preload it for routine candidate work.

## Verification

A final report must include exact candidate/pin digest, changed paths, parent commands and results, artifact/runtime evidence, independent verifier identity and verdict path, blockers, effects, and owner actions. A successful worker or process is never sufficient.
