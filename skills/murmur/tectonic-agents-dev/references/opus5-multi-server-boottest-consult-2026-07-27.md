# Opus 5 consult — multi-server + NFS boot testing (2026-07-27)

Source: Claude Code `--bare --model claude-opus-5` via Routera custom endpoint.
Status: consult only (candidate). Not acceptance / not deploy authority.
Oro summarized for owner; full text retained for implementers.

---

## A. Executive verdict

1. The blocker for MC-on-NFS is **metadata IOPS + hang semantics**, not player latency — so "no players join" does **not** make it safe. Boot is the single most metadata-heavy phase of a MC lifecycle (bundler/library unpack, world-gen spawn area, first region flush).
2. Verdict: **YES-WITH-CONDITIONS**, where the conditions push the world/job dir back onto **local NVMe scratch** and use NFS as a **read-only content-addressed input store + write-once artifact sink**. World dir living on NFS = **NO**.
3. A `hard` NFS mount in the boot path can produce uninterruptible-D-state java/rmtree, which starves `scratch_manager` concurrency slots and can cascade into the control plane. That is your top operational risk, above corruption.
4. Moving tenant homes to NFS converts independent per-tenant failure into **shared fate on 10.77.77.2** (today a SPOF). Acceptable only with explicit SLO + fail-closed placement gating.
5. Multi-server: the real unlock is **agent_hosts registry + pull-based job claim with leases/fencing**, not cross-host socket relay. Kill the relay design; use an outbound stream broker.
6. Implemented today: NFS mount, scratch manager, tenant units, Phase-1 same-host agent. Everything about multi-device placement, host registry, job claim, relay is **design-only** — do not schedule against it.
7. Do not trust a boot gate until it clears a measured flake budget (<0.5% false-fail over 200 runs) **and** ≥99% verdict agreement vs local-NVMe control runs.
8. Sequence: harden mounts + CAS artifact store (P0) → host registry + claim (P1) → multi-device placement/rebalance (P2).

---

## B. Multi-server improvement plan

| P | Item | Why | Effort | Depends-on |
|---|---|---|---|---|
| P0 | Separate NFS mounts by criticality (`homes`, `artifacts`, `backups`) with `_netdev`, `noatime`, `nconnect`, automount; **never** CP-critical paths | Contains blast radius; one degraded export ≠ total outage | S | none |
| P0 | I/O watchdog + deadline supervisor around every NFS-touching job (child proc, hard wall-clock, mount-namespace teardown, D-state detector) | `hard` mounts hang forever; protects scratch slots + CP | M | mount split |
| P0 | Storage canary prober per device (write/read/unlink + stat storm), p50/p99 metadata latency → `storage_devices.health` | Fail-closed needs a signal, not a guess | S | none |
| P0 | Content-addressed artifact store on NFS (`artifacts/sha256/…`), RO bind into jobs; **local** NVMe hardlink farm per compute host | Fixes "hardlink cache must be same FS" correctly; kills repeated NFS reads | M | mount split |
| P0 | Per-tenant quota + UID/GID map + idmapd domain pinning; `root_squash` on; per-tenant dataset/project quota on storage VPS | Doing this after tenants land is a migration, not a config change | M | none |
| P0 | Path-escape enforcement in code: `openat2(RESOLVE_BENEATH)`/realpath+prefix, `O_NOFOLLOW` | Stated invariant is currently trust-based | S | none |
| P0 | Boot-test harness v1 on **local scratch**, deterministic teardown + purge assertion | Gives you the gate now, without NFS risk | M | scratch_manager |
| P1 | `agent_hosts` registry: heartbeat, labels (nvme_free, cached mc versions, reachable devices), cordon/drain flags | Scheduling without capability data is guesswork | M | P0 prober |
| P1 | Pull-based job claim: DB row-lock lease + **fencing token**, agent-initiated outbound mTLS only, no inbound ports | At-most-once execution; no CP secrets on agents | L | agent_hosts |
| P1 | Replace cross-host socket relay with broker stream (WSS/gRPC, agent→CP); sockets stay local per host | Unix sockets don't traverse NFS; relay is a dead-end design | M | job claim |
| P1 | Per-device concurrency budget + admission queue | Concurrent boots collapse NFS tail latency → correlated false fails | S | prober |
| P1 | Backups via storage-side snapshots (ZFS/LVM), not tar-over-NFS from compute | Removes compute→NFS write storms; faster restore | M | storage VPS access |
| P1 | Per-mount + per-job I/O telemetry (`/proc/self/mountstats` RPC latency, job read/write/meta counts) | You cannot set gates without baselines | S | none |
| P2 | `storage_allocations` live: primary allocation, placement API, no-double-mount lease | Multi-device without a lease = world corruption | L | P1 |
| P2 | Compute drain/migrate: cordon → stop unit → ship local durable state → restart elsewhere | Live worlds are local-NVMe authoritative; needs explicit mobility | L | allocations |
| P2 | Multi-device rebalance (freeze window, rsync `--inplace`/send-recv, checksum, cutover, rollback) | Capacity growth without downtime surprises | L | drain/migrate |
| P2 | Second storage device for HA / de-SPOF homes | 10.77.77.2 down currently = all NFS-homed tenants down | L | rebalance |

