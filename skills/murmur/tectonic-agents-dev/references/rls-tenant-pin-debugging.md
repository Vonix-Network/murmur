# RLS Tenant-Pin Debugging Pattern (2026-07-17)

## The Bug Class

When a handler queries a FORCE-RLS table (e.g., `invoices`, `credit_ledger`, `audit_log`) without first pinning `app.current_tenant` via `db::tenant_conn`, PostgreSQL's RLS policy evaluates `current_setting('app.current_tenant', true)::uuid`. If the GUC is unset or empty, the cast fails with:

```
invalid input syntax for type uuid: ""
```

The handler returns 500, but the error message is misleading — it looks like a bad input parameter, when the real issue is the missing RLS tenant pin.

## Root Cause

Tecton's multi-tenant isolation uses Postgres RLS with FORCE ROW LEVEL SECURITY. Every tenant-scoped table has a policy like:

```sql
CREATE POLICY tenant_isolation ON invoices
  FOR ALL TO tecton_app
  USING (tenant_id = current_setting('app.current_tenant', true)::uuid);
```

The `current_setting('app.current_tenant', true)` call returns the GUC value, or empty string if unset. The `::uuid` cast then fails on empty string.

## The Correct Pattern

**Always use `db::tenant_conn(pool, tenant_id)` before querying FORCE-RLS tables.** This function:

1. Opens a transaction on the `tecton_app` pool
2. Sets `app.current_tenant` to the tenant_id via `SET LOCAL`
3. Returns a transaction handle that implements `PgConnection`
4. Ensures the GUC is pinned for the duration of the query

Example from the billing fix:

```rust
async fn read_invoices(
    pool: &sqlx::PgPool,
    tenant_id: Uuid,
) -> Result<Vec<Invoice>, BillingConsoleError> {
    let mut tx = db::tenant_conn(pool, tenant_id).await?;
    let rows: Vec<(...)> = sqlx::query_as(
        "SELECT ... FROM invoices WHERE tenant_id = $1 ORDER BY issued_at DESC"
    )
    .bind(tenant_id)
    .fetch_all(&mut *tx)  // Use &mut *tx, NOT pool
    .await?;
    tx.rollback().await.ok();  // Read-only, so rollback is fine
    Ok(rows.into_iter().map(...).collect())
}
```

## Debugging Checklist

When you see `invalid input syntax for type uuid: ""` on a tenant-scoped query:

1. **Check the handler**: Is it using `db::tenant_conn(pool, tenant_id)` before the query?
2. **Check the query**: Is it `.fetch_all(pool)` instead of `.fetch_all(&mut *tx)`?
3. **Check the table**: Does the table have FORCE RLS + a policy that casts `current_setting('app.current_tenant')`?
4. **Check the error handler**: Does it log the actual error before returning 500? (Add `tracing::error!(error = %e, "...")` to the `IntoResponse` impl.)

## Defense-in-Depth

The billing fix also added:

- **Extractor validation**: `AuthedUser` rejects nil/empty UUIDs with 401 (not 500)
- **Resolver guard**: `resolve_tenant` checks `user_id.is_nil()` before binding to SQL
- **Error logging**: `BillingConsoleError::Db` logs the actual error before returning 500

These ensure that bad input fails closed at the boundary, never reaching the DB layer.

## Affected Tables (as of 2026-07-17)

FORCE-RLS tables that require `db::tenant_conn`:

- `invoices`
- `credit_ledger`
- `audit_log`
- `servers`
- `connections`
- `ssh_targets`
- `custom_providers`
- `agent_configs`
- `kb_promotion_queue`

Any new tenant-scoped table with FORCE RLS + a `current_setting('app.current_tenant')` policy needs the same pattern.

## Verification

After fixing, verify with:

```bash
# Check the service logs for the error
journalctl -u tecton-control-plane --since "1 minute ago" --no-pager | grep -iE "billing|error|uuid"

# Hit the endpoint with a valid session
curl -s https://agents.vonix.network/api/me/billing -H "Cookie: session=<valid>"

# Should return 200 with JSON, not 500
```

## Related

- `references/rbac-rls-isolation-audit.md` — full RLS/RBAC audit method
- `references/adding-control-plane-module.md` — how to add a new tenant-scoped module with correct RLS+GRANT
- The "Extractor validation: fail closed on nil/empty UUIDs" bullet in the main SKILL.md
