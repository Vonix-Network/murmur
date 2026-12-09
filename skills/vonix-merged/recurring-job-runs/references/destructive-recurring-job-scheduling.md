# Scheduling a destructive recurring job

For jobs whose run can stop a service, replace data, rotate backups, or migrate state. The
SKILL.md carries the rules; this file is the reference implementation shape and the
reconciliation table.

## Trigger architecture

```
  weekly timer ─┐
  boot trigger ─┼─▶  RECONCILER (one gate)  ─▶ claim?  ─▶ executor (agent or pipeline)
  hourly tick  ─┤        │
  agent cron   ─┘        └─ ledger + OS lock + capacity guards
```

Every trigger calls the reconciler. None of them calls the work directly. That single
choke point is what makes "several triggers" safe; without it each trigger is an independent
way to start the job a second time.

The reconciler holds an **OS-level lock** (an `O_EXCL` file carrying the owner PID, with stale
reclaim by liveness check) and a **durable ledger**. The lock makes overlap harmless; the ledger
makes a repeat launch impossible even across a reboot.

If the work itself already has its own atomic lock and an interrupted-run hard stop, keep both:
scheduler-level exclusivity protects the launch, the job's own lock protects the work.

## Ledger

Minimum columns, one row per occurrence:

| field | why |
|---|---|
| `occurrence_key` (unique) | the SCHEDULED period label — the duplicate defence |
| `scheduled_utc` | when it was due, not when it ran |
| `state`, `state_version` | current position; version guards lost updates |
| `run_id` | correlates logs, artifacts and alerts |
| `detail` | the refusal reason or failure stage |
| `updated_utc` | staleness detection |

Plus an append-only `events` table (occurrence, timestamp, kind, payload) so a disputed run has
a history rather than a single mutable row. Write the transition **before** its side effect when
ambiguity would be dangerous.

## Reconciliation by phase

| phase reached before the interruption | correct reconciliation |
|---|---|
| preflight / capacity check | nothing was touched — verify service is healthy, mark aborted, do not replay blindly |
| countdown started, service not yet stopped | confirm live state; a countdown alone is harmless |
| service stopped, backup not yet verified | restore service first; the backup does not exist yet |
| backup created and verified | safe: nothing is destroyed, the retained backup is the fallback |
| mid-transform (trim/download/rewrite) | restore service on unchanged data, quarantine partial output, alert |
| deployment begun | **rollback boundary** — inspect target identity; a restart does NOT undo a partial replace |
| deployed, boot verified | complete the remaining steps (rotation, verification) only after a real acceptance check |

Never delete a stale-looking lock or phase file and simply rerun. Record the evidence, perform
the phase-specific recovery, and require an explicit reset.

## Guards — placement and set

All of these run **before the countdown**, because after the first stop the job has already
changed the world it was trying to protect:

- available RAM (a heap cap is not process footprint — a `-Xmx2G` JVM needs meaningfully more)
- free disk on the actual working volume, with headroom above the job's own hard gate
- AC power where the host is a laptop
- reachability + credentials for every external dependency (control API, transfer endpoint)
- the remote service's current state, so "already stopped" is not mistaken for "healthy"
- whether the retained backup pool has room for this cycle's artifact

Each guard should be a pure read. Test every refusal by injecting a failed check and confirming
**no countdown, no stop, no write** occurred.

## Retention and cleanup as a stage

The remote/retained copy is usually the authoritative backup; local working data is disposable.
That makes cleanup part of the run, not an afterthought:

- delete bulk local artifacts (download, extraction, packaged output) after final verification
  or after a verified safe failure
- keep small durable evidence: logs, manifests, hashes, ledger rows
- size the free-space guard from the measured concurrent peak (download + extracted + package can
  coexist), plus margin for filesystem overhead
- if a periodic preflight requires N GiB, the operating threshold must be N + measured peak + margin,
  or the job will pass one week and refuse the next

Long-path or read-only-file deletion failures must not be allowed to wedge the job: use a
long-path-safe deletion method and verify the freed-bytes delta.

## Observability

Record per run: occurrence key, run id, phases with timestamps and durations, artifact sizes and
hashes, the retained backup identifier, service state at start and end, and the final
classification. Distinguish at minimum:

- `SKIPPED_CAPACITY` — guard refused, nothing touched
- `MISSED` — window expired without running
- `FAILED_SAFE` — aborted before any destructive step, service verified healthy, data intact
- `ROLLED_BACK` — prior state restored and verified
- `DEGRADED` — outcome or data integrity uncertain; this is the one that pages a human

A local monitor cannot alert while the host is off; if absence of a run must itself alert, that
check has to live somewhere that stays awake.

## Acceptance is not an exit code

Before declaring success: the retained backup exists and is identifiable; downloaded and produced
artifacts match their manifests/hashes; the transformation is confirmed against its own rule;
the deployment matches the package; the service reports running **and** answers an application-level
check; expected files/locations exist; rotation left the required backup available; and stability
is observed for a fixed period after boot. Exit 0 is supporting evidence only.

## Implementation order

Each step is gated by a check, not by hope.

1. **Baseline** the job's phases, its destructive boundary, measured peak disk and RAM, and the
   service's verification behaviour — one instrumented non-destructive run.
2. **Create the identity and directories**: least privilege, state and scratch outside any synced
   folder, ACLs verified with `icacls` (or equivalent).
3. **Build the ledger and reconciler**; prove exclusivity by firing every trigger at once and
   asserting exactly one claim and at most one worker.
4. **Register the scheduler** with wake/catch-up settings, `MultipleInstances=IgnoreNew`, and the
   missed-run policy; export the XML back as the authoritative definition.
5. **Bind the agent** (if the executor is an agent) to an allow-list of actions: preflight, run,
   inspect phase, safe restart, rehearsed rollback, log, alert.
6. **Secrets** into protected storage, key ACLs restricted, redaction on captured output, and any
   previously exposed credential rotated.
7. **Add the guards** and test each refusal for side-effect freedom.
8. **Rehearse interruption** at every phase, especially either side of the destructive boundary.
9. **Prove rollback** on a clone/test target: restore the retained backup, boot it, compare known
   identity/content. Do not enable unattended production work before this passes.
10. **Run one supervised cycle**, then review measured peaks after several cycles and raise
    thresholds from data rather than guesses.

## Anti-patterns

- A single trigger as the only scheduler when the host sleeps or is switched off.
- Several independently launchable trigger paths into the same destructive work.
- Assuming wake timers can power on a shut-down machine; `StartWhenAvailable` is a catch-up aid,
  not a guarantee.
- Deleting a stale lock or phase file to "unblock" a run.
- Continuing past a failed capacity guard because the previous week passed.
- Rotating or discarding the only retained backup before the new state is verified.
- Reporting "world/data unchanged" because the service restarted.
- Keeping the full working set locally between cycles.
- Secrets or working data in a cloud-synced folder.
