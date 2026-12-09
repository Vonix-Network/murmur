# Platform Admin & Users Menu (migration 0035, 2026-07-17)

## Platform Admin vs Org Owner — two different things

```
memberships.role = 'owner'    ← org-scoped: user owns their OWN tenant
users.is_platform_admin = true ← platform-level: Tecton operator, can access TUI/admin
```

These are COMPLETELY SEPARATE. A user can sign up, create their org, and be `role='owner'`
in that org without being a platform admin. Do not conflate them.

### Migration 0035
```sql
ALTER TABLE users ADD COLUMN IF NOT EXISTS is_platform_admin boolean NOT NULL DEFAULT false;
CREATE INDEX IF NOT EXISTS users_platform_admin_idx ON users (is_platform_admin) WHERE is_platform_admin = true;
```

### TUI users_menu actions (2026-07-17 rewrite)
- **[admins]** — first item, lists `WHERE is_platform_admin = true`
- **[grant]** — `UPDATE users SET is_platform_admin = true WHERE id = ...` by email + confirm
- **[revoke]** — set false
- **[users]** — filterable list; default excludes `%demo%|%test%|%example%|%seed%|%fake%|%localhost%`
- **[search]** — email ILIKE `%q%`
- **[delete]** — preview cascade memberships, then `DELETE FROM users WHERE id = ...`
- **[members]** — shows `org_role` (not `role`) column + prints clarifying note before table
- **[role]** — labelled "Org role (NOT platform admin)" to prevent confusion

## Critical Pitfall: TUI DB role cannot DELETE users

**Symptom:** `db.execute("DELETE FROM users WHERE id = %s", (uid,))` returns silently with
no rows affected. Script prints "SKIP — not found" for every row even though rows exist.

**Root cause:** `DATABASE_URL` in `/etc/tecton/control-plane.env` resolves to `tecton_app`
(RLS-bound, no DELETE on `users`). The execute() call silently does nothing.

**Fix for destructive platform-level ops (users, tenants, platform config):**
```bash
sudo -u postgres psql tecton <<'SQL'
BEGIN;
-- preview
SELECT email FROM users WHERE email ILIKE '%@demo.tecton';
-- delete
DELETE FROM users WHERE email ILIKE '%@demo.tecton';
-- verify
SELECT email FROM users ORDER BY created_at;
COMMIT;
SQL
```

`postgres` superuser bypasses RLS and has full permissions. Always wrap in BEGIN/COMMIT
with a SELECT preview before the DELETE so you can verify intent.

## Loading tecton-admin.py DB for scripted admin ops

```python
import importlib.util, pathlib, os

# Parse the env file manually (can't 'source' a bash built-in in Python)
env_file = pathlib.Path('/etc/tecton/control-plane.env')
for line in env_file.read_text().splitlines():
    line = line.strip()
    if not line or line.startswith('#') or '=' not in line:
        continue
    k, _, v = line.partition('=')
    if k.strip() == 'DATABASE_URL':
        os.environ['DATABASE_URL'] = v.strip()
        break

spec = importlib.util.spec_from_file_location('ta', 'scripts/tecton-admin.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

# Correct: pass the URL directly to DB()
db = m.DB(os.environ['DATABASE_URL'])

# WRONG: m.DB() — missing required arg
# WRONG: m.DB(m.load_service_env()) — function name wrong
# WRONG: m._autoload_service_env(args) — takes args namespace, not for scripted use
```

Note: even with the correct DB setup, `tecton_app` role cannot DELETE/UPDATE certain
platform tables. For those, use `sudo -u postgres psql` directly.

## Cleaning demo accounts

Pattern established 2026-07-17:
1. First audit: `SELECT id, email, is_platform_admin, created_at FROM users ORDER BY created_at`
2. Check what real accounts have attached: `SELECT t.slug FROM memberships m JOIN tenants t ON t.id=m.tenant_id WHERE m.user_id = %s`
3. Show full picture to user before touching anything (real signups vs dev seeds)
4. Delete via `sudo -u postgres psql` (not TUI DB client) with BEGIN/preview/DELETE/verify/COMMIT
5. Retain real gmail signups even if no org attached — they may return
