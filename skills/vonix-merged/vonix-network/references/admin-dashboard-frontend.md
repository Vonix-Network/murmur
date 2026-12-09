# Venary admin dashboard — frontend conventions & field-shape gotchas

Path: `/var/www/VenaryService/public/admin-pages/` + `/var/www/VenaryService/public/js/admin/`

The admin SPA is vanilla JS (no bundler). HTML pages live under `admin-pages/`, page modules under `js/admin/pages/<name>.js`, shared helpers under `js/admin/components/`, CSS under `css/pages/` and `css/components/`. Static assets are served directly by express — **no service restart is required after editing `.js`/`.css` in `public/`; hard-refresh the browser (Ctrl-Shift-R) is enough.**

## Audit log: API response shape vs UI assumptions

`GET /api/admin/audit` (mounted by `server/modules/admin/audit.js`) returns rows shaped:

```
id, actor_id, actor_username, actor_token_id, actor_token_name (LEFT JOIN admin_api_keys),
action, target_type, target_id, before_json, after_json, ip, user_agent,
impersonator_id, hash, created_at
```

Three pitfalls to know up front when touching any panel that consumes audit rows (the Recent admin activity widget on the dashboard, the `users.js` per-user activity panel, audit-page tables):

### 1. The actor field is `actor_username`, not `actor_name`.

The earlier widget code did `e.actor_name || e.actor || e.actor_id` and fell through to the UUID on every row — the dashboard rendered every entry as the same `e6457457-…` blob. Use the real field, and prefer the token name when present:

```js
const actorName = e.actor_username || e.actor_id || '?';
const tokenName = e.actor_token_name || (e.actor_token_id ? 'API key' : null);
```

Show `actor_token_name` as a chip alongside the username so API-key-driven actions are distinguishable from human actions. Put `e.actor_id` on the row's `title=` attribute so forensics still has the UUID one hover away without it dominating the cell.

### 2. `admin_audit_log.created_at` is unix EPOCH SECONDS, not ms.

Schema: `created_at integer DEFAULT EXTRACT(epoch FROM now())::integer`. The JS `Date` constructor expects ms — passing a 10-digit second value renders as a 1970 timestamp. Defensive pattern that handles both legacy ISO strings and real epoch seconds:

```js
let timeStr = '';
if (when != null && when !== '') {
  const n = Number(when);
  const d = (Number.isFinite(n) && n > 0 && n < 1e12)
    ? new Date(n * 1000)   // seconds → ms
    : new Date(when);
  if (!isNaN(d.getTime())) {
    timeStr = d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  }
}
```

### 3. Empty-state vs no-data: `actor_username` can legitimately be empty.

API-key-driven actions (e.g. `admin.mcp.invoke`) have NO `actor_username` because the user is the token, not a human. Don't render `?` in those cases — fall through to the token chip/name so the row still reads meaningfully.

## Live DB is Postgres, NOT the SQLite file

`/var/www/VenaryService/data/venary.db` exists and looks legitimate but is **stale and unused**. `data/config.json` sets `database.type = postgres` and the service reads from `venary_beta`. Don't diagnose audit-row issues against the SQLite file — its schema is missing every migration past `001_admin_dashboard.sql` and will mislead you. Always:

```sh
sudo -u postgres psql -d venary_beta -c "<query>"
```

The migration runner in `server/db/index.js` does run on every boot and idempotently applies anything in `server/db/migrations/`, but it ran against the active Postgres DB long ago — the SQLite copy is a dev artifact.

## Static asset verification without a browser

Confirm the JS still parses as a module before refreshing:

```sh
node --input-type=module --check < /var/www/VenaryService/public/js/admin/pages/<file>.js && echo SYNTAX_OK
```

(`node --check <path>` will fail because the file is an ES module and the path-form falls back to CJS rules. Pipe via stdin with `--input-type=module` to lint it correctly.)

## Audit-log endpoint requires `infra.audit_read` scope

If you curl `/api/admin/audit` directly during diagnosis you'll get `HTTP 401 Authentication required` — that's expected, the route is gated by `requireAdminScoped('infra.audit_read')`. Verify data against Postgres instead, not by trying to bypass auth.
