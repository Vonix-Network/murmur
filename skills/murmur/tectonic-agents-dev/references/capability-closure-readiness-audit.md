# Capability-Closure Readiness Audit

Use this reference for Tecton launch/readiness reviews where the repository contains substantial code, tests, mocks, or status prose but live behavior is uncertain.

## Core rule

A feature is ready only when its full chain is closed:

`UI caller -> client helper -> registered route -> handler -> real effector -> deployment process -> persistence/observability`

Source presence, a green unit test, a mock response, or a readiness document is not proof of the complete chain.

Classify each surface:

- **REAL:** the production caller reaches the deployed effect and the result is persisted or observable.
- **HONEST-STUB:** the route exists but explicitly returns `503`, an empty result, or clearly labeled “coming soon” behavior.
- **UNREACHABLE:** a module/helper exists but is not mounted, has no production caller, has an incompatible deployment protocol, or has no consumer/writer.
- **DANGEROUS SILENT SUCCESS:** a route returns success or synthetic data while the real effect is absent. Rank this above an honest stub.

## Procedure

1. Read `dashboard/src/lib/api.ts` and enumerate every non-auth method and its HTTP path, verb, request body, and response shape.
2. Search `dashboard/src/app` for actual callers of each method. Mark helpers with no component caller as orphaned.
3. Search `control-plane/src` for every `.route(` and every module `pub fn routes()`. Verify both module registration in `lib.rs` and router merging/imports in `main.rs`.
4. Compare client DTOs to Rust request/response structs and SQL `SELECT`/`RETURNING` lists. Look for omitted fields, wrong verbs, wrong paths, and fields accepted by the client but ignored by the backend.
5. Read handlers, not only docstrings. Record whether the handler performs a real external call, returns `503`, returns an empty list, or fabricates a successful-looking result.
6. Trace each effector through its deployment shape. Explicitly compare expected protocols: an HTTP caller cannot reach a stdio-only service without an adapter; a declared systemd unit is not proof that the unit is installed or enabled.
7. For status/history, artifacts, queues, and schedulers, locate the actual background writer/consumer. A table, parser, route, or queue-drain function without a production scheduler/adapter is not live.
8. For tenant/shared-learning paths, inspect the promotion boundary for both privacy and reachability. Pure scrub tests prove the gate only; they do not prove fetching, queue claims, database writes, or curator identity wiring.
9. Run read-only readiness commands and preserve exit semantics. Treat `0` as local checks only when the tool says so; distinguish `1` local failure from `2` external evidence blockers. Do not upgrade `BLOCKED` output into a green claim.
10. Reconcile status documents against current source and command output. When records disagree, report the contradiction and prefer current executable code plus fresh verification.

## High-yield searches

```text
api.ts: every request path and helper
app/: actual helper callers
control-plane/src: \.route\(|pub fn routes\(|\.merge\(
artifacts/status/researcher: fetch_live|insert_sample|drain_queue|promote_candidate|tokio::spawn|interval\(
production wiring: systemd ExecStart, HTTP vs stdio, env adapter constructors
success claims: ok: true|command sent|server reachable|completed|PASS|GREEN
```

## Evidence traps

- `useMock()` success paths can conceal live `503` behavior.
- A route that returns `200` with synthetic console lines or an empty crash list is not equivalent to a connected panel or incident pipeline.
- A signed-link helper is not artifact delivery until a route issues/validates it and a storage reader serves the object.
- A status-history route is not live status until a sampler calls the panel and inserts samples.
- A queue drain and privacy gate are not a Researcher deployment until a fetch adapter, queue store, scheduler, and curator write identity exist.
- A strict health script may intentionally report optional feature locks as blockers while returning `PASS`; report both the exit code and blocker list.
- A readiness document can be stale or contradictory. Never quote its green totals without rerunning the relevant commands.

## Report shape

Lead with severity-ordered findings. Each finding should include:

- exact path and line references;
- the missing chain link or misleading behavior;
- user/operator impact;
- the smallest corrective direction;
- whether the issue is REAL, HONEST-STUB, UNREACHABLE, or DANGEROUS SILENT SUCCESS.

End with commands run, exit codes, tests not run, and residual external blockers. Never print credential values.
