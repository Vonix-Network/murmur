# Multi-storage + multi-host placement (Tectonic Agents)

Owner doctrine (2026-07-27): VonixStorage is a **shared filesystem backend for other services**, not backups-only. Tectonic Agents must be operable and scalable with:

1. tenant user profiles / limited homes on remote storage devices
2. multiple remote storage devices later
3. Hermes tenant runtimes across multiple VPS/dedicated servers

Prefer live mounts and repo contracts over this file when they disagree.

## Live substrate (current)

| Role | Live fact |
|---|---|
| Compute host | VonixWebserver / servercheap (control-plane + current tenants) |
| Shared FS mount | `/mnt/vonix-storage` → NFS `10.77.77.2:/srv/vonix` |
| Existing use | backups, uploads, archives |
| Tenant home (code default) | `/opt/tecton/tenants/<slug>` = `HERMES_HOME` |
| Runtime identity | unit `tecton-tenant@<uuid>`; socket `/run/tecton/tenants/<uuid>/hermes.sock` |
| Agent-host package | Phase-1 local/same-host ready; remote host registry Phase-2 |

## What remote storage is good for (and not)

### Good on NFS / remote block-backed FS

- Tenant **profile homes**: memory, skills, config templates, small state, logs (bounded)
- Durable workspace snapshots, uploaded packs (as objects or staged trees)
- Artifact staging, KB corpus cold copies, backup checkpoints
- Limited per-tenant quotas with project/user trees under a storage root

### Keep local NVMe (or co-located block)

- PostgreSQL / WAL
- Active control-plane + dashboard binaries
- **Minecraft game runtime** (worlds, region files, random small I/O, server process CWD)
- Bounded **scratch** for modpack build/test (`/opt/tecton/scratch`) and content-addressed jar cache when hardlinks matter
- Unix domain sockets under `/run/tecton/tenants/<uuid>/`
- Anything that needs hardlink farms across cache↔job dirs on one filesystem

### Minecraft remote-storage myth, corrected

Older rule: "don't run Minecraft **on** remote storage" still stands for the **live game process and world random-I/O**.

With full access to a storage VPS you *can* still:

- store **user profile homes** and limited durable trees remotely
- stage packs/artifacts remotely
- run Hermes agents whose working set is mostly text/config/state

You should **not** point a live Paper/Forge world directory at high-latency NFS as the primary disk without measuring IOPS/latency and accepting lag/corruption risk. Runtime binaries + world = local; profiles/homes/artifacts = remote-capable.

## Tiered path model (scale-ready)

Use **logical roots** and **placement records**, never hardcode a single mount forever.

```text
storage device (storage_id)
  └── root mount (e.g. /mnt/vonix-storage, later /mnt/vonix-storage-b)
        └── tecton/
              ├── homes/<tenant_uuid_or_slug>/     # durable HERMES_HOME payload
              ├── workspaces/<tenant>/...          # optional durable trees
              └── artifacts/<tenant>/...           # or S3-compatible cold tier

compute host (host_id)
  ├── /opt/tecton/tenants/<slug>   # either real dir OR bind/symlink to storage home
  ├── /opt/tecton/scratch          # local bounded FS only
  ├── /opt/tecton/cache            # prefer local same-FS as scratch
  └── /run/tecton/tenants/<uuid>/  # always local runtime sockets
```

### Recommended split for Hermes tenant homes

| Subtree | Placement | Why |
|---|---|---|
| `memories/`, `skills/`, `config.yaml`, `state/`, small plugins | remote home root (NFS or bind) | durable, multi-host movable |
| `logs/` | remote or local rotate; cap size | durable audit vs I/O |
| `secrets/`, `runtime.env` | host-local mode 0600 **or** encrypted remote with strict perms | never world-readable; prefer local on agent host |
| scratch job dirs | local scratch FS only | ENOSPC containment + hardlinks |
| MC test instance CWD | local scratch only | world random I/O |

## Placement registry (product contract)

When multi-device / multi-host lands, control-plane owns placement. Do not invent ad-hoc path edits per host.

### Tables (Phase-2 shape)

```text
storage_devices
  id, name, kind (nfs|block|s3|sftp), mount_or_endpoint_meta,
  capacity_bytes, status, priority, created_at

storage_allocations
  tenant_id, storage_device_id, root_prefix, quota_bytes,
  status (active|draining|readonly)

agent_hosts
  id, name, base_url_or_relay, status, capacity_slots,
  labels (region, cpu class)

tenant_runtime_placement
  tenant_id, agent_host_id, unit_uuid, hermes_home_path,
  storage_device_id, status (desired|active|draining)
```

### Invariants

1. **UUID unit, slug home** remains: systemd `%i` = tenant UUID; home path may live under a storage root but still resolves as `HERMES_HOME`.
2. **One active compute placement** per tenant runtime (or explicit multi-replica design later — default = single active).
3. **One primary storage allocation** per tenant home; secondary devices only for overflow/archive until migration tools exist.
4. Control-plane never stores storage credentials in git; agent hosts never receive `DATABASE_URL` / `TECTON_KEK` / Stripe.
5. Cross-tenant path escape is structurally impossible: every path is `root_prefix + tenant_id/...` with traversal rejection.
6. Quotas are enforced (project quota, `xfs_quota`, or userspace reaper) — soft limit alone is not enough at scale.

## Provisioning flow (scale path)

### Phase-1 (today, single host)

1. `provision.py --slug … --uuid … --apply` creates local `/opt/tecton/tenants/<slug>`.
2. Unit drop-ins pin `HERMES_HOME`, `BindPaths`, socket under UUID runtime dir.
3. Optional operator bind-mount:

