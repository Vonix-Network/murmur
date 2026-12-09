# Persistent-data migration and command-regression triage

Use this reference when a Minecraft mod upgrade is reported to have lost persistent player data and a related command is missing, renamed, hidden, or behaving differently.

## Evidence boundary

Treat these as separate claims:

1. The server reached startup readiness.
2. The target mod JAR was discovered and loaded.
3. The mod's lifecycle/event hooks ran.
4. The migration located the intended source database and imported rows.
5. The command literal, alias, permission gate, and feature gate are present.
6. A real player path can execute the command and observe the intended state.

A panel `running` state, a ready marker, source presence, a successful file upload, or a worker report proves none of the later claims by itself.

## Read-only triage sequence

1. **Pin the target.** Record panel lane, server ID, server name, Minecraft version, loader, Java lane, modpack identity, affected feature, and incident window. Re-read live identity before relying on any local source.
2. **Enumerate the deployed provider.** Search the installed mod list by filename and inspect JAR metadata. Record exact filename, declared mod ID, embedded version, loader, size, and hash where available. Do not infer the provider from a README or a similarly named source tree.
3. **Inspect exact command registration.** Use the deployed JAR (`jar tf`, `unzip -p`, `strings`, `javap`, or a pinned decompiler) to verify the literal command and aliases. Distinguish:
   - semantic implementation exists;
   - expected literal exists;
   - alias exists;
   - permission/OP fallback allows the affected player;
   - feature/remote-config gate exposes the command.
   A command renamed from `deathback` to `backdeath`, for example, is a compatibility defect even if both commands implement the same independent death-location store.
4. **Map storage paths.** Read the live `level-name` or equivalent world-root setting, then list only targeted current and legacy data directories. Preserve source and destination files; do not reset a migration marker or delete a destination database during diagnosis.
5. **Inspect importer behavior.** Read the exact source or bytecode for source-path discovery, accepted legacy table names, required column names/types, UUID normalization, duplicate-key behavior, transaction boundaries, failure handling, and the one-time migration marker. Record whether an empty/partial import can be marked complete.
6. **Reconcile producer schema.** Compare the importer against the historical producer's pinned source/tag or an independently inspected schema. Documentation claims are advisory. A path match is not a schema match; a table-name match is not a column-contract match.
7. **Parse fresh logs.** Search for provider-specific initialization, database-open, source-discovery, per-table counts, migration-complete/skip, command-registration, hydration, and SQL exception lines. Missing feature-specific lines mean `not evidenced`; they do not prove that the hook did not run. Keep unrelated modpack warnings separate.
8. **Handle binary database limits honestly.** If the available file effector is text-only and rejects SQLite/binary files, do not infer row counts or marker state from file size, modification time, or a successful listing. Mark exact row verification blocked and require an authorized read-only copy/query capability. Never solve this by deleting the database, clearing the marker, or restarting a live player server.
9. **Separate remediation candidates.** A safe candidate normally contains:
   - an idempotent, counted import that preserves existing destination rows;
   - explicit handling for legacy table/column variants and malformed UUIDs;
   - a marker policy that cannot hide partial failure;
   - compatibility aliases for established command names;
   - deterministic tests for independent normal-back versus death-return state;
   - permission and feature-gate tests for ordinary players.

## Reporting contract

Report `confirmed`, `partially confirmed`, `source defect`, or `BLOCKED:<reason>` for each claim. Include exact artifact/source paths, commands used, hashes when available, observed log lines, changed paths, and owner-authorized effects. State separately whether source data was changed, whether a restart occurred, and whether a real player-path test was performed.

Do not claim homes migrated from a destination file's existence, a source database's presence, or a server-ready marker. Do not claim a command is restored because its handler exists; the exact player-visible literal and gate path must be verified.