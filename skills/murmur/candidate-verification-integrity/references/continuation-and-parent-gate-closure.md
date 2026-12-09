# Candidate verification continuation notes

## Claude Code same-session resume

When a UI/architecture review must continue in the same Claude Code conversation after a wrapper drop, preserve the original session ID and verify the CLI's returned `session_id` and success state. A local transcript file is only historical context, not proof that the backend can resume it.

Use the same Claude Code route and role, but do not combine `--bare` with `--resume`: the bare mode can remove the persistence context required for lookup. Retry the unchanged session with the repository explicitly available (for example, `--add-dir <workspace>` when the review needs repository access). Do not silently create a new session. If the backend still returns `No conversation found`, record continuation as unavailable and preserve the candidate as unaccepted; only a successful response naming the original session clears the continuation gate.

After the resumed review returns, verify:

- returned session ID equals the requested original ID;
- route/model/role and read-only or candidate-only permissions are unchanged;
- the prompt names the exact current candidate and delta scope;
- any edits are inspected as a successor candidate with fresh parent gates and independent verification.

## Parent-gate and manifest closure

A worker report saying “all gates passed” is not a gate record. Re-run each relevant command in a separate parent-owned invocation, especially when a combined readiness command exits nonzero because it reports external `BLOCKED` items rather than code `FAIL`s. Preserve the exact distinction: `pass=N blocked=M fail=0` is not a clean launch gate.

Only after parent gates finish should the parent generate a successor manifest. The manifest must include the complete live porcelain path set, hashes for tracked and untracked candidate files, branch/HEAD, and tracked-diff hash. Recompute the path symmetric difference after generating it; a matching count alone is insufficient. Any source, test, documentation, generated artifact, prompt, or manifest-relevant change after the manifest invalidates downstream verification and requires a new successor pin.

## Scope and evidence hygiene

Do not let a large dirty tree obscure ownership. Keep the prior candidate's path set and the new delta visible, preserve unrelated owner changes, and classify failures against touched paths/dependencies. A candidate can pass deterministic local gates while remaining rejected for unwired routes, live PostgreSQL/RLS/concurrency evidence, node privilege deployment, restore/monitoring/TLS, billing, or owner/legal evidence.