---

## C. NFS boot-test verdict

**YES-WITH-CONDITIONS** — and the conditions invert the naive design.

**Hard conditions (all must hold):**
1. **Job working dir, world dir, and JVM temp are on local NVMe scratch.** NFS supplies inputs and receives outputs only.
2. NFS inputs are mounted **read-only**, content-addressed, verified by sha256 before use.
3. Hardlink jar cache lives on the **same local FS** as the job dir (never cross NVMe↔NFS — silently degrades to full copy).
4. Every boot job has a hard wall-clock deadline (e.g. 300s) enforced by a supervisor that can complete teardown **even if the mount is wedged** (lazy unmount / namespace drop / SIGKILL + reap).
5. Boot jobs run on the compute host's own scratch, with `scratch_manager` concurrency cap **and** a per-storage-device admission budget.
6. Storage prober health = green before job admission; degraded → refuse new boot jobs (fail closed), never queue-and-hang.
7. Artifact upload to NFS happens **after** the server reaches "Done (x.xxxs)!" or fails — write-once, small, sequential (logs, manifest, timings), never during the run.
8. Purge check asserts: zero residual job paths, no orphan `java` pids, no stale `session.lock`, scratch free space returned to baseline.
9. Gate verdict validity proven against local-NVMe control runs (see §E) before it can block a deploy.
10. Test boots and production tenant live environments remain physically separate paths and separate placements — no shared world dirs, ever.

**Anti-patterns (do not do):**
- World/region dir on NFS. Anvil writes are 4KiB-ish random + fsync-heavy; NFS close-to-open + RPC round trips make this pathological, and it's exactly what "Preparing spawn area" hammers.
- Paper/bundler library unpack onto NFS: thousands of small file creates = one RPC each. This is where boot times explode and where false-fails are born.
- Switching to `soft` mounts to "fix" hangs — you trade hangs for silent truncated writes/corruption. Keep `hard`; fix it with supervision.
- Sharing one job dir across hosts, or running two boots against the same home without a lease → double-mount, `session.lock` fights, world corruption.
- Unix sockets on NFS (`/run/tecton/...` stays local, always).
- mmap-dependent plugins/DBs (SQLite, LevelDB, H2) on NFS.
- Treating a red boot as "tenant broken" when the real cause was a storage tail-latency spike — poisons trust in the gate faster than any bug.

**Why the owner hypothesis is half-right:** correct that there's no tick-rate/player-latency SLA to protect; wrong that this removes the risk. The risk is metadata op volume, fsync semantics, stale locks, and uninterruptible hangs — all of which peak during boot and are *worse*, not better, without players.

---

## D. Reference architecture (ASCII)

```
┌───────────────────────── CONTROL PLANE — VonixWebserver (LOCAL NVMe) ──────────────────────────┐
│  Oro  |  Postgres  |  CP secrets  |  /run/tecton/tenants/<uuid>/hermes.sock (local only)       │
│  tables: storage_devices · storage_allocations · agent_hosts · tenant_runtime_placement         │
│  schedulers: placement (1 active compute, 1 primary storage) · admission (health + budgets)     │
└───────▲──────────────────────────────────────────────────────────────────▲─────────────────────┘
        │ outbound mTLS stream (agent-initiated; no inbound ports on agents)│
        │ job lease + fencing token ─────────────────────────────────────►  │ heartbeat, health, logs
        │                                                                   │
┌───────┴────────── COMPUTE HOST A ──────────┐   ┌───────────────── COMPUTE HOST B ──────────────┐
│ tecton-tenant@<uuid> (HERMES_HOME bind)    │   │ BOOT-TEST RUNNER pool                         │
│ LIVE MC WORLDS  ──► LOCAL NVMe  (authoritative) │ job dir  ──► /opt/tecton/scratch (LOCAL NVMe) │
│ scratch + hardlink jar cache (same FS)     │   │ hardlink cache (same LOCAL FS)                │
│ /run sockets (local)                       │   │ deadline supervisor + D-state watchdog        │
└───────┬────────────────────────────────────┘   └───────┬───────────────────────────────────────┘
        │ RO bind: artifacts (CAS)                       │ RO in / write-once out
        │ RW: profile homes, durable trees (quota'd)     │
┌───────▼────────────────────────────────────────────────▼───────────────────────────────────────┐
│                    VonixStorage NFS 10.77.77.2:/srv/vonix  (nfs4.2, hard)                       │
│  tecton/homes/<tenant>/        RW, quota + UID map, fail-closed                                 │
│  tecton/artifacts/sha256/…     RO, content-addressed jars/plugin sets/templates                 │
│  tecton/workspaces/<tenant>/   RW, cold/durable, non-latency-critical                           │
│  tecton/boot-reports/<job>/    write-once: logs, timings, manifest, verdict                     │
│  backups/  uploads/  archives/  (existing)          snapshots taken storage-side                │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
   NEVER on NFS: Postgres · /run sockets · scratch/hardlink source · live world region files
```

