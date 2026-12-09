# Stateful dashboard / external-system review checklist

Use this reference when a feature exposes the same resource through a public authenticated site, an admin dashboard, and an external system (Discord, payment provider, queue, or provider API), while mirroring state into a local database.

## Contract matrix

Create one row per client operation:

| Operation | Public path | Admin path | Principal | Permission | Ownership predicate | Success DTO | Failure DTO | External effect | Durable writes |
|---|---|---|---|---|---|---|---|---|---|

Read the application mount order and the proxy rewrite. Verify both the internal `/api/...` path and the public path. Check route collisions by looking for earlier wildcard/parameter routes and broad router middleware.

## Identity and ownership trace

Follow the value from authenticated context to the resource query:

```text
cookie/JWT/PAT → req.user.id → account link → external identity → resource owner
```

Audit list, detail, create, send, close, reopen, sync, and transcript independently. Do not treat a UI filter or a request-body owner ID as authorization. A router-side `owned(resource)` check followed by a service function that reloads by public resource number creates a TOCTOU boundary; state-changing helpers should receive an ownership predicate or run the authorization and mutation atomically.

Consider:

- unlink/relink during an in-flight request;
- a link changing from external identity A to B;
- the same external identity being re-linked after account transfer;
- banned/deleted users and stale JWTs;
- admin PAT scope intersection versus browser role permissions.

## External effect and ledger ordering

Classify each side effect:

- `durable-before-external`: pending row is created, then provider call runs;
- `external-before-durable`: provider accepts first, then local ledger is updated;
- `transactional`: only when the provider and database truly share a transaction, which is rare.

For `durable-before-external`, verify failed delivery transitions the pending row to a retryable/terminal state. For `external-before-durable`, verify the retry path can reconcile the accepted external object instead of sending again. A unique provider/message ID deduplicates inbound imports, but it does not make an outbound call idempotent when the response or ledger update is lost. Test the write-ahead record against process death **after the upstream accepts the call**: reopen the same store, show an operator-visible unknown outcome, and refuse automatic replay. Test a failed intent fsync as a no-call path. For JSONL, simulate a torn final line followed by a new intent and a second restart; skipping the fragment on read without truncating/fsyncing it or failing closed corrupts the next appended row. Preserve fully terminated malformed rows as hard failures. Test approval-ID continuity and concurrent writers against the actual deployment topology, not only a single in-process lock.

Sweep for:

- pending row insertion failures;
- provider success followed by `UPDATE`/commit failure;
- provider failure followed by failed status persistence;
- listener/import and explicit sync races;
- bot-originated messages being imported twice;
- attachment-only messages and messages with no content;
- a visible error that encourages the user to retry an ambiguous operation.

## Lifecycle race worksheet

For every transition, write the interleaving:

```text
A: read status=open
B: read status=open
A: external work
B: external work
A: UPDATE status=closed
B: UPDATE status=closed
```

Repeat for close versus claim, close versus send, reopen versus reopen, and reopen versus pending channel deletion. Flag unconditional updates such as `UPDATE ... WHERE resource_id = ?` after a separate status check. Look for:

- close returning success before channel deletion completes;
- duplicate DMs, notices, transcript logs, or deletion timers;
- two reopened external channels with the last ID winning and the first orphaned;
- claim/send writing an open status after close;
- transcript path or closed metadata surviving reopen;
- external resource creation succeeding while local persistence fails.

Evidence of a safe transition is a conditional update (`WHERE status = 'open'`), a transaction/lock that covers the state decision, or an explicit reconciliation state with operator-visible recovery.

## Adapter and migration portability

Inspect the default database configuration, not only the production database. Compare new SQL to every adapter:

- PostgreSQL casts such as `COUNT(*)::int` and `created_at::timestamp`;
- `NOW()`, `INTERVAL`, `ILIKE`, boolean literals, and date functions;
- `RETURNING` support and whether the adapter's `get` method consumes it;
- `BIGSERIAL`/identity types and foreign-key enforcement;
- conflict targets and nullable unique keys;
- migration ordering, `IF NOT EXISTS`, and the behavior when a pre-existing table has the wrong shape.

A minimal isolated probe is useful and safe, for example Python's stdlib SQLite connection can confirm whether a query containing `::int` parses without touching an application database. Record a failed native-driver probe as an environment limitation, not as proof that the SQL is invalid on that adapter.

## Frontend async and fail-honest checks

For React/Svelte detail panes:

- select A, then B before A resolves; confirm A cannot overwrite B;
- log out and log in as another user without a full reload; clear selected resource, detail, errors, and loaded-user markers before loading the new account;
- complete a mutation, then make the refresh fail; do not present the successful mutation as failed or invite an unsafe retry;
- disable controls while the authoritative operation is pending, but do not rely on that alone for server race safety;
- normalize backend error codes into user-facing copy rather than displaying raw provider/database strings.

Builds and type checks cannot prove these state transitions. Use request-generation tokens, abort signals, or current-selection guards, and make success/error state reflect the actual operation whose outcome is known.

## Permission and route matrix

Separate at least:

- `read`: list/detail/transcript;
- `sync/import`: reads external history and writes the mirror;
- `send`: outbound message only;
- `configure`: panel/configuration and destructive lifecycle actions;
- `close/reopen`: explicit lifecycle scopes when the platform supports them.

Check both server gates and UI affordances. A UI-disabled button is not authorization; a broad router gate is not least privilege. Confirm PATs cannot reach ungated success routes, and read-only operators are not denied necessary synchronization without an intentional reason.

## Reporting

For each finding record severity, exact source lines, preconditions, impact, and a minimal reproduction/interleaving. Keep these categories separate:

- confirmed source defect;
- conditional risk requiring a deployment/configuration precondition;
- unsupported adapter/environment;
- missing live verification.

Do not mark deployment-ready from a green build, a worker's confidence, or a rolled-back migration alone.