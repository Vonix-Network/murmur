# Grok headless tool-loop recovery

Use this reference when a substantive Grok Build CLI run emits a planning sentence but does not execute tools, exits before its report, or stalls in an interactive surface.

## Proven bounded invocation

First prove the route in a disposable directory with a tiny file-writing task. For substantive non-sensitive work, preserve the exact model/route and use the CLI's headless single-prompt mode with a fresh leader, plan mode disabled, and terminal-screen mode disabled. A PTY is required for the tool loop when the CLI is run through a tracked background process.

```text
grok --no-leader --no-plan --no-alt-screen --single "$PROMPT" \\
  --model grok-routera-46 --cwd /absolute/workspace \\
  --max-turns 100 --no-subagents --disable-web-search \\
  --always-approve --output-format plain
```

Use a secret-free durable log outside the repository. Keep the worker candidate-only and preserve the original pin/brief.

## Recovery sequence

1. A route-only sentinel returning complete output proves transport only.
2. If the implementation command exits after planning with no tool execution/report, do not accept the partial transport. Check changed paths and durable log.
3. Retry once with `--no-leader --no-plan --no-alt-screen` and PTY delivery. Do not overlap writers.
4. If that run stalls after partial edits, stop the stale process, preserve the partial candidate, and resume the exact lineage only if the session ID, workspace, scope, and route remain verifiable.
5. If the exact lineage is unavailable or repeatedly stalls, record the provider/transport blocker, create a successor pin for any parent integration, use only the authorized same-contract fallback, and rerun fresh parent gates plus an independent verifier. Never treat a startup sentence, clean exit, PID, or unchanged report as completion.

## Evidence

Record the actual CLI model/route probe, invocation flags, PTY/background process identity, durable worker log, changed-path reconciliation, candidate pin, and the fallback/lineage decision. This reference is a recovery method, not permission to lower risk or bypass independent verification.
