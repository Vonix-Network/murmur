# Pterodactyl-backed cleanup inventory

Use this reference when a storage request may refer to both the Linux host and one or more Minecraft servers managed through Pterodactyl. The two layers have different authorities, tools, and rollback implications.

## 1. Separate the storage layers

Report them separately:

- **Host layer:** the connected Linux filesystem (`df`, `du`, systemd, nginx, Docker/containerd, local workspaces).
- **Panel layer:** the Pterodactyl server volume exposed through the signed MCP tools.

Never infer that panel-reported server bytes are present under `/var/lib/pterodactyl` on the connected host. Conversely, a host `du` scan cannot see the panel volume.

## 2. Host-layer evidence sequence

1. Read the real root filesystem first:
   - `df -h /`
   - `df -i /`
2. Use bounded scans of `/var`, `/var/lib`, `/var/www`, `/root`, `/tmp`, and known project/staging roots. Avoid an unbounded recursive `du /` as the first move; it can time out and produce no actionable ranking.
3. For recursive summaries, prefer direct Python/`execute_code` aggregation or several bounded `du --max-depth` calls. Record bytes, file count, newest modification time, and a recent-write count.
4. Inspect ownership before classifying a large path:
   - `systemctl show <unit> -p WorkingDirectory -p ExecStart`
   - nginx `root`, `alias`, and `proxy_pass` wiring
   - process working directories (`/proc/*/cwd`) and recent writers
5. For container storage, compare `docker system df`, `docker ps --size`, and `ctr namespaces list`. If containerd exposes only Docker's `moby`/history namespaces and there is no kubelet, do not present `/var/lib/containerd` as an independent Kubernetes cleanup target.

If a shell one-liner needs multi-line Python control flow, run a direct Python script through `execute_code` rather than embedding literal newline escapes in `python -c`; the latter is easy to turn into an untested syntax failure.

## 3. Panel-layer evidence sequence

For each authorized server:

1. Resolve exact server name, short ID, and UUID with the panel inventory/info tools. Do not rely on a display label alone.
2. Read current utilization/state. A `Running` state proves only process state, not readiness or file safety. `Disk: 0 MB` in the limit field means unlimited quota; use the actual usage counter.
3. Read the root directory with a structured manifest to capture exact names, byte counts, and modification times.
4. Use targeted directory listings for likely cleanup areas such as `/simplebackups`, `/logs`, and `/crash-reports`. Keep the output bounded; aggregate counts and bytes programmatically where possible.
5. For world/archive/trim work, require the stopped-state and rollback gates in `references/world-archive.md`. Do not mutate a live world merely because the path is old.

The normal read-only tool set is:

- server inventory/info/utilization
- root file manifest
- targeted server-file listings
- diagnostics/log reads only when needed to establish whether an artifact is still under investigation

## 4. Classification rules for panel files

Use explicit dispositions:

- **LIVE:** current world, active config/mods/libraries, current runtime files, or a file used by a running process.
- **HOT:** recently written or part of an active deployment/build/recovery flow.
- **RETAINED:** current backups, rollback archives, pre-update copies, VonixGuardian databases, evidence, or source-of-truth artifacts.
- **REGENERABLE:** logs/caches only when a retention policy permits removal and the path is not part of an active investigation.
- **STALE/SUPERSEDED:** old deploy/archive artifacts whose replacement and retention status are proven.
- **UNKNOWN:** identity, provenance, retention, or rollback status is unresolved; fail closed.

Common patterns:

- A large root-level `core` file is often an old JVM core dump. It is a review candidate, not an automatic deletion target; preserve it if crash analysis may still matter.
- `archive-*.tar.gz` and deploy `.tar` files may be full rollback copies. Compare against the current artifact and retention record before proposing deletion.
- A directory such as `oldworld`, `mods.pre-*`, `config.pre-*`, or `defaultconfigs.pre-*` is evidence of a prior migration/update. It can be valuable even when the current server is healthy.
- Fresh world backups are not cleanup targets. Record each filename, timestamp, and byte count; do not delete the newest copy to save space.
- `vonixguardian.db` is an audit/data store, not a cache. Treat it as retained unless a separate database-retention decision exists.
- Long-lived `/logs` and `/crash-reports` collections can be reduced only under an explicit retention window. Preserve the latest window and any reports tied to an unresolved incident.

## 5. Owner-facing report shape

For an inspection-only request, return:

```text
STATUS=INSPECTION_COMPLETE
HOST_FS=<df result and largest classified paths>
PTERO=<server name/id, state, usage, notable artifacts>
CANDIDATES=<exact paths, bytes, disposition, reason>
LEFT_UNTOUCHED=<live/hot/retained paths and why>
BLOCKERS=<missing retention or ownership decision, or none>
OWNER_ACTIONS=<path-level approval required for any effect>
EFFECTS=NOT_PERFORMED
```

Use exact paths and bytes for candidates. Rounded GiB values are useful for ranking but do not replace the byte-level inventory.

## 6. Worked evidence pattern

A successful mixed-layer sweep on August 28, 2026 found:

- the host root filesystem at 95% usage;
- a large `/var/tmp` tree with some recent recovery writes and older candidate caches;
- a 33.98 GiB migration workspace with active build processes, which made the whole workspace HOT;
- active Hermes state and live nginx-served share data, which remained protected;
- an old multi-gigabyte `core` artifact on an Otherworld Pterodactyl server;
- a Linggango deployment tar from an older pack version alongside three fresh world backups.

The correct result was an inventory and ranked candidate list, not deletion. The stale-looking artifacts remained pending path-level retention/cleanup authority, and all live/hot/current-backup paths were explicitly listed as untouched.