---

## E. Acceptance tests / metrics before NFS boots gate a deploy

| # | Test | Pass bar |
|---|------|----------|
| 1 | Metadata storm: 10k create/stat/unlink small files, NFS vs local NVMe | NFS p99 per-op ≤ 5ms **and** ≤ 3× local; else artifacts stay RO/CAS-only |
| 2 | Jar/bundler unpack wall time, NFS-input vs fully-local | ≤ 1.5× local median, ≤ 2× at p95 |
| 3 | **Flake budget**: 200 consecutive boots of a known-good pack at target concurrency | false-fail < 0.5%, zero unexplained fails |
| 4 | **Verdict validity**: same 200 artifact sets run on local-NVMe control | ≥ 99% agreement; zero "passes on NFS, fails local" |
| 5 | Concurrency curve: 1/2/4/8/16 simultaneous boots | define per-device max = knee × 0.6; p99 boot time flat below knee |
| 6 | Chaos — drop NFS link mid-boot (iptables) | job aborts ≤ 120s, no D-state survivors, cleanup completes, host stays schedulable |
| 7 | Chaos — storage VPS restart mid-job | no ESTALE leakage into tenant runtime; CP marks degraded; new admissions refused |
| 8 | Ungraceful kill → `session.lock` recovery | next boot on same path succeeds without manual intervention |
| 9 | Purge audit after every run | 0 residual paths, 0 orphan `java` pids, quota + scratch free space back to baseline |
| 10 | Quota exhaustion behavior | job fails fast with typed error; no partial world left; tenant unaffected |
| 11 | Multi-host contention: hosts A+B boot simultaneously against same device | no cross-job interference > 20% p99 boot-time inflation |
| 12 | Double-claim safety: two agents race one job | fencing token rejects the stale claimant, 0 double-executions |

Steady-state SLIs to keep after go-live: boot p50/p95/p99, false-fail rate (7d rolling), NFS RPC p99 per mount, D-state process count, scratch slot saturation, purge-failure count (must be 0).

---

## F. What NOT to change

- **Postgres, `/run` sockets, scratch, hardlink cache source → stay on local NVMe.** Non-negotiable.
- **Live MC worlds stay on local NVMe as primary disk.** The historical "not recommended" call is correct.
- Keep the mount `hard` (nfs4.2). Do not "fix" hangs with `soft`/`intr` cargo cult.
- Keep invariants: one active compute placement, one primary storage allocation, no CP secrets on agent hosts, fail-closed on storage down.
- Keep tenant identity as-is (`tecton-tenant@<uuid>`, HERMES_HOME, local socket) — don't refactor identity while adding hosts.
- Don't couple the boot gate to tenant deploys until §E #3 and #4 pass.
- Don't build cross-host unix-socket relay. Don't share `/run`. Don't put SQLite/LevelDB/H2 on NFS.
- Don't auto-migrate placements on a single health flap — require sustained degradation + human/Oro-approved drain.

---

## G. Top 10 next steps for Oro / implementers

1. **Split the mounts** (`homes` / `artifacts` RO / `backups`) with `_netdev`, automount, `noatime`, `nconnect`; assert CP-critical paths are local via a startup preflight that refuses to boot if violated.
2. **Ship the storage canary prober** → `storage_devices.health` (latency p50/p99, metadata op time, capacity, quota headroom). Fail-closed admission hook in the scheduler.
3. **Wrap every NFS-touching job in a deadline supervisor** with D-state detection, lazy-unmount/namespace teardown, and guaranteed scratch-slot release. Alert on any survivor.
4. **Build boot-test harness v1 on local scratch only** — deterministic teardown, purge assertion, typed failure taxonomy (jar-fetch / unpack / world-gen / plugin / watchdog / timeout / storage).
5. **Stand up the CAS artifact store** on NFS (`artifacts/sha256/…`, RO bind) + per-host local hardlink farm; verify hashes pre-run.
6. **Enforce quotas + UID/GID map + idmapd domain + root_squash** on `tecton/homes` before any additional tenant lands there; add path-escape enforcement (`openat2 RESOLVE_BENEATH`).
7. **Run the §E battery**, publish the numbers, and only then allow NFS-input boot jobs to gate deploys. Keep the local-NVMe control arm running as a permanent canary.
8. **Implement `agent_hosts`**: heartbeat, labels, capacity, cordon/drain — with a real, non-design-only schema and an Oro CLI to cordon a host.
9. **Implement pull-based job claim** (DB row-lock lease + fencing token, agent-initiated outbound mTLS, no CP secrets on agents); replace the socket-relay design with a broker stream.
10. **Then, and only then**, activate `storage_allocations` multi-device placement with a no-double-mount lease, and write the drain/migrate + rebalance runbook (freeze window, checksum, cutover, rollback) before de-SPOFing storage.

**Design-only reminder for planning:** items 8–10 have zero production code today. Do not commit dates to tenants against them.
