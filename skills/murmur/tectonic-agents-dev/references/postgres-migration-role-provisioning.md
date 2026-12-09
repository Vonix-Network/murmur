# PostgreSQL Migration Role Provisioning

## Problem

Tecton migrations (e.g., `0057_fleet_security_invariants.sql`) may require pre-provisioned database roles that do not exist at deployment time. The control-plane service will fail to start if a migration references a role that hasn't been created.

## Required role attributes

For security-sensitive roles like `tecton_fleet_security`, use locked-down attributes:

```sql
CREATE ROLE tecton_fleet_security NOLOGIN NOINHERIT NOSUPERUSER NOBYPASSRLS;
```

- **NOLOGIN**: Cannot be used for direct authentication
- **NOINHERIT**: Does not inherit privileges from parent roles by default
- **NOSUPERUSER**: No superuser privileges
- **NOBYPASSRLS**: Cannot bypass Row-Level Security policies

## Membership grants with PostgreSQL 18 syntax

Grant the role to the admin user with explicit membership options:

```sql
GRANT tecton_fleet_security TO tecton_admin WITH INHERIT FALSE, SET TRUE, ADMIN TRUE;
```

- **INHERIT FALSE**: The admin does not automatically gain the role's privileges; must explicitly `SET ROLE`
- **SET TRUE**: The admin can `SET ROLE tecton_fleet_security` to assume it
- **ADMIN TRUE**: The admin can grant this role to others

## Schema permission fixes

If migrations fail with `permission denied for schema public`, grant as the **database owner**, not the admin:

```sql
-- Connect as database owner (e.g., tecton_owner)
GRANT ALL ON SCHEMA public TO tecton_admin;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO tecton_admin;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO tecton_admin;
```

The database owner (`tecton_owner`) has the authority to delegate schema permissions; granting through `tecton_admin` alone may not resolve permission chains.

## Verification

After creating the role and fixing permissions:

```bash
# Restart the control-plane service
sudo systemctl restart tecton-control-plane

# Check logs for migration success
sudo journalctl -u tecton-control-plane --no-pager -n 30 | grep -i "migration\|error"

# Verify health endpoints
curl -sS http://127.0.0.1:8088/healthz   # should return "ok"
curl -sS http://127.0.0.1:8088/readyz    # should return "ready"
```

## Pitfalls

### Missing role causes silent startup failure

**Symptom:** Service starts briefly then exits; logs show:
```
ERROR: role "tecton_fleet_security" does not exist
```

**Cause:** Migration SQL references a role that was never provisioned. This is not auto-created by the migration system.

**Fix:** Create the role manually before restarting the service. Do not modify the migration to skip the role requirement — the role exists for a reason (fleet security invariants).

### Permission denied even after role creation

**Symptom:** Role exists but migration still fails with:
```
ERROR: permission denied for schema public
```

**Cause:** The admin user lacks schema-level grants. Granting role membership alone is insufficient.

**Fix:** Grant schema privileges as the **database owner** (`tecton_owner`), not through the admin user. Use `psql -U tecton_owner -d tecton` to execute the grants.

### PostgreSQL version mismatch in GRANT syntax

**Symptom:** `GRANT ... WITH INHERIT FALSE` fails on older PostgreSQL versions.

**Cause:** The `WITH INHERIT/SET/ADMIN` syntax requires PostgreSQL 14+. Tecton uses PG18.

**Fix:** Ensure the target database server is PostgreSQL 14 or later. If deploying to an older version, use legacy syntax:
```sql
GRANT tecton_fleet_security TO tecton_admin;
ALTER ROLE tecton_admin NOINHERIT;  -- session-level workaround
```
But prefer upgrading to PG18+ for full membership control.

### Non-idempotent migrations cause deployment failure

**Symptom:** Service fails with:
```
ERROR: constraint "checkout_claims_key_mode_check" for relation "stripe_checkout_claims" already exists
```

**Cause:** Migration was run manually before deployment, so constraints/columns already exist. The migration must be idempotent to survive re-runs during service restarts.

**Fix:** Wrap constraint creation in `DO $$ BEGIN IF NOT EXISTS (...) THEN ... END IF; END$$;` blocks. Use `ADD COLUMN IF NOT EXISTS` for columns. Test migrations by running them twice against a clean schema clone before deployment.