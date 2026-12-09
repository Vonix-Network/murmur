# Hybrid concurrent delegation

Use this pattern when the owner asks for fastest safe completion, a Codex lane is occupied, or multiple Codex workers cannot be dispatched.

## Lane design

1. Freeze a canonical session pin with risk, scope, data class, allowed/forbidden paths, effect authority, verifier, and failure policy.
2. Assign disjoint correctness-sensitive implementation to Routera Codex/Luna.
3. Assign Hermes native subagents only disjoint non-sensitive work: read-only audits, test design, source inventory, evidence normalization, or bounded planning.
4. Reserve Routera Codex/Sol or Routera Claude/Opus for a separate read-only verification execution. Native `delegate_task` is never an independent verifier.
5. Keep deployment, publication, messaging, credentials, restart, migration, and other effects outside every candidate lane.

## Dispatch hygiene

- Create every result directory before a command redirects output to it. Otherwise the shell can exit before Codex starts; classify that as dispatch/setup failure, not candidate evidence.
- Give each worker an explicit workspace, pin path/digest, write scope, output path, candidate-only boundary, and failure protocol.
- Use one bounded background process per long lane with `notify_on_complete`. Do not poll progress or launch indefinite retry loops. Intervene only on a reported failure, missing durable report, scope mismatch, or stale pin.
- Keep heavy concurrency within the configured limit and never share a mutable candidate workspace between workers.

## Result contract

Require a durable report containing:

- status: `candidate_complete`, `blocked`, `needs_escalation`, or `failed`;
- exact pin ID and candidate identity;
- changed paths and side effects;
- commands/probes, target, and fresh outcomes;
- artifact paths and hashes;
- unresolved blockers and next action.

A worker summary, transcript, confidence statement, or exit code is not acceptance evidence. Parent Hermes must read back the candidate and rerun required deterministic gates.

## Hash and pin discipline

The canonical pin digest is computed from canonical JSON with the top-level `pin_digest` omitted, sorted object keys, compact separators, UTF-8 encoding, and preserved list order. The canonical digest is not the raw file SHA-256. If the pin changes materially, issue a successor pin and invalidate downstream evidence.

## Learning boundary

Native Hermes subagents can improve orchestration learning because their decomposition, failure analysis, and reusable workflow observations return to the parent context. Codex CLI output remains implementation evidence, not durable memory by default. Save stable user preferences as memory and reusable procedures as skills; do not promote one-off narratives or unresolved failures into doctrine.

## Failure classes

- **Dispatch failure:** result path/directory missing, command not started, or setup error before model execution. Fix setup and rerun; do not classify the candidate from it.
- **Candidate failure:** model ran and a build/test/gate failed. Preserve the exact failure and repair or escalate.
- **Verification incomplete:** verifier timed out, reconnected indefinitely, lacked a terminal verdict, or could not inspect the exact pin. Acceptance remains blocked.
- **Effect blocker:** candidate and verification may pass, but deployment/publication/restart still requires separate named owner authority and effect-specific read-back.
