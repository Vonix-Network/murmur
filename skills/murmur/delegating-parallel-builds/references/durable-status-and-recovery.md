# Durable status and recovery

Use for long-running multi-lane implementation, partial handoffs, stopped workers and integration recovery. Persist state outside the conversation; keep acceptance and effect authority with the existing evidence-gated contract.

## Before dispatch

1. Map each required user path to its implementation owner, registration/integration owner, focused positive/negative test, final gate and deliverable. A requirements file that does not drive assignment can leave major features uncovered while component builds stay green.
2. Pin the root/tree, dirty-state policy, route/reasoning, explicit file/test ownership, output schema and forbidden effects. Include proposed new test filenames, not merely existing files; scope guards must be meaningful without manufacturing avoidable filename conflicts.
3. Give shared-file seams one owner. Require a leaf to supply exact hook hunks and demonstrate them against the actual host in an isolated scratch copy when it cannot modify the registry itself. Identify the tested overlay and source hashes; do not substitute a path-included shim or toy host for the final application gate.
4. Prove worker execution, same-thread continuation, candidate capture, repair dispatch, integration and designated review handoff before multiplying the wave. A monitor that can only log exits is not a completion controller.

## Interpret returns, then choose the next action

| Observed state | Parent action |
|---|---|
| Wrapper started or prompt queued | Report starting/queued; require actual runtime/tool evidence before claiming execution. |
| Exit zero, report missing/malformed or `PARTIAL` | Preserve source/output; classify the missing evidence and resume the next concrete authorized task. Do not label the lane complete from the exit code. |
| Library/source tests pass, application hooks absent | Keep implementation/wiring open; assign the exact seam and actual user-path test. Do not recategorize wiring as owner-only work. |
| Focused test or normal build fails | Preserve the failing result, repair within pinned ownership, rerun the discriminating check and checkpoint. Escalate repeated identical failures instead of blind retries. |
| Scope or candidate identity differs | Stop affected writes/merging, preserve evidence and reconcile; use an explicit successor pin when a scope correction is warranted. Never rewrite the old pin or silently waive the mismatch. |
| Operator-imposed pause no longer matches current owner instruction | Reconcile live writer/lease state, update the actual consumer and resume the same candidate under the authorized route. Verify tools execute again before calling recovery successful. |
| Actual quota, credentials, safety or authority unavailable | Stop the affected action, retain typed blocker/evidence and use only an approved availability check or authorized fallback. Do not hammer a rejected route or bypass a gate. |
| Component ready with checked paths, hooks and artifacts | Capture scope-valid bytes and queue integration; worker conclusions remain candidate data. |
| Integrated source ready | Freeze exact bytes, run fresh final gates, then obtain the designated read-only verification. Only Hermes records acceptance. |

## Handoff without draining the fleet

- Use checkpoint states such as `SOURCE_QUIESCENT`, `INPUT_CAPTURED`, `READY_FOR_INTEGRATION` and `VERIFYING`; keep them distinct from process lifetime and acceptance.
- Require all source writers for the captured input to settle, not every unrelated agent in the mission to exit. A parent waiting for child patches while their collector waits for that parent to finish creates a workflow stall.
- Release the input lease only after the exact tree/patch and report are captured. Validate source identity before the next writer starts; do not solve a stalled handoff by creating overlapping writers.
- Deliver one bounded continuation naming the current defect, exact module, executable check and report path. Preserve completed work and context; avoid restarting an architecture survey.
- Automatically refill eligible slots with genuine ready work. A partial component is not an idle slot to forget, and unrelated completed work is not a reason to serialize remaining disjoint implementation.

## Keep verification efficient and honest

Use focused tests during edits, repair shared seams as components arrive, and schedule fresh whole-workspace/browser/client/artifact gates after the corresponding source converges. Any later relevant source change invalidates its earlier evidence. Do not repeatedly package known-incomplete source or call a binary from a prior baseline the final merged artifact.

Inspect owned builds and caches before diagnosing slowness. Reuse the verified scratch, browser/display and toolchain setup; isolate mutable targets and application homes. Never terminate a quiet model/build solely for elapsed time. Kill only exact owned abandoned processes within authority, and verify cleanup rather than using broad name patterns.

## Reporting and continuity

Persist session/thread, route, candidate identity, owned changes, test/artifact paths, last verified gate, unresolved implementation, owner-only checks and the next executable transition. Notifications are separate delivery work: an active reporter or local stdout is not a delivered message.

Give the owner concise executing/queued/returned/blocked counts and concrete deliverables. Explain a real pause or blocker immediately; do not equate tool-call counts, RPM, source markers, wrapper health or worker confidence with productive completion. Keep final acceptance and authorized external effects explicitly separate.

Related depth: `references/file-backed-wave-status-tracker.md`, `references/recovery-pattern.md`, `references/provider-timeout-watchdogs-and-durable-reports.md`, and `references/async-fanout-parent-progress.md`.
