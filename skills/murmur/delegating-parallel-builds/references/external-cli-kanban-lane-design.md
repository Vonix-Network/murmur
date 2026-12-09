# External CLI lanes under Hermes Kanban

Use this reference when an orchestration plan names standalone coding CLIs (Claude Code, Codex CLI, Grok Build, OpenCode) rather than ordinary Hermes subagents.

## Version-scoped finding

Verified on Hermes Agent v0.18.2 (2026-07): `delegate_task` constructs child Hermes `AIAgent` instances. It does not select a standalone CLI executable as a child backend. Re-check the installed docs/source before relying on this statement in a later version; external worker backends are an evolving surface.

The v0.18.2 Kanban kernel can still provide durable lifecycle tracking for external CLI work. Its default dispatcher lane is a named Hermes profile, while custom/plugin lanes can supply their own spawn mechanism. The paved interim pattern is a thin Hermes worker profile that launches the CLI, sends heartbeats, independently verifies its diff/tests, and alone calls `kanban_complete` or `kanban_block`. A bundled Codex-lane skill demonstrates this ownership model.

## Primitive selection gate

1. If the task asks for a normal Hermes reasoning child, use `delegate_task`.
2. If the task explicitly asks for Claude Code, Codex, Grok Build, or another CLI, first verify whether the installed Hermes version exposes a native external-worker backend.
3. If no native backend exists, choose one of:
   - **Kanban wrapper profile** for durable status, retries, audit trail, and human review.
   - **Tracked terminal subprocess** for an ad-hoc one-session job.
   - **Plugin/custom lane** only when the wrapper profile cannot satisfy lifecycle or scale requirements.
4. Do not modify Hermes core merely to avoid a small wrapper. Pilot the wrapper first; promote to a formal plugin/backend only after observed operational value justifies the maintenance cost.

## Headless-first output contract

Do not assume a coding CLI needs a PTY. Prefer its non-interactive mode and inject only the final result into the orchestrator context; keep progress/transcripts in a log file.

| CLI | Headless invocation | Final-only capture |
|---|---|---|
| Claude Code | `claude -p ... --output-format json` | Parse the final JSON object's `result`; reject non-success subtype/terminal reason. |
| Codex CLI | `codex exec ... -o <final-file>` | Read `<final-file>`; optional `--json` JSONL belongs in the audit log, not parent context. |
| Grok Build | `grok -p ... --output-format json` | JSON mode emits one object at the end; use `streaming-json` only for a progress consumer. |

Use `pty=true` only when authentication, an interactive session, or a CLI-specific feature actually requires a terminal. Headless subprocesses are easier to supervise, timeout, parse, and retry.

## Kanban ownership contract

The wrapper profile, not the CLI, owns board truth:

1. `kanban_show()` and validate task scope.
2. Create/select an isolated worktree or explicitly disjoint workspace.
3. Start the CLI as a tracked subprocess and record the process/session handle in task metadata or comments.
4. Emit `kanban_heartbeat` while it runs.
5. Parse the final-only result, but treat it as an untrusted self-report.
6. Inspect `git diff`, enforce the file-scope contract, and rerun canonical tests from Hermes.
7. `kanban_complete` only after independent verification; otherwise `kanban_block` with a concrete reason and artifact/log pointers.

Kanban does not infer external CLI progress merely because a terminal process exists. Board visibility comes from the wrapper/plugin's claim, heartbeat, comment, and terminal lifecycle calls.

## Concurrency is two separate budgets

`delegation.max_concurrent_children` limits native Hermes children. External CLI subprocesses need their own bound, usually enforced by `kanban.max_in_progress`, `kanban.max_in_progress_per_profile`, and (when appropriate) `kanban.max_spawn`. Size these from live CPU, available RAM, build/test behavior, API limits, and write-collision risk. Do not treat a large native-delegation cap as permission to start the same number of OS-level coding workers.

## Model-routing pilot discipline

Do not choose lanes from headline per-token prices or one benchmark alone.

- Confirm the model ID is actually exposed through the authentication/provider path the CLI will use.
- Record actual input/output/cache tokens, billed cost or subscription marginal cost, latency, completion rate, correction count, and review findings on representative tasks.
- Compare the same task, harness, permissions, effort, and acceptance criteria. Terminal-agent benchmark scores from different harnesses are not automatically comparable to a restricted Kanban orchestrator.
- Always run deterministic scope and test checks. “Spot-check” may reduce expensive model review for low-risk work; it never means skipping verification.
- Use risk boundaries rather than worker self-report or raw file count for review checkpoints: auth/security, schema/API, data migration, shared contracts, integration, and final merge.

## Review-lane economics

Run the expensive reviewer after deterministic checks so it does not spend tokens reviewing obviously broken work. Prefer standard-speed review when latency is not gating a release; fast/premium inference is an explicit latency purchase, not an automatic quality setting. Keep independent review sessions fresh per batch to reduce anchoring on prior implementation context.
