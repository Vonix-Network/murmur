# Tenant Lifecycle and Billing-RBAC Review Notes

Use this reference when auditing a multi-tenant control plane after an initial authentication/RBAC hardening pass.

## Core lesson

A correct canonical session extractor and `resolve_membership` do not protect handlers that retain local tenant-resolution SQL. Search the full route tree for duplicated resolvers and compare each one to the canonical contract.

## Resolver checklist

Search for:

```text
SELECT tenant_id FROM memberships
FROM memberships
ORDER BY CASE role
resolve_tenant|active_tenant|resolve_membership
```

For each resolver verify:

- user identity is bound to the membership lookup;
- the complete role ladder is ranked consistently;
- the query joins `tenants`;
- suspended, closed, and other inactive statuses are excluded at the authorization boundary;
- both read and mutation callers use the same resolver.

A stale resolver may expose suspended-tenant data. If it feeds seed-on-read, billing, wallet, token, configuration, or other writes, classify it as an authorization/lifecycle bypass rather than merely stale data. Do not overclaim cross-tenant leakage when the resulting tenant transaction is still protected by RLS; distinguish lifecycle bypass, wrong-tenant selection, and true cross-tenant access.

## Billing and capability mutations

A valid human session proves identity, not role authority. Search separately for:

```text
set_auto_topup|post_payg|billing/checkout|create_agent_token
require_role|Role::Manager|Role::Admin
```

Compare every mutation to the documented role contract. Treat wallet auto-top-up, PAYG/overage toggles, checkout creation, credential minting, scope assignment, trust changes, provider-key writes, and server actions as authorization-sensitive. Verify both denial and allowed happy paths: denial tests can return before the SQL statement and hide schema or insert failures.

## Evidence pattern

Report the canonical resolver and duplicated stale resolvers with exact path/line references, then enumerate the affected routes. Add integration scenarios for:

1. suspended-only membership;
2. active and suspended memberships with different role ranks;
3. viewer/speaker attempts against billing mutations;
4. manager/owner allowed billing mutation;
5. happy-path mutation reaching the database.
