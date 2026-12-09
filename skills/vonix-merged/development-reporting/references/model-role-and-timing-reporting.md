# Model-role and timing reporting

Use this reference when an owner asks who did what or how long coding took in a delegated build.

## Phase boundaries

Report these separately:

1. Orchestrator: classification, evidence, pin, brief, parent gates, acceptance, and effect authority.
2. Candidate worker: investigation and implementation in the bounded workspace.
3. Build/package: compilation, tests, archive creation, and hashing.
4. Independent verifier: fresh read-only checks against the exact candidate.
5. External effects: deployment, restart, publication, or messaging.

A worker result, process exit, build success, or source presence is not acceptance or deployment evidence.

## Duration method

Prefer workflow fields named:

- `diagnosis_confirmed_at_utc`
- `implementation_complete_at_utc`
- `build_started_at_utc`
- `build_finished_at_utc`
- `verification_finished_at_utc`

When compilation is excluded, compute only diagnosis-confirmed → implementation-complete. If those fields are missing, state that no formal stopwatch was captured. A reconstruction may use a diagnostic worker-log milestone and final source/artifact mtimes, but must be labelled an estimate and must show both boundary timestamps.

Do not use process uptime, spinner/PTY output, transport completion, or build-report timestamps as a proxy for implementation time. If a later pass only bumps metadata/versioning and rebuilds an existing implementation, report it as a follow-up and say the behavior was not reimplemented.

## Live model and role answers

1. Read the current launch manifest/argv and runtime initialization or result metadata for each relevant session; use configuration only as a declared default, not proof of the worker that ran.
2. Report the conversation/coordinator, implementing workers and independent verifier separately. Identify provider, exact selected model, role and current phase without credential values.
3. Label reasoning as **requested** unless runtime/provider evidence proves it was honored. A launcher flag does not attest to hidden reasoning execution or provider limits.
4. Distinguish verifier-route capability from candidate verification. A successful read/hash probe establishes that the route can execute tools; it does not mean the product has been reviewed.
5. Label halted or superseded sessions as historical and name the current successor. Reconcile process state, recent tool activity and final-result evidence before saying a worker is still running or has finished.