```bash
# example shape only — do not run without placement decision
mkdir -p /mnt/vonix-storage/tecton/homes/<slug>
# rsync or seed templates, then bind:
mount --bind /mnt/vonix-storage/tecton/homes/<slug> /opt/tecton/tenants/<slug>
```

Keep `/run/tecton/...` local. Keep scratch local.

### Phase-2 (multi storage device)

1. Register `storage_devices` (mount present on agent hosts that need it, or gateway worker).
2. On tenant create: pick device by free capacity + affinity → write `storage_allocations`.
3. Provision home at `root_prefix/homes/<tenant_key>/`.
4. Agent host bind/mount that path to the canonical `HERMES_HOME` expected by unit drop-ins.
5. Quota pin + health probe (`runtime_health.py --home … --strict`).

### Phase-3 (multi compute / Hermes across VPS)

1. Register `agent_hosts` + host tokens (hashed at rest).
2. Pull worker claims provision/start/stop jobs (see `docs/external-agent-host.md`).
3. Chat path: either co-locate runtime with CP **or** authenticated reverse tunnel so CP still dials a local socket path — do not ship SSH private keys in repo.
4. Drain: mark placement draining → stop unit → ensure home on shared storage is consistent → start on new host with same storage allocation.

## NFS / multi-host operational rules

- Mount options: prefer `hard,noatime,nfsvers=4.2` (tune after measure); document `_netdev` in fstab on every agent host that needs homes.
- **UID/GID map**: tenant OS users (`tectonic_<slug>`) must resolve consistently or use numeric ownership strategy + shared idmap. Mismatched UIDs across hosts = silent permission failure.
- **Locks**: Hermes SQLite/state and editor lock files on NFS need testing; if flaky, keep `state.db` on local disk and sync durable exports to remote home.
- **Hardlinks**: `scratch_manager` hardlink farm requires cache and job dir on **same filesystem**. Never put scratch cache on a different NFS export than job dirs.
- **Outage behavior**: if storage device is down, tenant units fail closed (health preflight), control-plane reports degraded placement — do not invent local empty homes.
- **Backup**: remote home ≠ backup. Still snapshot/restic off the storage VPS on a schedule.

## Quotas and "limited storage homes"

Per-tenant limits should be product-visible (plan tier) and host-enforced:

1. **Allocation record** `quota_bytes` in control-plane
2. **Filesystem project quota** when available (best)
3. Userspace enforcement: du + refuse writes / reaper for oversized logs/artifacts
4. Dashboard shows used/limit; soft warn before hard fail

Default product posture: small durable home (config/memory/skills), large blobs via artifact/object tier with TTL.

## What is NOT ready yet (honest)

| Capability | Status |
|---|---|
| Local single-host provision + units | implemented |
| Bounded scratch + reaper + link farm | implemented |
| External agent-host package + pull worker skeleton | Phase-1 code |
| `agent_hosts` CP registry + job claim product path | Phase-2 / not ready |
| Multi `storage_devices` + automatic placement | design (this doc) — not coded |
| Cross-host socket relay | design only |
| Live MC worlds on NFS as primary disk | **not recommended** |

Do not claim multi-VPS chat/runtime is production-ready until registry + relay/co-location + placement migration drills pass.

## Operator checklist — stay ready to manage scale

1. Inventory mounts: `findmnt -T /mnt/vonix-storage`, free space, export health.
2. Keep tenant list + unit state: `systemctl list-units 'tecton-tenant@*'`.
3. Never put secrets in storage trees world-readable; inspect structurally.
4. New storage device: add mount on all relevant agent hosts, register device, drain test one tenant home migrate.
5. New compute host: install agent-host package, mount storage roots, register host, provision one canary tenant end-to-end.
6. Measure before vertical/horizontal buy: concurrent active runtimes, CPU, mem, disk, queue delay — size by **active** load, not registered users (`references/cost-scalable-storage-and-deployment.md`).
7. Preserve scratch isolation on every compute node independently.

## Pitfalls (session-learned)

- Do not treat “Minecraft can’t run on remote storage” as “nothing durable may live on VonixStorage.” Homes/profiles ≠ world I/O.
- Do not hardcode a single mount forever; multi-device requires `storage_devices` + allocations before path edits.
- Do not put scratch/cache on a different FS than job dirs — hardlink farm breaks across devices/exports.
- Do not invent empty local homes when NFS is down; fail closed and surface degraded placement.
- Tenant game-server SFTP (`docs/ssh-sftp-design.md`) is a different effector path from VonixStorage NFS homes.
- Remote home ≠ backup: still restic/snapshot the storage VPS.

## Related

- Repo: `docs/storage-architecture.md` (scratch budget)
- Repo: `docs/external-agent-host.md` (multi-host runtime)
- Repo: `docs/ssh-sftp-design.md` (tenant game-server SFTP effectors — different from VonixStorage)
- Repo: `docs/multi-storage-multi-host-placement.md` (short product contract)
- Skill: `references/cost-scalable-storage-and-deployment.md`
- Skill: `references/storage-enforcement-scratch-zone.md`
- Skill: `references/runtime-uuid-unit-and-sol-p1.md`
- Skill: `references/vonixwebserver-fresh-reset-and-external-agent.md`

## Opus 5 consult (2026-07-27)

Full ranked multi-server plan + NFS boot-test verdict: `references/opus5-multi-server-boottest-consult-2026-07-27.md`.

Headline: boot-test **YES-WITH-CONDITIONS** — world/job on **local NVMe scratch**; NFS = RO CAS inputs + write-once reports. World dir on NFS = **NO**. Multi-server unlock = `agent_hosts` + pull job claim + stream broker (not socket relay).

