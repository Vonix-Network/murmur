# Data and storage branch

Use for Postgres/database conventions, migrations, shared VonixStorage/NFS, local NVMe placement, uploads, archives, or data moves. Pin source/target, data class, owner, rollback, and whether the operation is reversible. Never read secrets to identify a database; use structural metadata and approved accessors.

For schema/migration or production data work, load evidence-gated orchestration, obtain fresh backup/read-back evidence, stage or dry-run where possible, and require independent verification. Do not delete or irreversibly migrate from acceptance alone.

Detailed branches: `references/optimized-split/database-migrations.md`, `references/optimized-split/migrations.md`, `references/postgres-without-secrets.md`, `references/discovering-the-live-db-name-without-reading-secrets.md`, and `references/optimized-split/port-map-current-observed-listeners.md`.
