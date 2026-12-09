# Storage and source triage

Reusable read-only checklist for deciding whether local project data can be moved to remote storage or deleted because it exists in GitHub/another verified copy.

## Evidence packet

Capture, without secrets:

```bash
findmnt -rno TARGET,SOURCE,FSTYPE,OPTIONS
 df -h / /path/to/storage
 df -i / /path/to/storage

grep -RhsE '^\s*(root|alias|proxy_pass)\s+' /etc/nginx/sites-enabled /etc/nginx/conf.d 2>/dev/null | sort -u
systemctl list-units --type=service --state=running --no-legend
# For each relevant service:
systemctl show <service> -p WorkingDirectory -p ExecStart --no-pager
readlink -f <candidate> <live-release-or-current>

# For each Git checkout:
git -C <candidate> remote -v
git -C <candidate> status --porcelain=v1 --untracked-files=all
git -C <candidate> branch --show-current
git -C <candidate> rev-parse HEAD
du -sh <candidate>
```

Also inspect active processes and recent writes for candidate paths. A path not mentioned in nginx/systemd can still be hot through an interactive build, MCP/runtime process, cron job, bind mount, or current operator workflow.

## Owner-declared storage policy

For this owner's host, the small local NVMe is reserved for temporary tests, public services, and active development. Finished development code, retained artifacts, backups, and other durable data should be moved to the mounted MNT 1 TB HDD storage target after verifying the live mount, capacity, and destination identity. This owner policy overrides generic cleanup defaults: prefer a verified move-to-MNT candidate over deleting valuable non-live work. It does not authorize moving hot/live data or deleting the source; use copy → destination read-back → separate deletion authority.

## Vonix pattern observed

The local host had `/mnt/vonix-storage` mounted from a remote NFS export with ample free space. Existing remote classes included `backups/`, `scratch/`, and `venix-dev/`. This supports proposing destination classes, but not assuming a candidate has been copied or that remote content is complete.

The largest local non-web trees were transformation/staging workspaces and duplicate/verification checkouts. They were not nginx/systemd web roots, but some had recent writes, dirty Git state, active source-tree processes, or local-only bundle remotes. Correct classification was therefore:

- recent transformation workspace: **HOT / move only with explicit coordination**;
- staged artifacts: **MOVE-CANDIDATE**, subject to destination manifest/read-back;
- clean Git checkout with a public remote: possible **DELETE-CANDIDATE** after ignored/untracked-file review;
- dirty verification checkout or duplicate with modified files: **MOVE/BACKUP**, not delete;
- active source tree used by a runtime/MCP process: **HOT/LIVE**, even if not served by nginx.

## GitHub deletion gate

GitHub being the remote is not enough. Before recommending deletion, prove all of:

- exact remote and branch/HEAD are identified;
- porcelain is clean, including untracked files;
- no local-only commits or meaningful divergence from the remote;
- ignored build outputs and generated evidence are either reproducible or preserved elsewhere;
- no nginx, systemd, process, mount, cron, or owner-declared active work uses the path;
- a replacement checkout or remote read-back is available if needed.

If any condition is unknown, classify as **UNKNOWN** or **MOVE-CANDIDATE**, not safe deletion.

## Remote-copy gate

Copying is a consequential effect. Pin exact source, destination, exclusions, and expected artifact class. After copying, independently read back the destination and compare a manifest, byte totals, and hashes where practical. Keep the source until the owner separately authorizes deletion and the verified copy is accepted.

Do not use `mv` as the first action for valuable work: it combines transfer and source deletion and weakens rollback. Prefer copy → verify → separately delete.

## Reporting format

Report four concise lists:

1. **MOVE-CANDIDATE** — exact path, size, reason, destination class, and evidence gaps.
2. **DELETE-CANDIDATE** — exact path, size, authoritative-copy evidence, and remaining gate.
3. **LIVE/HOT/PROTECTED — left untouched** — exact paths and why.
4. **UNKNOWN / owner decisions** — one focused decision per ambiguous path.

Always distinguish “not deployed through nginx/systemd” from “safe to delete.”