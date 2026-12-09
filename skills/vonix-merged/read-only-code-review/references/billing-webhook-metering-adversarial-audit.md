# Billing, Webhook, and Metering Adversarial Audit

Use this reference when a review covers Stripe-like signed events, tenant billing state, credit wallets, reservations, or native runtime metering.

## Review Order

1. Inventory routes, migrations, startup wiring, runtime plugins, and focused tests before judging a function in isolation.
2. Build a trust-path matrix for each boundary:
   - principal source
   - tenant source
   - price/tier/entitlement source
   - mutation pool/role and RLS policy
   - replay/idempotency key and transaction boundary
   - production entrypoint and fallback constructor
3. Trace the complete external-event lifecycle: signature verification, parsing, tenant/customer binding, price resolution, claim, state mutation, acknowledgement, and retry.
4. Trace the complete meter lifecycle: reserve, provider call, checkpoint, cancel, settlement, refund, stale reaper, and concurrent wallet mutation.
5. Run tests with valid framework syntax and record exact counts. Separate pure/unit evidence from live Postgres/Stripe/runtime evidence.

## Stripe/Webhook Invariants

- A signed event is not successfully processed until its authoritative state mutation commits.
- Never insert an event into a permanent deduplication ledger before binding/applying state unless the ledger has explicit pending/failed state and replay logic.
- An event with no tenant/customer binding must remain retryable or be quarantined for replay. Do not acknowledge it as handled.
- Checkout claim consumption and customer binding must be atomic with the event-processing state, or a later retry must be able to repeat the binding safely.
- Different event IDs can still represent stale state. Deduplication is not ordering. Persist and compare a monotonic Stripe event/object version, timestamp, period end, or equivalent before overwriting subscription state.
- Unknown price IDs must fail closed to no entitlement/quarantine, never to a paid fallback tier. Treat this as a billing-integrity issue even when the code comment says “starter floor.”
- Cross-check code claims about global/admin tables against the actual transaction pool and grants. A tenant transaction inserting a global ledger row is a concrete deployment risk only after the complete migration/bootstrap grant chain is inspected.

## Wallet and Metering Invariants

- The wallet row must be locked at the serialization point for debit/reservation; balance mutation, ledger row, reservation/action state, and idempotency record should commit atomically where possible.
- Idempotency must bind the complete request identity, not only a request ID. Reusing a key with a changed action/model/mode/estimate must conflict.
- Provider failure must release or cancel the reservation; checkpoint failure after provider success must withhold the provider response and trigger durable reconciliation.
- Settlement must use authoritative provider usage and the action/model snapshot, enforce nonnegative/bounded token values, and avoid charging the same action twice across retries.
- Inspect legacy exported settlement helpers as well as the new reservation route. An apparently unused helper can still become reachable through a runtime fallback or future caller and may violate the same invariants.
- Check reaper behavior for per-row locking, stale cutoff, refund/release accounting, and action status transitions. Confirm it cannot double-release a reservation concurrently with cancel/checkpoint.

## Runtime Reachability

Presence of a plugin callback is insufficient. Prove all of:

- plugin declaration and discovery
- per-tenant installation
- enabled configuration
- service/systemd entrypoint and `HERMES_HOME`
- middleware registration and actual provider-call wrapper
- all streaming/non-streaming/provider modes
- token scope authorization for reserve/checkpoint/cancel
- response-shape compatibility for synthetic denials
- actual settlement/usage propagation in the production transport

If a runtime parses usage and then discards it, report the missing accounting edge only when the production path lacks an independent authoritative checkpoint/settlement path.

## Verification Pattern

For Rust repositories, prefer valid Cargo filters separately, then run the complete library suite when feasible:

```text
cargo test --lib billing:: --quiet
cargo test --lib metering:: --quiet
cargo test --lib --quiet
```

For Python tenant-runtime paths, run the focused metering/plugin/turn tests together. Record warnings separately from failures. Do not claim live RLS, Stripe delivery ordering, or deployed middleware reachability from unit tests alone.

## Finding Discipline

Report only verified CRITICAL/HIGH defects when the task requests that threshold. Each finding should contain:

- exact file and line references
- concrete failure/replay/concurrency scenario
- impact classification: cross-tenant security, over-grant/undercharge, durable billing loss, availability, or consistency
- remediation direction

Keep residual live-evidence blockers separate from verified source defects. Do not elevate stale comments, migration prose, or unexercised speculative paths without proving reachability.

## Session-Learned Pitfalls

- A webhook implementation may have been partially hardened: subscription claim+apply can be atomic while checkout claim+binding remains non-atomic. Audit each event path independently.
- A handler may intentionally acknowledge unbound events after logging a warning. That is durable event loss, not harmless defensive behavior.
- A source-level `stripe_events` grant concern requires checking all migrations and bootstrap scripts; default privileges can change the conclusion.
- Unit tests can be green while live RLS grants, Stripe ordering, and systemd/plugin installation remain unproven.
- Do not treat a prior invalid multi-filter Cargo command as a test failure. Run filters separately and then the complete suite.
