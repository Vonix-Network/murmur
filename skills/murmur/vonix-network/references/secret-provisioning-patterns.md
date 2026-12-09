# Secret provisioning patterns (Vonix, 2026-07-05)

Standing rule from WeedMeister: when the agent needs to *provision* a new credential (DB password, admin password, API token, deploy key, JWT secret, etc.) on Vonix infra, both of these modes must be offered as first-class options. The operator picks per invocation — do not silently pick one.

Both modes have the same end shape in the shell: a `${VAR}` reference the agent is safe to type, expanded by bash after leaving the agent's context. The difference is where the value comes from and where it durably lives.

## Mode A — vault-first (operator's preferred default)

Precondition: the value already exists in WeedMeister's password vault (Bitwarden / `pass` / 1Password / `sops` / Vaultwarden — whichever is wired).

```bash
# Wrapper (already exists or to be built) fetches from vault and exports:
eval "$(vonix-secret export DB_PASSWORD ADMIN_PASSWORD)"

# Agent then references, never types the value:
MYSQL_PWD="$DB_PASSWORD" mysql -h 127.0.0.1 -u pterodactyl -e "SELECT 1;" panel
```

Use when:
- Rotating an existing credential (source of truth is already the vault).
- Deploying on a second node that must share the same secret (auth to the panel API, shared HMAC signing key, etc.).
- The operator has already generated it out-of-band and dropped it into the vault.

Audit trail: vault owns lineage; no fresh generation event.

## Mode B — generate-in-place with named handle (fresh installs)

The wrapper generates, writes straight to the vault under a named handle, and only exports the env var reference back to the agent. The agent sees the handle name (safe) and the env var name (safe) — never the value.

```bash
# Wrapper generates, vaults, and exports in one shot:
eval "$(vonix-secret new --name pterodactyl/db-password --length 32 --into-env DB_PASSWORD)"
eval "$(vonix-secret new --name pterodactyl/admin-password --length 24 --into-env ADMIN_PASSWORD)"

# Agent commands then reference:
MYSQL_PWD="$DB_PASSWORD" mysql <<SQL
CREATE USER 'pterodactyl'@'127.0.0.1' IDENTIFIED BY '$DB_PASSWORD';
GRANT ALL PRIVILEGES ON panel.* TO 'pterodactyl'@'127.0.0.1' WITH GRANT OPTION;
SQL
```

Use when:
- Fresh install, no existing secret in the vault yet.
- Provisioning a per-server API key that never needs to exist outside this one machine.
- Deploy-time rotation where the old value must not survive.

Audit trail: vault owns lineage; the `--name` is durable and re-fetchable.

## Rotation is the same shape as B

```bash
eval "$(vonix-secret rotate --name pterodactyl/db-password --length 32 --into-env DB_PASSWORD)"
MYSQL_PWD="$OLD_DB_PASSWORD" mysql -e "ALTER USER 'pterodactyl'@'127.0.0.1' IDENTIFIED BY '$DB_PASSWORD'; FLUSH PRIVILEGES;"
```
(The wrapper's `rotate` subcommand can also expose the old value transiently as `OLD_$VAR` during the transition, then wipe.)

## Argv discipline (applies to both modes)

Even when the value is in the shell via `$VAR`, don't put it on argv:

| Bad (argv-visible to `ps`) | Good (env-only) |
|---|---|
| `mysql -u X -p"$DB_PASSWORD" …` | `MYSQL_PWD="$DB_PASSWORD" mysql -u X …` |
| `psql "postgresql://u:$P@h/db"` | `PGPASSWORD="$P" psql -U u -h h db` |
| `curl -u "user:$TOKEN" …` | `curl -H "Authorization: Bearer $TOKEN" …` |
| `php artisan …:make --password="$PW"` | Feed via `expect`, or use the artisan tinker + hash pattern |

## What the agent must NOT do

- Do NOT author an inline generator (`openssl rand … | tee /root/.notes.txt`) and then reference `$VAR` from that file. The `$VAR` expansion in a command YOU authored transits plaintext through your reasoning context on that turn.
- Do NOT write generated values to a bootstrap file and leave it there. If a bootstrap file must exist during install (because the wrapper isn't ready yet), it is transitional: vault the values, then `shred -u` the file, then rotate the credential before declaring the install complete.
- Do NOT type the value into a `--password=` flag or heredoc. If the wrapper isn't wired up yet, ASK the operator to run the credentialed command from their shell.

## Wrapper CLI shape (target)

The `vonix-secret` CLI at `/usr/local/bin/vonix-secret` should expose:

```
vonix-secret export <VAR1> [<VAR2> …]      # Mode A — emit `export VAR=…` from vault
vonix-secret new    --name <handle> --length <n> --into-env <VAR>
vonix-secret rotate --name <handle> [--length <n>] --into-env <VAR>
vonix-secret revoke --name <handle>        # remove from vault
vonix-secret list                           # names only, no values
```

Backend of the wrapper is operator choice: `pass` (gpg-based, offline), `sops` + age keys (git-friendly), or Bitwarden CLI (`bw`) against Vaultwarden. Whichever, the wrapper must be *pre-existing* (installed once by the operator) — the agent must not compose it on the fly during a provisioning task.

## Bootstrap gap (when the wrapper doesn't exist yet)

Until `vonix-secret` is built, the least-bad pattern is:

1. Ask the operator to run the generator + vault-write themselves in their own terminal.
2. Operator drops the resulting env vars into the Hermes session's environment out-of-band.
3. Agent proceeds with `$VAR` references only.

The Pterodactyl install on 2026-07-05 was done in "mode B without wrapper" and thus had the plaintext-in-context leak documented above. After that install, the DB password was rotated; the plaintext file was `shred -u`'d. Do not repeat this shape — either build the wrapper first, or use pattern (1)-(3) above.

## Related

- `pterodactyl-game-server-ops/references/pterodactyl-panel-bringup.md` — the install this rule came out of.
