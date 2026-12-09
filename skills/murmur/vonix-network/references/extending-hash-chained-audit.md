# Extending the hash-chained admin audit log

Venary's `admin_audit_log` is hash-chained: every row carries `prev_hash`
and `hash = sha256(prev_hash || canonicalize(row))`. The chain is
verified via `GET /api/admin/audit/verify` (calls `getAuditChainOk()` in
`server/services/audit.js`).

When you add a new column to `admin_audit_log` (e.g. mig
024 added `actor_token_id`), there is a fork in the road and **the
wrong choice silently breaks every audit row written before the
migration**.

## The two strategies

### A) Chain the new column

Add the column to `canonicalize()`'s key list:

```js
const keys = ['actor_id', 'actor_token_id', 'action', /* ... */];
```

- ✅ The new field is tamper-evident — an attacker with DB write access
  can't swap its value without breaking the next row's hash.
- ❌ **Every pre-migration row now fails verification.** Their original
  hashes were computed without the key. Re-canonicalizing them with the
  key included produces a different hash, so `getAuditChainOk()` returns
  `{ok: false, brokenAt: <first old row>}`. The chain is broken at
  the migration boundary, retroactively.

### B) Carry but don't chain (preferred for ride-along attribution)

Insert the column into the row, but DON'T add it to `canonicalize()`.

- ✅ Old rows continue to verify cleanly. New rows do too. Migration is
  fully backward-compatible.
- ✅ Per-user attribution (`actor_id`) is still chained, so the most
  important attribution remains tamper-evident.
- ❌ The new field is NOT in the hash. An attacker with DB write access
  could swap it without breaking the chain.

## When to use which

- Use **(B) carry but don't chain** when the column is *additional*
  attribution / context (token id, geo, session id) and `actor_id` is
  already chained. The user-level attribution is what matters; the
  sub-attribution is a UX win, not a security boundary.
- Use **(A) chain** only when:
  1. The column is the PRIMARY attribution and `actor_id` would lose
     meaning without it, AND
  2. You are willing to truncate the chain at the migration boundary
     (mark all pre-migration rows as "legacy, not chain-verified" and
     start a new chain) — `getAuditChainOk()` already skips rows with
     `hash IS NULL`, so the pattern is: copy old hashes to a frozen
     archive table, NULL them in `admin_audit_log`, then add the
     column to canonicalize.

## Worked example (mig 024, Phase 3 of ADMIN_API_KEYS_PLAN)

We added `actor_token_id` for PAT attribution. Choice: **B**.

```js
// services/audit.js — actor_token_id is intentionally NOT in this list
const keys = ['actor_id', 'action', 'target_type', 'target_id',
              'before_json', 'after_json', 'ip', 'user_agent',
              'impersonator_id', 'created_at'];
```

But the column IS written to every new row:

```js
const actor_token_id = req?.apiKey?.id || null;
// ... INSERT ... (actor_id, actor_username, actor_token_id, ...)
```

And exposed via the audit list endpoint (with a join on `admin_api_keys`
for the display name) so the SPA can render `Doc6221 via hermes-agent`.

**Verified** post-migration: chain still verifies cleanly across all rows.

## Pitfall: don't lint your way into strategy A

It is tempting to "make the audit complete" by adding the new key to
`canonicalize()`. Do not do this without first:

1. Counting the pre-migration rows: `SELECT COUNT(*) FROM admin_audit_log WHERE hash IS NOT NULL`.
2. Deciding whether you're willing to break their verification.
3. If yes, archiving them and NULLing the hash column for the truncate.
4. If no, the correct answer is **B**.

## Discovery

- Service code: `/var/www/VenaryService/server/services/audit.js`
- Migrations: `/var/www/VenaryService/server/db/migrations/`
- Verify route: `GET /api/admin/audit/verify` → `services/audit.js → getAuditChainOk()`
- SPA viewer: `/var/www/VenaryService/public/js/admin/pages/audit.js`
