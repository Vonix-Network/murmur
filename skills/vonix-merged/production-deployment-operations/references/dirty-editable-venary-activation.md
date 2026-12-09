# Dirty editable Venary activation

Use this reference when a reviewed Venary candidate is activated from a working tree that already contains unrelated tracked and untracked changes.

## Bound the effect to the candidate

1. Re-read the immutable candidate pin, stored review/owner authority, accepted path list, and generated-artifact manifest immediately before mutation.
2. Rehash every pinned runtime path. If the exact accepted files are already present in the editable runtime tree, do not copy the whole repository or replace unrelated dirty paths; the backend effect can be the fresh service activation that loads those exact files.
3. Record that the runtime tree is dirty and preserve a separately verified prior runtime archive. A post-edit archive of the current tree is a candidate snapshot, not proof of the pre-candidate runtime.

## PostgreSQL backup with a root-only evidence directory

A root-owned `0700` deployment directory is correct for the evidence packet, but `sudo -u postgres pg_dump -f /var/backups/...` cannot traverse it. Use a temporary directory owned by `postgres`, then move the finished dump as root:

```text
umask 077
install -d -o postgres -g postgres -m 700 /tmp/<unique-pg-dump-dir>
sudo -u postgres pg_dump --format=custom --no-owner --no-privileges \
  -d <database> -f /tmp/<unique-pg-dump-dir>/<database>.dump
mv /tmp/<unique-pg-dump-dir>/<database>.dump /var/backups/<deployment>/
rm -rf /tmp/<unique-pg-dump-dir>
chown root:root /var/backups/<deployment>/<database>.dump
chmod 600 /var/backups/<deployment>/<database>.dump
pg_restore --list /var/backups/<deployment>/<database>.dump \
  > /var/backups/<deployment>/<database>.list
sha256sum /var/backups/<deployment>/<database>.dump
```

`pg_restore --list` proves archive readability, not restore recoverability. Keep the dump, list, checksum, and ownership metadata in the deployment record.

## Static build and swap

- Copy the admin source into an isolated build directory, excluding the active `dist/`, dependency tree, and protected environment files.
- Run dependency installation/build there; never let the build write the nginx-served root.
- Capture the active static tree before the build, stage the candidate on the same filesystem, verify the staged manifest, then atomically rename the live tree to a retained rollback directory and the staged tree into the live name.
- Read back every candidate asset hash locally and fetch each fingerprinted JS/CSS asset through the public HTTPS edge. Compare public bytes and SHA-256 to the active local files.

## Runtime-writable preflight

Before restarting, inspect ownership and modes—not contents—of the service's writable directories and date-rotated log files. A root-owned log file inside an otherwise service-owned directory can make a restart fail before migrations run. Record mismatches, repair only the affected runtime files to the configured service user/group while preserving modes, and retain before/after ownership metadata. Do not broad-chown the repository or protected configuration.

If several failed starts trip systemd's start-rate limiter, the limiter obscures the next diagnosis. After fixing the underlying cause, use `systemctl reset-failed <unit>` and one fresh `systemctl start <unit>`, then verify a new PID, start timestamp, `ExecMainStatus=0`, stable `NRestarts`, and current-window startup errors.

## Schema-aware read-back

Write verification SQL from the live migration/schema, not assumptions. For example, a lease table may use `lease_until` as an epoch-millisecond deadline and have no generic `status` column. Query active leases with the declared deadline expression, and treat a failed verification query as a verifier defect requiring correction—not as a candidate or production result.

After boot-triggered migrations, verify the exact ledger filename, target tables, every declared added column, indexes where relevant, and safe row-integrity counters. Record customer/admin user paths that were not exercised separately; service-active, migration-applied, or asset-200 evidence does not prove them.

## Durable closeout

Record owner authority, exact candidate/pin, source and generated hashes, database/static rollback handles, service PID/start state, migration result, public asset comparisons, any operational ownership repair, withheld effect domains, and unverified user paths. Retain rollback artifacts until explicit cleanup authority.
