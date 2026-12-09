# Sub-orchestrator candidate pattern

Reusable pattern for a bounded delegated workflow that resembles a new role but
must not widen a locked runtime roster.

## Discovery and seam decision

1. Read the authoritative role roster, runtime manifest, config, cron policy,
   trust gate, and current durable-job precedent.
2. If the roster is exact and no explicit profile/config seam exists, do not add
   a role entry or invent activation. Treat the child as a candidate-only
   workflow instance owned by the existing Orchestrator.
3. Copy only the minimum source/docs needed for provenance into a disjoint
   candidate workspace. Never modify the canonical checkout while building the
   packet.

## Required contract

Define all of these explicitly:

- parent role and bounded scope;
- allowed read-only tools and candidate path jail;
- disabled network/provider/effect tools for offline tests;
- `effect_authority: none` and `effects: []`;
- child-creation/delegation-depth limit;
- durable states: `queued`, `running`, `succeeded`, `failed`, `blocked`;
- bounded attempts and retry delay;
- exact per-attempt fencing token required for completion;
- terminal blocked behavior for missing/ambiguous evidence;
- typed handoff/report schemas, with no acceptance or promotion status.

Existing production queue code is behavioral precedent only. Do not repurpose an
unrelated queue or claim a production adapter exists.

## Deterministic test matrix

Run focused offline tests for:

1. exact roster preservation and platform-role exclusion;
2. candidate-only status and empty-effects invariant;
3. allowlisted tool calls and candidate-root path jail;
4. forbidden effect and secret-shaped-content rejection;
5. claim, retry, attempt increment, and bounded backoff;
6. stale fencing token rejection;
7. retry exhaustion and terminal failure;
8. blocked state is not automatically retried;
9. handoff target/status/evidence validation;
10. report required fields, candidate paths, hashes, and effect authority;
11. absence of network/subprocess integrations in the candidate implementation.

Record exact commands and real results in the candidate report. Include changed
paths, candidate hashes, residual product work, next action, and any mismatch
between the owner-stated pin digest and observed pin-file digest. The worker
never self-accepts; parent or independent verifier decides next state.
