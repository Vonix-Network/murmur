# Claude Code via Routera: continuation and completion

Use this reference for substantive Claude Code work through the configured `routera_claude` route.

## Route setup

1. Use the protected mode-0600 env-file path configured for the host. Source it in the invoking shell; never print, copy, or persist secret values.
2. Invoke the real Claude Code CLI, not a role-play or unrelated provider route.
3. Pin the exact model ID, candidate/workspace, allowed effects, durable output path, and external timeout.
4. Record route metadata only: client, provider alias, endpoint family, API mode, model, output path, and usage source.
5. A first-party `claude auth status` result describes first-party auth and is not by itself evidence about the Routera route.

## Long-work rule

Do not use `--max-turns` for a substantive multi-file review/build. It can terminate the worker before it finishes inspection, editing, synthesis, and its final report. Use an explicit continue-to-completion brief and an external timeout/watchdog instead. A one-turn limit is suitable only for a tiny route probe.

## Continuation

If a worker stops or times out:

1. Inspect process state, session ID, candidate/worktree, artifacts, and logs.
2. Resume the exact session only when the session ID is available and the candidate scope is unchanged.
3. If the session is unavailable, create a fresh successor run against the exact current candidate and record that lineage changed. Do not claim it was a same-session continuation.
4. Require a durable structured result. Exit 0, a PID, a progress sentence, an empty result, or unchanged/partial output is not completion.
5. After every material candidate change, regenerate the candidate manifest and rerun parent gates before independent verification.

## Candidate contract

The worker may edit only the isolated candidate root. It must not commit, push, publish, deploy, restart services, message, alter credentials, or claim acceptance. If it cannot finish the complete bounded scope, it must write a durable `blocked` report naming exact unreviewed paths and unresolved gates.