# Multi-tenant isolation + RBAC audit — Tectonic Agents control-plane

Read-only adversarial audit method for cross-tenant leaks + privilege escalation
in `control-plane/src`. Written from a full pass 2026-07-13. When asked to audit
isolation/RBAC, start here, then re-verify each item against current code (things
get fixed — do not report a finding without re-confirming the line still has it).

## What is CORRECT (do NOT "fix" these into regressions)

- **RLS spine is sound.** `db::tenant_conn` (`db.rs`) begins a txn and pins
  `app.current_tenant` via `set_config('app.current_tenant', $1, true)` — bound
  param, txn-local, never string-interpolated. When the GUC is unset,
  `current_setting(...,true)` → NULL → `tenant_id = NULL` is NULL/false →
  deny-by-default. Correct.
- Every tenant table has `ENABLE` + `FORCE ROW LEVEL SECURITY` + a
  `tenant_isolation` policy with BOTH `USING` and `WITH CHECK` keyed on the GUC
  (0001, 0007, 0010, 0011, 0013). New tables followed the pattern
  (`artifacts`, `credit_wallets`, `credit_ledger`, `server_status_history`).
- Global catalog tables (`model_prices`, `agent_default_models`) are
  intentionally **no-RLS**, `GRANT SELECT` only to `tecton_app`, read read-only
  through `tenant_conn` (fine — reading a global table inside a tenant txn is
  safe). `users`, `sessions`, `memberships` are global by design and hit the
  admin (BYPASSRLS) pool explicitly filtered by `user_id`.
- Secret handlers (`keys`, `connections`, `agents_cfg` put) all gate on
  `resolve_membership` + `require_role(Role::Admin)`; secrets are
  envelope-encrypted with tenant-bound AAD, never returned/logged.
- `metering`/`credits` write THROUGH the RLS pool (never `admin_pool`) with
  defense-in-depth `WHERE tenant_id = $1`.
- Agent-token + session auth correctly use `admin_pool` (tenant unknown pre-auth).
- RBAC ladder math is correct: `Role::can_manage(self,target) = self > target`
  (strictly-below), `invite_team` refuses granting a role at/above the caller,
  last-owner guard blocks removing the final owner.

## The durable BUG to look for first (HIGH) — `manager` is unranked in tenant/role resolution

`identity::resolve_membership` (identity/mod.rs) and the per-module
`resolve_tenant`/`active_tenant` copies all order memberships with:

```sql
ORDER BY (role = 'owner') DESC, (role = 'admin') DESC, created_at DESC
```

The 5-tier ladder is `viewer<speaker<admin<manager<owner`, but this only boosts
`owner` and `admin`. **`manager` (rank 3, ABOVE admin) sorts equal to
viewer/speaker** on both keys → loses to any `admin` membership and is otherwise
ordered only by `created_at`. Impact for a user with memberships in >1 tenant:

- Wrong tenant resolved as "active", and/or the *lower* role returned — a Manager
  in tenant A + Admin in tenant B can silently operate on B with the wrong role.
- Every module derives BOTH the active tenant AND the role gate from this query,
  so it is an isolation-context AND an authorization defect.
- The docstring claiming "highest-privilege membership (owner>admin>member)"
  predates the 5-tier migration (0015) and is now wrong.

**Fix:** rank the full ladder, e.g.
`ORDER BY CASE role WHEN 'owner' THEN 4 WHEN 'manager' THEN 3 WHEN 'admin' THEN 2 WHEN 'speaker' THEN 1 ELSE 0 END DESC, created_at DESC`,
or map to the `Role` enum and sort in Rust. Best: have the console pass an
explicit tenant id (validated against membership) and gate the role against THAT
tenant — the code comments already flag "a real tenant-switcher would pass the
tenant id". This is duplicated in ~8 sites (account, servers, keys, chat,
connections, status, agents_cfg + identity), so consolidate into
`identity::resolve_membership` and call it everywhere.

## Second bug (HIGH) — read vs write handlers resolve DIFFERENT tenants

`account::active_tenant` orders `created_at ASC LIMIT 1` (earliest, role-blind)
while `resolve_membership` orders by role then `created_at DESC` (newest). So for
a multi-tenant user, read handlers (`GET /me/team`, `/me/org`, `/me/account`,
`/me/activity`) can operate on a DIFFERENT tenant than the write handlers
(`POST /me/team`, `PUT /me/org`, `DELETE /me/team/:id`). Not a raw RLS bypass
(both stay RLS-scoped to whatever they resolve) but it breaks the "active tenant"
invariant. **Fix:** one shared resolver for read + write.

## Lower-severity items worth checking

- **Last-owner guard TOCTOU (MEDIUM).** `remove_team` reads owner-count inside
  the tenant txn but without `FOR UPDATE`, so two concurrent deletes of two
  different owners can both pass the `owner_count<=1` guard → zero-owner lockout.
  Fix: `SELECT ... FOR UPDATE` or a DB-level `>=1 owner` constraint/trigger.
- **Legacy `member` default (MEDIUM).** `account::default_member_role()` still
  returns `"member"`; 0015 widened the CHECK to the 5-role set (no `member`), and
  0007's `team_invites` CHECK is `owner|admin|member`. If 0015 hasn't run, invites
  500; post-0015 the `member` default is not a valid value. Fix: default to
  `"viewer"`; add a test asserting the widened CHECK is present.
- **Spoofable client IP in rate-limit key (LOW).** `ClientIp` trusts
  `X-Forwarded-For`/`X-Real-IP`; only an anti-enumeration floor — ensure the edge
  proxy overwrites them.
- **`chat_messages.server_id` no FK / no tenant-consistency (LOW).** RLS blocks
  cross-tenant reads (`WHERE tenant_id=$1 AND server_id=$2`); only cosmetic within
  a tenant.
- **`game_servers.health` CHECK (0007) lacks `'stopping'`** though the status
  module and `server_status_history` include it — a normalized `stopping` written
  back would violate the CHECK. Correctness, not security.

## Method (how to run it fast)

1. `search_files pattern="auth_pool|admin_pool|\.pool|tenant_conn"` across
   `control-plane/src` — every tenant read/write must go through `state.pool` +
   `tenant_conn`; `admin_pool` is legitimate ONLY for pre-auth (sessions/agent
   tokens) and global-table reads (memberships/users/tenants). Flag any
   tenant-table access on `admin_pool`.
2. Grep the tenant-resolution SQL (`ORDER BY (role =`) — confirm the full ladder
   is ranked (the `manager` bug above).
3. For each migration adding a tenant table, confirm ENABLE+FORCE+policy(USING &
   WITH CHECK)+GRANT to `tecton_app`. Global tables: confirm no-RLS + SELECT-only.
4. For privileged mutations, confirm `require_role(...)` is called and the min
   role matches the sensitivity (secret writes → Admin+).
5. Confirm read handlers and write handlers resolve the SAME tenant (bug #2).
6. Report CRITICAL/HIGH/MEDIUM/LOW with `file:line` + concrete fix; do not edit
   files on a read-only audit.
