# Bounded Grok dispatch and quota recovery

Use this reference when a substantial repository task is delegated to direct Grok Build CLI, especially when the owner says to proceed with a broad set of changes or explicitly allows Grok subagents.

## Phase ledger

Keep the phases separate and durable:

| Phase | Purpose | Suggested bound | Required result |
|---|---|---:|---|
| Preflight | Inspect live state, route, dirty paths, toolchain, disk | 1 short run | pin + scope + worker brief |
| Inspection | Map relevant files, contracts, tests, and risks | 10–20 turns | compact findings, no implementation claim |
| Implementation | Edit only the pinned candidate | 25–40 turns | changed paths + durable candidate result |
| Parent gates | Run tests/build/diff/scope checks outside Grok | parent-owned | raw command evidence |
| Repair | Address reproduced findings only | 10–25 turns | successor candidate/result |
| Independent review | Fresh read-only verifier | separate route | structured verdict or blocked packet |

These are planning bounds, not a license to exhaust a quota. Stop a phase when it has produced its durable result; do not keep a worker alive for a generic “polish everything” loop.

## Optional Grok subagent contract

The default is one Grok worker. If the owner explicitly authorizes Grok to delegate, include all of these constraints in the brief:

- maximum count and named disjoint responsibilities;
- read-only inspection unless a specific candidate path is assigned;
- no credentials, environment dumps, live tenant data, deployment, service restart, billing, migration, DNS, publication, or external writes;
- no acceptance or independent-verifier role;
- parent reads back every changed path and artifact, including subagent-created files;
- stop if the subagent scope overlaps another writer or expands beyond the pin.

Subagents are an optimization, not evidence and not a reason to fan out automatically.

## Route and substantive availability

Run a fixed-marker probe to prove that the launcher can reach the requested model. Record only sanitized model/provider/exit evidence. Then run the substantive bounded task. The marker probe does **not** prove that the substantive request has enough entitlement, token balance, context capacity, or output-file capability.

Treat any substantive 402/entitlement error, reconnect exhaustion, non-zero exit, partial final response, absent durable result, or stale/candidate-mismatched report as `BLOCKED` / no candidate completion. Do not infer completion from a successful marker probe, worker startup, file edits, or parent test results.

## Quota-failure recovery

1. Stop or wait for the failed worker to quiesce; do not launch a duplicate while it is alive.
2. Preserve the exact worker brief, log, process/session identifier, and partial candidate.
3. Reconcile `git status --short --untracked-files=all`, changed paths, generated artifacts, and any worker result. A partial worker result is candidate input, not acceptance.
4. If parent repair is authorized, create a successor pin before editing. Hash the predecessor patch and record the repair scope.
5. Use a compact same-contract continuation only if the route has verified capacity; otherwise use an explicitly authorized same-contract fallback. Never silently change model/provider or downgrade the verifier requirement.
6. Rerun parent-owned gates from the successor candidate.
7. Obtain fresh independent verification against the successor. A provider failure is not a verdict; parent gates cannot be promoted to independent acceptance.

Observed failure pattern:

```text
HTTP 402 Payment Required
You do not have enough Routera tokens for this model.
```

The correct disposition is to preserve the candidate unaccepted and record the route blocker. Do not retry the same oversized prompt blindly.

## Dirty worktree identity

When the source tree already contains owner changes:

1. Record the source `HEAD`, branch, status path set, and a binary patch of the pre-existing tracked changes.
2. Create an isolated worktree from the exact base commit.
3. Apply the preserved owner patch into the candidate worktree.
4. Let Grok edit only the candidate worktree.
5. Include new/untracked files explicitly in the candidate packet. Plain `git diff` omits untracked files; use an explicit manifest or `git add -N <new-file>` before generating a complete review patch.
6. Recompute candidate path set and patch hash before every verifier dispatch.
7. Any parent edit after worker output creates a successor pin and invalidates prior verifier evidence.

Keep worker logs, prompts, pins, and verifier outputs outside the source candidate unless the repository explicitly requires them. Do not read or persist credential values while preparing the packet.

## Completion contract

A complete Grok phase returns a structured result naming:

- status: `candidate_complete`, `blocked`, `needs_escalation`, or `failed`;
- exact workspace/base/candidate identity;
- changed and excluded paths;
- commands, exit codes, and raw artifact paths;
- unresolved issues and unavailable gates;
- no-effects statement;
- next action.

A worker that edits files but does not produce the requested durable result is partial/blocked, not complete. Parent Hermes owns the final disposition and keeps acceptance separate from every effect authority.
