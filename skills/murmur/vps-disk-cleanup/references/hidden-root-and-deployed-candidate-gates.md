# Hidden-root and deployed-candidate gates

Use this reference during storage triage when the root filesystem is near full and codebase deletion is being considered.

## Capacity evidence

Run separate byte-accurate checks for each filesystem:

```bash
df -P -B1 /
df -P -B1 /tmp
df -P -B1 /mnt/vonix-storage
df -Pi /
df -Pi /tmp
df -Pi /mnt/vonix-storage
```

Inspect dot directories explicitly; operational state may dominate `/root` without appearing in a shallow project-only inventory:

```bash
du -x --bytes --max-depth=2 /root/.hermes
du -x --bytes --max-depth=2 /root/.gradle
du -x --bytes --max-depth=2 /root/.cache
du -x --bytes --max-depth=2 /root/work
```

A `/tmp` tmpfs percentage is separate memory-backed pressure. It must not be reported as root-disk space reclaimed.

## Live and hot checks

For every large candidate, inspect all of:

```bash
systemctl show <unit> -p WorkingDirectory -p ExecStart -p MainPID
readlink -f <candidate> <live-release-or-current>
grep -RhsE '^\s*(root|alias|proxy_pass)\s+' /etc/nginx/sites-enabled /etc/nginx/conf.d 2>/dev/null | sort -u
```

Then inspect process cwd, command line, and open FDs. A directory can be hot through an interactive build or deployment workflow even when no service points at it. Treat active candidate downloads, current-day writes, Gradle daemons with cache FDs, and current operator workspaces as `HOT`.

## Exact deployed-code backup gate

For a codebase under deletion consideration, record:

- live unit/process identity and exact runtime path;
- local `HEAD`, branch, remote URLs, and authoritative remote ref;
- full porcelain status including untracked files;
- generated/runtime/user-content classes that must not be pushed blindly;
- whether local commits diverge from the remote;
- a verified candidate backup/read-back location.

Remote presence alone is insufficient. A differing remote HEAD, dirty or untracked tree, local-only commit, bundle-only origin, or protected attachments/data means `BACKUP_REQUIRED` or `UNKNOWN`. Do not delete or blindly push the whole tree. Backup creation and source deletion are separate effects.

## Docker/containerd interpretation

Use `docker system df` only as a discovery hint. Correlate it with:

```bash
docker ps -a --size --no-trunc
docker images --all --digests
docker volume ls
docker inspect <container> --format '{{json .Mounts}}'
ctr namespaces list
```

Calculate candidate reclaim from exact inactive images and volumes, not the aggregate `RECLAIMABLE` headline. Preserve active image layers, bind-mounted data, database snapshots, and retained volumes unless ownership and retention are proven.

## Storage destination

Verify the actual NFS destination with `findmnt`, `df -P -B1`, and `df -Pi` before proposing a move. Prefer copy → destination manifest/byte/hash read-back → separate deletion authority. Never treat a successful copy command or a mounted destination as proof that durable backup is complete.
