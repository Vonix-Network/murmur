# Cost-scalable compute and remote-storage pattern

Use this when sizing or extending Tectonic Agents under a constrained local NVMe ceiling.

## Architecture decision

Treat storage as tiers, not as one mounted disk:

- **Hot/local NVMe:** PostgreSQL/WAL, running services, UDS sockets, bounded scratch + hardlink cache, live MC worlds, active working copies that need low latency.
- **Warm remote FS (VonixStorage NFS):** limited durable tenant Hermes **profile homes** (config/memory/skills/small state) under quotas; uploads/archives; not a substitute for local execution disk.
- **Warm/cold remote storage:** encrypted backups, workspace snapshots, artifacts, inactive repositories/modpacks, restore-drill copies (restic/S3-compatible).
- **Execution rule:** durable profile may live remote; hydrate heavy workspaces into bounded local scratch, execute locally, checkpoint outputs remotely, then purge local scratch.

Do not place live PostgreSQL, container volumes, live Minecraft worlds, or latency-sensitive builds on SFTP/SSHFS/NFS storage. A storage VPS is capacity infrastructure, not low-latency block storage. **Exception (owner doctrine 2026-07-27):** tenant Hermes **profile homes** (config/memory/skills/small durable state) and limited quota trees **may** live on VonixStorage NFS with UID map + fail-closed mounts + quotas; keep sockets, scratch hardlink farms, and MC world CWD local. Full model: `multi-storage-multi-host-placement.md`.

## Remote-storage connection pattern

For operator-owned archival storage, prefer client-side encrypted `restic` over SFTP/SSH. Use a dedicated unprivileged remote account, key-only authentication, pinned host key, restricted source IP where possible, root-only local credentials, retention policies, integrity checks, and executed restore drills. Use `rclone copy/sync` for explicit artifact transfers; avoid making production boot depend on a network mount.

For customer-connected storage, build a provider-neutral subsystem rather than exposing raw mounts:

```text
Dashboard -> authenticated tenant API -> control-plane policy/RLS
          -> durable transfer queue -> isolated storage worker
          -> S3-compatible or SFTP adapter -> tenant-owned namespace
```

Required controls: write-only KEK-encrypted credentials; immutable per-connection root prefix; SFTP host-key pinning and rotation; S3 endpoint SSRF/DNS-rebinding protection; traversal, symlink, Unicode, and archive-extraction defenses; tenant RLS; RBAC; explicit agent capabilities; idempotent resumable jobs; checksums; quotas; retention; audit records without secrets; and short-lived scoped downloads.

A customer-facing `/app/storage` surface should be complete—not a settings stub—with overview, connections, files, workspaces, transfers, policies, audit, and health. It requires loading/empty/error/degraded states, destructive confirmations, responsive and keyboard-accessible UX, real backend paths, adversarial tests, integration tests for S3 and SFTP, and multi-viewport visual QA.

## Capacity and scaling discipline

Size by **simultaneously active runtimes and jobs**, not registered customers. Reserve capacity for OS, Postgres, dashboard/control plane, filesystem cache, and emergency disk headroom before counting tenant capacity. Runtime unit ceilings are safety limits, not promised steady-state capacity; CPU commonly becomes the first bottleneck.

Start with one modest compute node plus off-box storage. Upgrade on measured thresholds (sustained CPU, memory pressure, local disk usage, queue delay, DB latency, OOM/swap), not customer count alone. After the practical vertical tier, split roles horizontally:

1. core/API/dashboard/Postgres;
2. tenant runtime nodes;
3. disposable build/development workers.

Avoid Kubernetes, managed databases, Redis, and load balancers until measured need justifies their fixed cost. Keep deployment automation provider-neutral.

## Provider evaluation

Compare the current checkout-visible total, billing commitment, CPU sharing/dedication, RAM, local NVMe, resize semantics, backup scope/retention, anti-DDoS, bandwidth, region, SLA, and migration constraints. Do not select from headline RAM-per-dollar alone. Re-check official sources immediately before purchase; prices and generations change.

Session research on 2026-07-20 found useful patterns, not permanent recommendations:

- OVH advertised inexpensive vertically resizable VPS tiers with NVMe, daily backup, anti-DDoS, and bandwidth included.
- netcup advertised higher-cost root-server tiers with dedicated EPYC cores, ECC RAM, larger NVMe, and same-generation upgrade support.
- AlphaVPS described storage VPS products as RAID-60 HDD with NVMe read cache: suitable for backup/archive capacity, not hot execution.

## Acceptance evidence

Do not call the design production-ready until a real upload/checksum/download/restore/delete path passes, interruption/resume is exercised, cross-tenant/path-escape tests pass, credential redaction is independently verified, backup restoration is drilled, and no unresolved P0-P2 remains.
