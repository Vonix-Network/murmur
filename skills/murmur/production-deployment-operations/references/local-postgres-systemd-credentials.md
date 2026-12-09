# Local PostgreSQL + systemd credential cutover

## Decision pattern

For a single host with native PostgreSQL already active, keep the database on the host's local filesystem. Do not introduce a second Docker PostgreSQL instance or place PGDATA on NFS merely to satisfy a container-shaped compose file. The same-host failure domain remains explicit; compensate with verified custom-format dumps and encrypted off-host copies.

## Safe sequence

1. Inspect `pg_lsclusters`, `pg_settings`, `pg_database`, role attributes, RLS state, and exact migration ledger. Never print DSNs or password values.
2. Use a role topology of:
   - `NOLOGIN` database owner;
   - admin/migration login role: `NOSUPERUSER BYPASSRLS`;
   - tenant login role: `NOSUPERUSER NOBYPASSRLS`.
3. Revoke `CONNECT` and `CREATE` from `PUBLIC`; grant only required role access. Do not rewrite existing object ownership without a separate migration plan.
4. Generate credentials with a CSPRNG only when creating/rotating under explicit authority. Write complete DSNs via a same-directory temporary file, `0600`, then atomic rename. Never pass DSNs in argv or print them.
5. Validate credentials through a child environment or protected file, reporting only role/database/flag shape. A password-authentication failure is a failed gate, not a reason to expose the error string.
6. Install a systemd drop-in:
   ```ini
   [Service]
   LoadCredential=database-url:/etc/tecton/credentials/database-url
   LoadCredential=tenant-database-url:/etc/tecton/credentials/tenant-database-url
   Environment=DATABASE_URL_FILE=%d/database-url
   Environment=TENANT_DATABASE_URL_FILE=%d/tenant-database-url
   ```
7. Build the binary that understands `*_FILE`; do not restart an old binary expecting it to consume the new variables. Keep old env entries only as a bounded rollback bridge.
8. Run `pg_dump --format=custom`, `pg_restore --list`, binary tests, readiness, and role/RLS checks. A backup archive listing proves readability, not a restore drill.
9. Restart/cut over only with explicit deployment authority, then verify the new process, readiness, logs, and rollback path. Remove legacy env DSNs only after a successful rollback drill.

## Failure lessons

- Raw line-copy parsing of an `EnvironmentFile` can disagree with shell-evaluated values when quoting/expansion exists. Compare evaluated and file-backed connection behavior without emitting either value; use a parser that matches the service's contract or fail closed.
- `systemd-analyze verify` on a drop-in file by itself can report invalid input; verify the complete installed unit after `daemon-reload`, and use `systemctl show` to confirm `LoadCredential` is attached.
- Existing migration/admin object ownership may be `tecton_admin` even after database ownership moves to `tecton_owner`; do not claim full ownership normalization unless it was actually performed and tested.
- Readiness can remain green while a background worker is degraded or while the old credential path is still active. Verify the process build/config path separately.

## Evidence labels

Report separately: source artifact tests, live database metadata, credential-file permissions, backup execution, service-manager configuration, and actual post-cutover runtime evidence. Acceptance of the staged artifact is not deployment authority.
