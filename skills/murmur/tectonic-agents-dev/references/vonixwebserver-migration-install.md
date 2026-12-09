# Bare-metal migration install on VonixWebserver (evidence-gated)

Session-proven sequence for installing a staged Tecton release on a NEW host from a
migratable package (handoff doc + .sha256 sidecars + DB dump). Worked 2026-07-23.

## Verify first (identity gates)
- `sha256sum -c <file>.sha256` MUST run from the sidecar's directory — the manifest
  contains bare filenames, so `(cd /opt/tecton-migration && sha256sum -c x.sha256)`.
- Then: `readlink -f` both `current` symlinks, `git rev-parse HEAD` on the source
  checkout, `systemctl is-enabled/is-active`, `ss -tlnp | grep ':(8088|3400)\b'`,
  `ls -ld /etc/tecton`, and vhost presence in sites-available vs sites-enabled.
  Report metadata only — never env values.

## DB restore pitfalls (all hit for real)
1. Dump is `root:root 0600` by design → `sudo -u postgres pg_restore` fails
   "Permission denied". Fix: `cp dump /tmp/x.dump && chmod 644`, restore, `rm`.
2. Root can't peer-auth as postgres (`FATAL: Peer authentication failed`) — run
   pg_restore/psql via `sudo -u postgres`, not a `postgresql://postgres@...?host=` DSN.
3. **Check before restoring**: the target DB may already have been restored by an
   earlier staging run. Gate: `SELECT count(*) FROM information_schema.tables WHERE
   table_schema='public'` against the handoff's `table_count_at_dump` (48). If it
   already matches, pg_restore will hard-fail on the first existing TYPE
   ("type key_mode already exists") — treat that as evidence of prior restore, not
   corruption. Do NOT `--clean` a DB you haven't proven stale.
4. `_migrations` ledger schema is `(filename text, applied_at timestamptz)` — no
   `version` column. Compare ledger `max(filename)` vs the release's
   `control-plane/migrations/*.sql`. Being one behind is fine IF the missing
   migration is idempotent and the control-plane applies pending migrations on
   startup via `TECTON_MIGRATIONS_DIR` (it does) — read the migration SQL to confirm.
5. Role-flag proof: `SELECT rolname, rolsuper, rolbypassrls FROM pg_roles WHERE
   rolname IN ('tecton_admin','tecton_app')` → expect `f,t` / `f,f`.
6. RLS proof: count tables with `relrowsecurity AND relforcerowsecurity` (27 at
   P11 dump). `tenants` having FORCE but NO `tenant_isolation` policy is BY DESIGN
   (app role denied, admin bypasses) — not a defect.

## Secrets staging
- `install -d -m 0700 /etc/tecton`; env file `/etc/tecton/control-plane.env`
  root:root 0600. Values come from the OLD origin's env or the owner via secure
  path — never from Discord/chat, never printed.
- Old origin `servercheap` (IP given ad-hoc by owner, e.g. 65.75.201.39) needs
  a working key on this host and often a **HostName IP override** (name may not
  resolve). Verify key presence BEFORE promising SSH pull.
- After pull: rewrite `TECTON_MIGRATIONS_DIR` to `…/current/control-plane/migrations`
  if the cloned env points at a retired absolute release path (CP otherwise crash-loops).

## Bring-up beyond floor
Industry local-edge steps (dashboard W^X/MDWX drop-in, grants after no-priv restore,
Stripe-claim RLS holes, nginx host-header proofs, backup/restore drill on PG18):
see **`references/vonixwebserver-industry-install.md`**.

## Status hygiene
Append pass/fail + digests + blockers to `FinalizeTectonic.STATUS.md` (or the
handoff's named status file) — not Discord narration.
