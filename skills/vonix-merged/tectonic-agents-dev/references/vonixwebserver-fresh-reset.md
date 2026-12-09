# Fresh Tecton reset on VonixWebserver (new DB + keys; keep settings/training only)

Owner decree (2026-07-23): **full reset** is allowed when migrated production identity is not needed.
Only non-secret **settings / agent training / setup catalogs** should cross the reset boundary.
**Avoid reading old secrets into the agent context or Hermes/G0I upstream.**

## Decision boundary

| Keep across reset | Throw away / regenerate |
|-------------------|-------------------------|
| `platform_settings` non-encrypted keys (legal, onboarding, smtp host **names**, signup flags) | All DSNs, `TECTON_KEK`, admin/internal tokens |
| `agent_default_models`, `ai_provider_types`, catalog `ai_models`, `model_prices` | Any `*_enc` / ciphertext (`key_enc`, `byok_api_key_encrypted`, `value_enc`, provider accounts) |
| Global training: `shared_skills`, `kb_entries`, `kb_quests` (shared layer only) | Tenants, users, sessions, memberships, wallets, billing events |
| Empty schema via control-plane migrations on boot | Stripe live bindings, agent_tokens, connections |

If the owner instead wants **continuity of encrypted tenant secrets**, do **not** use this path — pull the old env and KEK (file copy only) per `vonixwebserver-industry-install.md`.

## Secret hygiene (hard rules)

1. **Never** `cat`/`read_file`/`journalctl`/chat-paste `/etc/tecton/control-plane.env` values or KEK/tokens.
2. Generate new secrets **inside a single root shell script** that writes only to `root:root 0600` files, then `unset` vars.
3. Quarantine the old env by **rename/move** to `/opt/tecton-migration/reset/quarantine/` (mode 600) — do not open it into the agent.
4. Export catalogs with **column allowlists** excluding every `*enc*`, ciphertext, and tenant-private table.
5. Chat/status may list **key names**, row **counts**, and redacted DSN shapes only (`user:***@host/db`).
6. Prefer disk↔disk (`scp`, `mv`, SQL `COPY TO` file) over tool pipes that buffer secrets into the session.

## Safe export (before wipe)

Export dir: `/opt/tecton-migration/reset/safe-export/` (0700, files 600).

Postgres writes as `postgres` need a world-writable **staging** dir (e.g. `/tmp/tecton-safe-export` mode 777), then `mv` + chmod 600 into the export dir.

Allowlisted COPY targets proven useful:

- `platform_settings` → `key, value, updated_at WHERE value_enc IS NULL`
- `agent_default_models`
- `ai_provider_types` (no secrets)
- `ai_models` (pricing metadata; leave encrypted provider rows out)
- `model_prices`
- `shared_skills`, `kb_entries`, `kb_quests`

**Do not export:** `keys`, `provider_keys`, `ai_provider_accounts`, `custom_providers`, sessions/users/tenants, stripe claim/customer tables with PII ties, anything with `key_enc` / `dek_wrapped`.

Report to owner: key **names** of platform_settings only; note encrypted-row count (should be 0 if soft-live never stored enc settings).

## Wipe + regenerate (single approved batch)

Stop units first. Then, without printing secrets:

1. `mv /etc/tecton/control-plane.env` → quarantine timestamped name.
2. `DROP DATABASE tecton` (and any drill DB); `CREATE DATABASE tecton`.
3. Ensure roles: `tecton_admin` LOGIN NOSUPERUSER **BYPASSRLS**; `tecton_app` LOGIN NOSUPERUSER **NOBYPASSRLS**.
4. `openssl rand` for admin pw, app pw, KEK (`-base64 32`), admin token, internal secret — **only inside the writer script**.
5. Write fresh `/etc/tecton/control-plane.env` with:
   - loopback DSNs for both roles
   - `TECTON_BIND_ADDR=127.0.0.1:8088`
   - `TECTON_MIGRATIONS_DIR=/opt/tecton-control-plane/current/control-plane/migrations`
   - `PUBLIC_BASE_URL` / `TECTON_CHECKOUT_BASE_URL=https://tectonicagents.net`
6. `chmod 600` + `chown root:root`; scrub variables from shell.
7. Auth-smoke both roles (success strings only).
8. `systemctl enable --now tecton-control-plane` → wait for healthz/readyz; confirm `_migrations` count equals release migration files.
9. Grant default privileges if migrations created objects as a different owner (see industry-install grants section).
10. **Import** safe CSVs into empty catalog tables (`COPY … FROM`, or upsert SQL). Conflict policy: prefer imported training rows over empty seeds when primary keys collide — document which table used `ON CONFLICT DO UPDATE` vs truncate+load.
11. Start dashboard (remember MDWX drop-in for Node 22). Loopback + static sweep.
12. Fresh backup + restore drill; do **not** ship old KEK-era dumps as “prod restore” for this generation.

## Owner approval gate

Full reset is **R4-adjacent** (credential rotation + irreversible data loss of prior tenants).
Do not start the drop until the owner explicitly approves (e.g. “approve reset”).
If terminal approval times out: **stop, do not rephrase/retry**, wait for a clear continue.

## What this does **not** finish

- Stripe test inject still needs owner `sk_test_` / webhook secret via secure path.
- Public cutover still needs named CF authority (see industry-install cutover + `connect.vonix.network` A-record path).
- Offsite backup still needs working SSH to VonixStorage (use IP in units; Host aliases may lowercase).

## Status line example

`FULL_RESET=DONE · NEW_KEK=YES · SAFE_CATALOGS_REIMPORTED=YES · STRIPE=NOT_INJECTED · PUBLIC_CUTOVER=NOT_DONE · OLD_ORIGIN_STILL_LIVE`
