# Codex session continuation

Use when a long-running Codex research, build, or review session is interrupted and the same lineage should continue.

## Canonical resume invocation

Invoke through the `terminal` tool from the intended working directory:

```bash
codex exec resume <SESSION_ID> -m <MODEL_ID> -c model_provider=routera --dangerously-bypass-approvals-and-sandbox --skip-git-repo-check "<targeted follow-up prompt>"
```

For Sol verification, preserve the exact approved model ID, provider, read-only role, candidate pin, and workspace. A resumed session preserves lineage but is not independent verification; a material candidate change requires fresh gates and a new candidate-pinned verifier.

## Important CLI boundary

`codex exec resume` does not accept `-C` as an option. Run the terminal command with the desired working directory, or invoke it from the already pinned workspace. Do not re-run `codex exec --help` when this known invocation is sufficient.

## Follow-up packet

The follow-up prompt should identify the session ID implicitly through the resume command and state: exact remaining scope, current candidate/pin identity, changed paths or research boundary, requested output schema, read-only/effect restrictions, and whether the result is a candidate or verification report. Do not restart the original survey or silently widen scope.
