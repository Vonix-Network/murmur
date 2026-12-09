# Direct Grok versus Hermes delegation

Use this reference when an owner has selected SuperGrok/Grok Build for implementation and the run also needs independent review. The durable rule is mechanism separation: a direct Grok worker is not a Hermes delegated child, and an independent reviewer must be a separate execution with a clearly stated purpose.

## Route decision

1. Prove the live direct Grok launcher and exact model before dispatch. Record the route/model identity without printing credentials.
2. For eligible implementation, launch the real CLI in the pinned workspace. A typical bounded shape is:

```text
/absolute/path/repo/.workflow/task.md
grok --prompt-file /absolute/path/repo/.workflow/task.md \
  -m grok-4.6 --reasoning-effort high --cwd <workspace> \
  --always-approve --max-turns 100 --disallowed-tools Agent \
  --output-format plain --no-alt-screen
# Use medium only for bounded mechanical/static lanes. Omit --disallowed-tools Agent only for explicitly approved native disjoint fan-out.
```

Use the live launcher/help and owner-approved flags; the example is a contract shape, not permission to guess a path or bypass a route gate.

3. Do not wrap that implementation call in `delegate_task`. The parent process owns the CLI lifecycle; the worker remains candidate-only.
4. If the direct route is unavailable, stop or use only the explicitly authorized same-contract fallback. Do not silently turn a fallback into the selected direct route.

## Review route

After the direct worker returns a complete candidate:

- Parent Hermes reads back the exact changed paths, candidate hash, worker report, and deterministic gates.
- For R3/R4 or owner-required acceptance, dispatch exactly one independent read-only verifier against the pinned candidate. When an exact direct verifier CLI is specified, use it rather than adding a redundant Hermes child. For example, the owner’s Sol route is a fresh direct `codex exec` with exact `openai/gpt-5.6-sol` and the approved provider setting; verify the live route before use.
- `delegate_task` is appropriate only when a separate Hermes reviewer/orchestrator is actually needed and its contract is independent, read-only, bounded, and non-overlapping. Its role must be stated in the report.
- A worker’s exit code, report, or self-described completion is never independent evidence.

## Repair after rejection

A verifier rejection is a candidate transition, not permission for a Hermes child to become the implementation worker. Send substantive or coherent findings back through the same direct Grok CLI mechanism, preserving the workspace and scope contract. A material repair creates a successor pin and requires fresh deterministic gates plus fresh independent verification. Exception: a very small, low-risk, clearly scoped repair with an obvious deterministic check may be performed directly by Luna in Hermes; do not delegate that repair solely to avoid parent editing.

If the original direct CLI lineage is unavailable, record that route blocker and use only an explicitly authorized same-contract fallback. Exception: a very small, low-risk, clearly scoped repair with an obvious deterministic check may still be performed directly by Luna in Hermes. Do not silently substitute Hermes-native Grok or `delegate_task` while reporting the run as direct Grok.

## Delegation control discipline

`delegate_task list` and `delegate_task steer` are controls for an already-live Hermes child. They are not progress evidence and should not be used as repetitive polling, status theater, or a substitute for reading the child’s durable output. Do not create overlapping reviewers after the owner changes the implementation route. Stop an obsolete child or let one bounded in-flight review finish, then use the replacement route once.

A final report should make the split auditable:

```text
Implementation: direct Grok CLI, exact model, workspace/session
Verifier: direct Sol CLI or one Hermes child, exact independent contract
Delegation purpose: none / one named advisory review or orchestration task
Acceptance: parent-owned evidence and verifier verdict
Effects: separately authorized or not performed
```

## Evidence checklist

- direct launcher/model route was freshly proven;
- implementation command and workspace are recorded;
- no implementation or repair was routed through `delegate_task` when direct Grok was selected;
- candidate identity survived worker completion and any repair;
- verifier was separate and read-only;
- no redundant fan-out/list/steer traffic was mistaken for evidence;
- acceptance and owner effect authority remain separate.
