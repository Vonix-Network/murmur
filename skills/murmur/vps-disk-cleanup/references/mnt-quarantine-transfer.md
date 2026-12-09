# MNT quarantine transfer pattern

Use this reference for cleanup that moves non-live artifacts to an NFS/MNT retention area.

## Whole-filesystem first

Reconcile `df -hT /` with `du -x -B1 -d 1 /` before focusing on projects. Rank `/var/tmp`, `/var/lib`, `/root`, `/opt`, `/var/www`, and `/usr`; large temporary, container, database, backup, or deployment trees can dominate storage.

## Owner correction wins

If the owner says a project is currently being worked on, protect the entire project tree plus scratch/evidence paths immediately. Do not let age, suffixes, or duplicate heuristics override that correction.

## Candidate identity

For sequential candidate trees, compute deterministic source manifests while excluding generated payloads (`node_modules`, `.next`, `target`, caches, runtime output). Distinguish exact duplicate manifests from sequential variants. Keep the newest or explicitly authoritative candidate; a `final` suffix or newer mtime is not acceptance evidence.

## Safe MNT transfer

1. Verify the MNT mount, filesystem, free space, and active backup/transfer jobs.
2. Use a fresh quarantine directory and an exact path allowlist.
3. Copy without removing the source.
4. Independently verify destination bytes/file count and an exact comparison, or verify a tar archive listing and inventory.
5. Remove the source only after verification passes.
6. Set the 14-day retention expiry only after verification; an incomplete copy has no retention clock.

If an NFS transfer stalls in `poll_s`/`D` kernel I/O, stop only the cleanup transfer, retain the source, mark the destination incomplete, and never kill a sibling backup. Many-small-file trees are often better as sequential tar archives after the mount is idle.

## Git boundary

Before deleting a repository checkout, record branch/HEAD, remote, porcelain status, and dirty/untracked state. Push or create a private backup only through an approved owner-authorized route. Generated cache removal inside a checkout still requires in-place service/process checks and confirmation that the paths are not tracked.

## Owner-facing format

Report plainly: one absolute path and size per line, then a short reason, what supersedes it (or `none — regenerable output`), and an explicit untouched/protected list. Include actual `df` before/after and whether the 14-day quarantine was genuinely verified.
