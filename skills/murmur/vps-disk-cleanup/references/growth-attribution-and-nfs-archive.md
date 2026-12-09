# Growth attribution and NFS archive fallback

Use this reference when a cleanup request reports that storage is “growing,” or when a large non-live tree must be retained off-host before removal.

## Attribute growth instead of guessing

A large directory is not necessarily growing. Capture both a filesystem snapshot and a recent-write snapshot:

1. Record `df -B1 /` and the target tree's exact `du -x -sb`.
2. Choose a bounded window, normally one hour.
3. Walk only the relevant roots and aggregate files whose mtime is inside the window by their first child. Record recent byte total, file count, and newest timestamp.
4. Inspect actual process cwd and open-file references under `/proc`; do not infer activity from command-line text alone because Hermes wrappers embed the audit script and path literals.
5. Separate local growth from remote/off-host transfer growth. A `tar`/`zstd` process writing under `/mnt/...` is not local root growth.
6. Check active log growth separately (`/var/log/journal`, database logs, reverse-proxy logs). Keep routine log growth distinct from a large workspace.

Classify the result as `ACTIVE_GROWTH`, `RECENTLY_WRITTEN_BUT_IDLE`, or `STATIC_BULK`. Protect an owner-declared active project even when its recent build output is the largest recent writer.

## Exact-path deletion gate

For an explicitly named path, recheck immediately before deletion:

- exact path exists and is the expected directory;
- it is not a symlink or mount point;
- no process cwd or open file references the path;
- no systemd or nginx configuration references it;
- if it is a Git checkout, record branch/HEAD and full porcelain status; dirty or local-only work is not silently discarded;
- use an explicit one-path allowlist, never a name or suffix glob.

After deletion, verify the exact path is absent and record `df -B1 /` before/after. Report observed filesystem delta, which can differ from rounded `du` size.

## NFS archive fallback

Benchmark the archive sink first. Before committing a many-GB archive-and-delete, measure achievable throughput with a representative sample through a single sequential stream (`tar -C <sample> -cf - . | zstd -T0 -1 -q > <dest>/sample.tar.zst`), and compare transports with a real probe: NFS-over-WireGuard/tunnel can be hard-capped at a few MB/s, and direct `scp` to the storage host is often *slower* (per-stream crypto plus the same tunnel). Use the measured faster transport; do not assume ssh bypasses an NFS bottleneck. On `hard` NFS mounts pass `--timeout` to any rsync so a tunnel drop stalls rather than hangs. Surface the real transfer window (bytes ÷ measured MB/s) to the owner and let them choose scope/priority before a multi-hour job runs.

If a many-file per-file copy or tar extraction stalls on NFS:

1. Stop only the cleanup transfer; never kill a sibling backup or service.
2. Retain the local source and mark the partial destination incomplete. An incomplete copy has no retention clock.
3. Use a fresh destination and a single sequential archive, preferably `tar -C <source> -cf - . | zstd -T0 -1 -q > <destination>.tar.zst` when `zstd` is installed. Do not reuse a partial destination as if it were complete.
4. Before source removal, independently verify `zstd -t <archive>`, enumerate archive members, and compare the archive member set with a source inventory of paths/types/counts/bytes. Record the archive SHA-256 and source inventory digest.
5. Set the retention expiry only after the archive passes those gates. Remove the source only after the verified archive record is durable and the source is absent after deletion.
6. If the archive is still running, only report `IN_PROGRESS`; do not report verified quarantine or reclaim space.

Archive integrity and member-set checks prove an archive-level preservation candidate; they do not prove a future restore or live deployment. Keep those claims separate.
