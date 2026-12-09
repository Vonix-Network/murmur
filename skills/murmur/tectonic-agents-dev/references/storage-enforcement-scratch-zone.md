# Storage enforcement — modpack/build testing can never fill the disk

Landed `3d095a1` (2026-07-13). The problem: the Developer + Server-Manager agents
build/test modpacks and mods on the VPS before shipping, and the host is a **hard
193 GiB** (plan says "200GB"; `df` shows ~193 GiB usable, no upgrade path). Naive
per-test full copies of Minecraft + Java + 150–400 mod jars = ~15 GiB/test and the
disk fills. This subsystem makes testing physically incapable of filling it.

## The disk budget (193 GiB usable, conservative)
```
OS + Postgres + control-plane + dashboard + other services  ~50 GiB  (reserve, never touched)
tenant HERMES_HOMEs (/opt/tecton/tenants/*)                 ~20 GiB  (small: profiles/memory/skills, NOT bulk)
SCRATCH ZONE (/opt/tecton/scratch, own quota volume)        ~60 GiB  (testing lives ONLY here)
hash mod-cache (shared, LRU, content-addressed)             ~25 GiB  (dedup across ALL tenants)
headroom / logs / margin                                    ~38 GiB
Cold artifacts / backups / KB corpus  -> EXTERNAL S3-compatible object storage (provider-agnostic), NOT on the VPS
```

**Homes vs scratch (owner doctrine 2026-07-27):** durable tenant profile homes may live on VonixStorage NFS (`/mnt/vonix-storage/tecton/homes/...` bind-mounted to `/opt/tecton/tenants/<slug>`) with quotas. That does **not** move scratch or the hash cache off local NVMe. Scratch + hardlink cache must remain on one local filesystem per compute host. Live MC world CWD stays local. Full placement: `references/multi-storage-multi-host-placement.md`.

## The core insight (the real fix, not "delete more")
Most of a modpack instance is SHARED + immutable: Minecraft jar, Java runtime, and
the mod jars (immutable by `(project, version)`). So the design is **shared-store +
hash-cache + LINK-FARM**: cache each jar/MC/Java ONCE by sha256, and each test
instance borrows them read-only via hardlink (symlink fallback) instead of copying.
Per-job REAL usage drops to ~2–3 GiB (just the pack's configs + the throwaway world
it generates while booting), not 15. The launcher-style "every instance gets its own
full install" is the trap we explicitly avoid — it's how the CurseForge/Modrinth
desktop launchers waste disk; hosting panels + CI use the link-farm pattern instead.

## The three guarantees (all proven by pytest, tmp-base, no root/mount needed)
`tenant-runtime/scratch_manager.py`:
1. **Guaranteed cleanup** — `ScratchJob` is a context manager; the job dir is
   `shutil.rmtree`'d in `__exit__`/`finally` so it runs on normal exit AND on
   exception. Tests: `test_cleanup_on_normal_exit`, `test_cleanup_on_exception`,
   `test_slot_released_even_when_body_leaves_files`.
2. **Concurrency cap** — a filelock/counting-lock in the scratch base blocks the
   (N+1)th job (start N=2 on 193 GiB); freed even when the body raises. Tests:
   `test_concurrency_cap_blocks_n_plus_one`, `test_cap_frees_after_exception`.
3. **Disk-guard** — refuses to START a job when free space under the scratch base is
   below a threshold (so a queue never overruns the quota). Tests:
   `test_disk_guard_refuses_under_threshold`, `test_disk_guard_allows_above_threshold`.
Cache helpers: `cache_path(sha256)` (sharded), `link_into(job_dir, cached)` uses
`os.link` (hardlink → NO copy) with symlink fallback. Tests prove no-copy
(`test_link_into_hardlinks_no_copy`, `..._symlink_fallback_still_no_copy`).
`from_env` reads overrides so tests point at a tmp base instead of `/opt/tecton/scratch`.

## Belt-and-suspenders reaper (survives a killed job)
`infra/scripts/scratch-reaper.sh` — `rm -rf`'s job dirs older than a TTL, SKIPS dirs
with an active `.lock`/heartbeat, logs what it purged, has `--dry-run`, and is
**fail-safe**: refuses to run if the scratch base is missing/unset (won't `rm` a bad
path). Scheduled by `infra/systemd/tecton-scratch-reaper.{service,timer}` every 15m.
Verify: `bash -n scratch-reaper.sh` + a `--dry-run` against a missing base must print
the refuse-to-run guard, not delete anything.

## Where the agents plug in
The **Developer agent** (and Server-Manager modpack ops) MUST wrap every build/test in
a `ScratchJob` — never write test artifacts loose under `HERMES_HOME` or `/tmp`. The
finished artifact leaves the sandbox via the `artifacts` signed-expiring-link channel
or the trust-gated SFTP effector; the scratch dir is purged in `finally`. This is the
storage half of the "mods/testing files NEVER persist beyond active testing" owner rule.

Full design doc in-repo: `docs/storage-architecture.md`.

## Related
- Live VPS disk reclaim (when the host is ALREADY near-full for other reasons —
  Docker/containerd, stale build scratch, game-server volumes) is a separate skill:
  `vps-disk-cleanup`. This reference is about the DESIGNED-IN bound; that skill is
  about triaging an existing overflow.
