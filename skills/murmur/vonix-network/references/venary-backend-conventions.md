# Venary backend conventions

House patterns to follow when adding new modules, routes, migrations, or
services to `/var/www/VenaryService`. Established by reading existing code
(022_oidc_provider.sql, modules/admin/*, middleware/*) and reaffirmed when
shipping Admin API Keys (PATs) — `references/ADMIN_API_KEYS_PLAN.md`.

## DB migrations — write PG-safe SQL, validate in service layer

The migration runner (`server/db/index.js → _runMigrations`) splits on `;`,
swallows `already exists` / `duplicate column`, and runs the same files
against **both SQLite and Postgres**. The live `servercheap` deployment is
Postgres (`venary_beta`); SQLite remains the dev/test path.

**Rules:**

1. **No SQLite-only functions.** `json_valid(col)` in a CHECK constraint
   will work locally on SQLite, silently pass review, and then explode in
   PG with `function json_valid(text) does not exist`. Validate JSON
   shape in the service layer (`JSON.parse` + structural check), not the
   schema.
2. **TEXT timestamps, not TIMESTAMP.** Use `TEXT NOT NULL DEFAULT
   CURRENT_TIMESTAMP`. Mirror migration 022 (`oauth_*` tables) and 023
   (`admin_api_keys`). PG accepts `CURRENT_TIMESTAMP` as a TEXT default
   and stores ISO-ish strings; SQLite does the same. Date math in
   service code uses `Date.parse(row.col)`.
3. **TEXT ids** (UUID or prefixed UUID like `pat_<hex>`, `oc_seed_<name>`).
   No `SERIAL` / `BIGSERIAL` — they fork SQLite vs PG.
4. **`CREATE TABLE IF NOT EXISTS` + `CREATE INDEX IF NOT EXISTS`.** Even
   with the runner's error-swallow, idempotent statements are clearer
   and survive a hand-replay.
5. **Partial indexes are portable.** Both adapters accept
   `CREATE INDEX … WHERE revoked_at IS NULL` — use them for soft-delete
   filtering.
6. **FK with `ON DELETE CASCADE`** for child-of-user rows. Keeps user
   delete cleanup honest without app-layer scaffolding.
7. **Migration filename**: `NNN_short_snake_name.sql`, NNN = three-digit
   monotonic. The runner sorts by filename; gaps are fine but skips
   read awkwardly in `schema_migrations`.

## Admin module mounting chain

Every admin sub-router mounted under `server/modules/admin/index.js`
inherits this stack, applied once at the top:

```js
router.use(authenticateToken, loadAdminPerms, requireAdmin);
```

So a new sub-router (`router.use('/me/api-keys', require('./api-keys').me)`)
does NOT re-apply auth — it ALREADY has:

- `req.user`         — decoded JWT (id, username, role)
- `req.userRole`     — coarse role from DB (`admin` / `superadmin` / `moderator`)
- `req.adminPerms`   — Set of permission keys for that role
- Coarse admin gate already passed.

What the sub-router DOES do, per-route:

- `requireAdminScoped('perm.key')` — fine-grained perm check using the
  catalog in `server/services/admin-permissions.js`.
- `requireReauth` — **currently a no-op** in `middleware/admin.js`. The
  operator turned it off because per-action 2FA was disruptive. Do NOT
  silently re-enable it across admin; if a specific destructive endpoint
  (e.g. minting long-lived credentials) needs reauth, gate that single
  route, don't flip the global.
- `asyncRoute(fn)` from `middleware/error.js` — wraps async handlers so
  thrown `HttpError` types render correctly.
- Throw `BadRequest(msg)` / `Forbidden(msg)` / `NotFound(msg)` / etc. from
  `middleware/error.js` — never raw `res.status(400).json(...)` for
  validation failures, the central handler renders them uniformly.

Audit-write any mutation via:

```js
await audit({ req, action: 'domain.verb', targetType, targetId, before, after });
```

…from `server/services/audit.js`. It hash-chains and redacts secrets
automatically (`password`, `token`, `api_key`, etc. → `***`). Don't
hand-roll audit rows.

## Permission catalog

`server/services/admin-permissions.js` is the source of truth. Adding a
new permission key:

1. Add `['domain.verb', 'Human description', 'category']` to `PERMISSIONS`.
2. Add to the appropriate `ROLE_DEFAULTS` arrays.
3. Boot the service — `seed()` runs idempotently on startup and inserts
   any new keys + role mappings.
4. Use `requireAdminScoped('domain.verb')` on the route.

There is no separate migration for new permission keys — the seed is the
migration.

## Note on `moderator` vs `mod`

`users.role` stores `'moderator'` historically; the permission catalog
keys on `'mod'`. `loadAdminPerms` does the translation
(`lookupRole = role === 'moderator' ? 'mod' : role`). When checking role
in a service helper, mirror the same translation before calling
`adminPerms.permsForRole(lookupRole)`.

## Quick checklist for "add an admin feature"

- [ ] Migration file: portable SQL, TEXT timestamps, no `json_valid`.
- [ ] Service module under `server/services/` — pure logic, no Express.
- [ ] Sub-router under `server/modules/admin/<feature>.js` — mounts inside
      the existing auth chain, uses `requireAdminScoped` + `asyncRoute`.
- [ ] Wire `router.use('/<feature>', require('./<feature>'))` in
      `server/modules/admin/index.js` AFTER `permissions`/`branding` and
      BEFORE the bulk of legacy handlers.
- [ ] Audit-log every mutation.
- [ ] Add permission keys to `services/admin-permissions.js` if needed.
- [ ] Restart venary, verify with: `is-active` + `journalctl -n20` + a
      curl smoke test using the JWT pattern from this skill's SKILL.md.
