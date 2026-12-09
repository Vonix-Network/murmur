# Native Metering Server Verification

Use this reference when implementing or reviewing Tecton provider-call metering.

## Required money path

The server path is `reserve -> provider call -> checkpoint` on success, or `reserve -> cancel` on failure. Every mutation must run through `db::tenant_conn` with the tenant derived from `AuthedTenant`; the admin pool may discover tenant IDs for the orphan reaper, but must never mutate wallet, reservation, action, ledger, or usage rows.

All money-path transactions lock in the same order: wallet first, then reservation, then action. This prevents reserve/checkpoint/cancel deadlocks.

## Invariants to prove

- Reserve debits a conservative upper bound before the provider call.
- Reusing the same request ID and identical payload replays without another debit.
- Reusing a request ID with different fields returns an idempotency conflict.
- A finalized request ID cannot be replayed as active/admitted.
- Checkpoint charges one cumulative action, not one charge per provider attempt.
- The unused reservation is refunded exactly once.
- Checkpoint refuses insufficient balance when actual usage exceeds the reservation.
- Cancel refunds an untouched reservation once, marks the reservation cancelled, and marks the action cancelled only when no sibling reservation remains active.
- Reaper refunds stale active reservations once and cancels the associated action only after all sibling reservations are inactive.
- `usage_events` partial-index upserts must use `ON CONFLICT (tenant_id, action_id) WHERE action_id IS NOT NULL`.
- Every wallet mutation's `balance_after` must equal the wallet value committed by that transaction.

## Arithmetic pitfall

Never use `checked_sub(...).unwrap_or(0)` as a non-negative clamp. A valid subtraction can return a negative value, and subtracting that negative value from the wallet mints credits. Use an explicit clamp:

```rust
let released = reserved
    .checked_sub(additional)
    .map_or(0, |value| value.max(0));
let extra_debit = additional
    .checked_sub(reserved)
    .map_or(0, |value| value.max(0));
```

Use checked additions for cumulative tokens, cached-token aggregation, wallet balances, and action credits. Treat action-credit regression as an internal failure and roll back.

## Verification sequence

1. Parse migrations offline with `pglast`.
2. Run `cargo check --tests` and `cargo test`.
3. Run tenant-runtime `python3 -m pytest -q` when runtime integration is in scope.
4. Run the ignored loopback-Postgres proof through the production role split, never by fabricating a result.
5. Include separate live cases for oversubscription, cumulative settlement, cancel replay, and stale reaping.
6. Assert wallet, ledger, reservation, action, and usage rows after each case; clean fixtures even after failures.
7. Build the debug binary before `scripts/restage-control-plane.sh`, because the script copies `target/debug`, not `target/release`.
8. Verify systemd readiness, migration ledger, unauthenticated `401`, and authenticated route behavior after restart.

The existing live proof runner is `scripts/test-native-metering-live.sh`. Keep test tenants uniquely prefixed and delete only those prefixes during cleanup.

## Runtime activation proof

The server-side HTTP routes and a tested middleware source file are insufficient evidence that production billing is active. Verify the deployed runtime artifact and process together:

1. Confirm provisioning copies a real plugin package containing `plugin.yaml` and `__init__.py` (not only a standalone source file).
2. Confirm the manifest is discoverable by the installed Hermes version and the tenant `config.yaml` enables the exact plugin key.
3. Inspect the production `ExecStart`/container command; test the gateway process, not a separate bot harness or direct module import.
4. Assert Hermes' plugin registry contains `llm_execution` before making a provider call.
5. Exercise reserve failure, provider failure, checkpoint failure, and cancel replay through the same process; assert no provider call occurs on reserve failure and no unbilled response escapes on checkpoint failure.

A direct unit test of `llm_execution_middleware()` proves only callback logic. A real metering readiness claim requires callback registration plus endpoint traffic from the deployed gateway.
