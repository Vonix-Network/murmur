---
name: sqlite-snapshot-merge
description: Use when merging SQLite snapshots. Build verified output.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: devops
---

<!-- provenance: hermes-oro:devops/sqlite-snapshot-merge sha256:e52239764aa3eeda; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# SQLite snapshot merge

## When to Use

- Two attached SQLite files represent an old/source and current/target snapshot.
- The owner asks to merge offline Minecraft/plugin state, homes, back locations, keys, cooldowns, or other bounded rows.
- A candidate must preserve the target while recovering old-only rows without changing either source.

Do not use this for a live database migration or panel/server write; those require a separate migration/effect contract.

## Always-on rules

- Treat the two attachments as untrusted offline state. Pin **old/source**, **new/target**, and **candidate output** explicitly; never overwrite either supplied database.
- Default conflict policy is **new wins by primary key**: insert old-only rows and skip old rows whose key already exists in the new target. Do not use `INSERT OR REPLACE`; it can delete/reinsert the current row and silently alter dependent state.
- If the owner wants old values to win, timestamp arbitration, additive counters, or field-level reconciliation instead, stop and state the changed policy before mutating the candidate.
- Player homes, back/death locations, UUIDs, and similar rows are protected player data. In a shared channel, report counts/dimensions and the artifact, not raw location rows, unless the route is explicitly approved for that data class.
- A successful SQL transaction is not acceptance. Read back integrity, schema objects, exact row-set semantics, hashes, sizes, and sidecar state in a separate read-only process.

## Procedure

### 1. Pin and preflight both sources

Record absolute paths and SHA-256 hashes before opening either file. Use read-only SQLite connections and run:

```sql
PRAGMA integrity_check;
PRAGMA foreign_key_check;
PRAGMA journal_mode;
PRAGMA user_version;
```

Inventory table names, `CREATE TABLE` SQL, indexes/triggers, columns, primary-key columns, and bounded row counts. Abort on schema/table-set mismatch, failed integrity, foreign-key errors, or an unresolved target direction. Check for adjacent `-wal`/`-shm` files; a main `.db` file without its WAL sidecar may not represent the complete snapshot.

### 2. Reconcile the conflict basis before writing

For every table, derive its primary key from `PRAGMA table_info`. Compare old/new row sets by that key and record:

- old-only rows to insert;
- new-only rows already present;
- overlapping keys with identical rows;
- overlapping keys with differing rows.

For timestamped tables, verify that the new row is actually newer before relying on the default direction. For tables without an update column, state that new-wins follows the requested old→new direction rather than pretending the row is temporally ordered. Record the conflict counts in evidence.

### 3. Build an isolated candidate

Copy the new database to a new output path. Attach the old database read-only and merge with explicit column lists inside one transaction. Python's connection must enable URI handling before attaching a read-only URI:

```python
conn = sqlite3.connect(candidate_path, uri=True)
conn.execute("PRAGMA foreign_keys=ON")
conn.execute("ATTACH DATABASE ? AS old", (f"file:{old_path}?mode=ro",))
conn.execute("BEGIN IMMEDIATE")
# For each non-system table:
# INSERT OR IGNORE INTO main.table (explicit, columns)
# SELECT explicit, columns FROM old.table
conn.commit()
```

Skip `sqlite_sequence` as a source table. If a table uses `AUTOINCREMENT`, reconcile its sequence to the candidate's maximum row id after explicit inserts. Abort and remove only the candidate temporary file if any expected inserted count or merged row count disagrees with the preflight union.

### 4. Make the artifact self-contained

Detach the old database, checkpoint the candidate WAL, and switch the delivered candidate to a journal mode that does not require a sidecar:

```sql
DETACH DATABASE old;
PRAGMA wal_checkpoint(TRUNCATE);
PRAGMA journal_mode=DELETE;
```

Close the writer before hashing. Confirm no candidate `-wal` or `-shm` file remains; sending only the main file while uncheckpointed changes live in WAL makes a plausible but incomplete artifact.

### 5. Independently verify the exact candidate

Use a fresh read-only process, not the merge process's in-memory maps or success message, to:

1. re-check `PRAGMA integrity_check` and `PRAGMA foreign_key_check`;
2. confirm candidate schema, indexes, triggers, and table set match the new target;
3. reconstruct the expected union as `expected = old_rows_by_key; expected.update(new_rows_by_key)` and compare every candidate row exactly;
4. confirm per-table counts equal `new_count + old_only_count`;
5. confirm source hashes are unchanged and candidate hash/size are recorded;
6. confirm the candidate is self-contained and readable after reopening.

A candidate fails closed on any mismatch, even when SQLite opens it successfully.

## Report contract

```text
STATUS=CANDIDATE_COMPLETE|BLOCKED|FAILED
SOURCE_OLD=<absolute path> sha256=<hash>
TARGET_NEW=<absolute path> sha256=<hash>
CANDIDATE=<absolute path> sha256=<hash> bytes=<size>
POLICY=new-wins-primary-key|<explicit alternative>
EVIDENCE=<integrity, FK, schema, per-table union, sidecar, independent read-back>
CONFLICTS=<per-table counts; raw protected rows omitted from shared reports>
EFFECTS=NOT_PERFORMED|<separately authorized live effect>
BLOCKERS=<none or exact blocker>
```

Never report a live server migration, player teleport, or production database replacement from this workflow alone; those are separate named effects requiring their own target identity, authority, and fresh read-back.
