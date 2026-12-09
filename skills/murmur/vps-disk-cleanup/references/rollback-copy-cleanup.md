# Rollback-copy cleanup reference

Use this reference for old rollback releases, deployment snapshots, preview backups, and prior static payloads. It is deliberately class-level: paths and timestamps are discovered live for each host.

## Evidence row

Record each candidate as:

```text
path:
type: directory | file | symlink
bytes: exact bytes + MiB/GiB
mtime:
workspace/service owner:
current reference: nginx | systemd | process cwd | scheduler | deployment record | none
classification: LIVE | HOT | RETAINED | STALE/SUPERSEDED | REGENERABLE | UNKNOWN
reason:
retained replacement:
```

Do not classify from a basename such as `rollback`, `prior`, `old`, or a timestamp alone.

## Discovery and correlation

1. Search session history for the release/deployment name, retention decisions, failed or rejected candidates, and the last known-good rollback handle.
2. Inventory exact paths under `/var/backups`, service source roots, release roots, `/var/tmp`, and project workspaces. Use `du -sx --bytes` or an equivalent exact byte measurement.
3. Resolve live symlinks with `readlink -f`. Read nginx `root`/`alias`, systemd `WorkingDirectory`/`ExecStart`, process cwd/cmdline, and deployment records. A candidate not referenced by nginx/systemd may still be hot or operator-owned.
4. For a directory duplicate check, hash sorted `(relative path, byte length, file SHA-256)` records. Show the retained copy and the hash shared by the duplicate candidates.
5. Recheck all of the above immediately before deletion; inventory evidence is not a mutation-time gate.

## Retention rules

Keep unless the owner explicitly changes retention:

- the current production/live artifact;
- the latest known-good rollback handle for each live service;
- database dumps, runtime/config rollback archives, and deployment evidence referenced by an active deployment record;
- the source-of-truth archive or verified remote copy needed to reconstruct the release;
- any tree with a running process cwd, active build/test process, or recent operator edits;
- preview rollback material when the preview is still active or its rollback path is still wired.

An older duplicate can be a deletion candidate only after a specific replacement is named and verified. Deleting a nested old payload is not permission to delete its enclosing deployment packet.

## Recommended approval tiers

Present tiers from narrowest to broadest:

- **A — exact duplicates:** remove only byte-identical older snapshots while retaining one verified copy.
- **B — superseded release payloads:** remove failed/rejected or replaced static releases after confirming the current release and one rollback handle remain.
- **C — service-specific stale static rollbacks:** remove old admin/frontend rollback directories not referenced by the live root, while retaining current deployment/database/runtime handles.
- **D — ephemeral preview copies:** remove old `.preview-backup-*`/`.preview-rejected-*` trees only after confirming no active workspace or process depends on the parent. Never include this tier in a broad wildcard command.

Each tier must list exact absolute paths and its byte total. A vague request such as "clean old rollbacks" is sufficient to inventory and recommend, not to delete.

## Mutation and verification

Use a pinned allowlist generated from the approved paths. Avoid `rm` with basename globs, `find ... -delete`, or deleting an entire backup packet when only one nested payload was approved. Before the command, verify paths exist, are the same type, are not current symlink targets, and have no live/hot/reference hits.

Afterward, verify:

- every approved path is absent;
- every protected path still exists and has the same target/hash;
- live nginx/systemd/service state is unchanged;
- no process has unexpectedly lost an open file or cwd;
- `df -h /` shows the actual reclaimed delta;
- the report names both deleted paths and left-untouched paths.

## Discord inventory shape

For a careful owner-facing inventory, use plain Markdown with visible separators:

```text
# ==================== CANDIDATE A ====================
/path/to/older-copy
  exact bytes | mtime | classification | reason

# ==================== PROTECTED ====================
/path/to/current-or-retained-copy
  exact bytes | live/hot/retained reason
```

Keep a list-only response separate from the mutation result. If the owner asks for a list, report `nothing deleted` and wait for an exact allowlist decision.
