<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Smallest execution primitive

- One tool call or mechanical glue: use the direct tool or `execute_code`.
- Small R0–R1 inspection or local draft: keep it in Hermes.
- Very small, low-risk, clearly scoped code edit with an obvious deterministic check: Luna performs it directly in Hermes; do not delegate solely to avoid parent editing.
- Multi-file, multi-turn, reasoning-heavy implementation or review: use the actual approved CLI worker when optimal.
- Parallel work requires disjoint ownership, a parent-owned integration surface, and a reason fan-out improves coverage or wall-clock time.
- **An owner's requested lane count is a ceiling, not a target.** "Give me N workers" means the owner wants throughput, not N artifacts to reconcile. Fan-out pays only when the lanes are genuinely independent; on one interdependent surface (a new UI plus its backend plus its tests) every lane re-derives the same baseline, invents its own storage/API shape, and the parent then spends more time reconciling than the parallelism saved. Choose the smallest lane count that covers the disjoint parts, pin the shared contract first, and say why you dispatched fewer. When asked "can you do it faster," the honest answer is usually fewer lanes with a pinned contract and focused gates — not more workers.
- Each additional lane carries a fixed discovery cost. Ten lanes that each spend their first third rediscovering the repo produce less than three lanes that were handed the contract and told where to start.
- A named CLI means the real CLI path, not `delegate_task` role-play. Record mechanism, workspace, model/provider, requested and resolved per-session reasoning, sandbox, and session ID. Treat an owner-selected cost/effort setting as a wave-specific pin, not a permanent model default; changing the next-dispatch setting does not change a live attempt.
- Keep provider allowance and local execution accounting distinct. Raw cumulative input can include cached input that the provider meters differently; never present a local raw total as verified billed usage, and never add a cached-input subset twice. Label owner-reported dashboard snapshots as owner-reported, preserve their observation time, and reconcile subsequent usage rather than treating the snapshot as permanently current.
- Follow the owner's current execution allowance rather than inventing tiny per-lane stop limits that repeatedly interrupt healthy finishers. When an aggregate allowance applies, keep its accounting and review reserve explicit; label conservative local estimates as estimates, not the provider meter. When the owner removes optional token/time cutoffs, remove them from the actual running consumer or issue a verified successor; editing a brief alone cannot change cached limits. Preserve real provider, safety and authority stops. Resume same-route workers in supported existing threads with preserved candidates instead of restarting discovery.

Before consequential dispatch, run evidence preflight. Unknown material risk is at least R3. A missing capability is a blocker, not a reason to delegate around it.

### Preserve long-running task controls when native delegation cannot

If the native delegation backend rejects required controls such as `max_runtime_seconds`, `workspace_kind`, or `workspace_path`, do not retry with those fields removed: that silently changes the task's durability, timeout, or write-root contract. For a task that needs a long wall-clock budget or a durable/shared workspace, route it through the Kanban dispatcher instead:

1. Inspect the live board with `kanban_list`; verify the intended assignee is spawnable and the workspace path is classified and available.
2. Create one bounded `kanban_create` task carrying the same immutable pin, allow/deny scope, candidate-only output contract, `completion_contract`, `workspace_kind`/`workspace_path`, and a timeout at least as large as the owner requires.
3. Read the task back with `kanban_show` and report its actual state (`ready`, `running`, `blocked`, or `done`); `ready` means queued, not started.
4. Do not call the stripped native delegation a successful fallback, and do not create a second writer in the original root while the Kanban task may claim it.

This preserves the contract instead of trading away the controls that made the delegation safe.
