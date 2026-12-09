# Async fanout results vs parent-side progress

Hermes `delegate_task(tasks=[...])` batch results return asynchronously. A parent can continue making verified progress while children run, but must label integration state honestly.

## Rule

If parent tests/builds pass before child summaries land, report the state as **parent-side verified, pending subagent summaries**. Do not imply full fanout integration until children return and their claims are reconciled.

## Workflow

1. Parent keeps the critical path local: source inspection, surgical fixes, direct verification.
2. Write `integration.md` / `final-report.md` with a pending-subagent note.
3. When child summaries arrive, verify claims against:
   - `git diff` / `git status`
   - build/test output from the parent thread
   - source file evidence
4. Only then update the final report from "pending" to "integrated".

## Why

Subagent summaries are self-reports. They can be late, incomplete, or describe tests/files incorrectly. Parent-side verification is authoritative, but it is not a substitute for reconciling delegated work when the user explicitly requested an Ultracode/fanout wave.
