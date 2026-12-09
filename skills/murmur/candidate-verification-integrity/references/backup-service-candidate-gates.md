# Backup service candidate gates

Reusable read-only matrix for a candidate that repairs backup script/unit consistency or secret-file wiring.

## Identity and scope

1. Bind candidate root and named base root exactly.
2. If the candidate is not a Git checkout, do not invent Git identity; use recursive inventories with regular-file size and SHA-256.
3. Compare expanded candidate/base paths and classify added, removed, changed, ignored, and generated entries. A dirty base checkout is inherited context, not a clean baseline.
4. Recompute acceptance-relevant hashes after all probes and confirm no verifier-generated files appeared in the candidate.

## Contract inspection

Verify the unit, executable, tests, checksum/restore helpers, and docs as one consistency set:

- `LoadCredential=database-url:/etc/tecton/credentials/database-url`
- `Environment=DATABASE_URL_FILE=%d/database-url`
- checked-in `ExecStart=/opt/tecton-ops/postgres-backup.sh`
- dedicated backup user/group and narrow backup environment
- no `/etc/tecton/control-plane.env` import
- no inline `Environment=DATABASE_URL=...`
- checked-in script supports `DATABASE_URL_FILE` without printing its contents
- docs distinguish credential provisioning from candidate code

## Offline execution

Use only synthetic DSN text and fake `pg_dump`/`pg_restore` executables. Run:

```text
bash scripts/test-postgres-backup-restore-checksum.sh
bash scripts/test-postgres-backup-structure.sh
bash -n scripts/postgres-backup.sh scripts/postgres-restore-drill.sh \
  scripts/verify-postgres-backup-checksum.sh \
  scripts/test-postgres-backup-restore-checksum.sh \
  scripts/test-postgres-backup-structure.sh
systemd-analyze verify infra/systemd/tecton-postgres-backup.service \
  infra/systemd/tecton-postgres-backup.timer
```

The structural test should prove DSN-file consumption, successful synthetic publication, checksum/metric creation, missing-DSN failure, and no synthetic DSN leakage on failure. Checksum tests should reject filename-bearing, multi-record, mismatched, and missing sidecars.

## Verdict boundaries

- Syntax and offline tests: candidate behavior only.
- `systemd-analyze verify` parsing is necessary but not sufficient. If `ExecStart` is absent/non-executable in the candidate environment, mark activation as `BLOCKED` with the path, even if parsing otherwise succeeds.
- Credential value/ownership/mode provisioning, installed script read-back, daemon reload, live backup, encryption, offsite sync, monitoring, disposable restore, RPO/RTO, and deployment remain external blockers.
- Never read live credential files, broad environment values, database contents, or service state merely to produce metadata.

## Secret-safe reporting

Report protected-value scan results as counts and paths only. Do not include matching lines. Distinguish actual credential-shaped values from documented variable names, synthetic fixtures, and negative-test literals. Preserve `PARENT_GATES_PASS` separately from acceptance and effect authority.
