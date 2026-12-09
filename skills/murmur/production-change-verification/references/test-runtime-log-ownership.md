# Test-side effects, log ownership, and delayed service failure

Use this reference when tests, verifiers, manual probes, and a systemd service share a source or runtime tree.

## Core rule

“Read-only” describes intent, not effect. A test can avoid changing source, database rows, or deployment state while still writing logs, lock files, SQLite state, caches, timers, or generated artifacts through imported production modules. If the test runs as a different user from the service, those files can later prevent the service from starting or from rotating its logs.

Before broad tests:

1. Read the unit's `User`, `Group`, `WorkingDirectory`, `ExecStart`, sandbox write paths, and environment-file location without exposing secrets.
2. Inspect the production logger and every runtime data directory used by imported modules.
3. Snapshot ownership, mode, size, and mtime for today's runtime files and record the pre-test Git/data-tree state.
4. Use an isolated test data/log destination or stub the production logger before the first runtime import. If isolation has not been proven, classify the test as potentially side-effecting.
5. Afterward, re-check ownership/modes/mtimes and unexpected files before reporting the run as read-only or the service as safe.

Do not “fix” this by hiding the writes in a redirected stdout file; the application logger may write independently.

## Verified Venary recurrence

On August 31, 2026, the Venary Admin continuation ran `npm test` (`node --test tests/*.js`) in `/var/www/VenaryService` as `root`. The package-wide tests imported production logging code and created/updated:

- `data/logs/combined-2026-08-31.log`
- `data/logs/error-2026-08-31.log`
- `data/logs/security-2026-08-31.log`

The files were `root:root` mode `0644`; the service unit runs as `venary:venary`. The same test run's output began at `06:29:18 UTC`, while the combined log was updated at `06:29:19 UTC`. The service remained up temporarily, then at `12:55:51 UTC` Winston failed to open the combined file with `EACCES`; systemd exhausted its restart burst by `12:56:01 UTC`. The backend listener disappeared and the public API returned `502`, while the static admin shell still returned `200`.

The Scheduled Actions candidate evidence separately identified the same unresolved side effect: Winston could write rotated files under `source/data/logs` during a test require. Treat that as an acceptance residual and production-risk finding, not harmless noise.

## Fresh read-only probes

Use the exact unit account and runtime path; do not print environment values:

```bash
systemctl show venary.service -p User -p Group -p ExecStart -p NRestarts -p ExecMainStatus
stat -c '%U:%G %a %s %y %n' /var/www/VenaryService/data/logs/*-$(date -u +%F).log
runuser -u venary -- test -w /var/www/VenaryService/data/logs/combined-$(date -u +%F).log
journalctl -u venary.service --since '<failure window>' --no-pager -o short-iso
ss -ltnp | grep ':3199\b' || true
```

Interpretation: failed service-account write access plus a journal `EACCES` naming the same logger path pins the immediate failure. Verify the user path separately; a static shell `200` does not prove backend/API health.

## Recovery boundary

Ownership repair and service restart are separate production effects. Preserve the affected files, repair only the known service-owned targets with a verified read-back, restart only under the applicable authority, and verify the fresh PID, restart count, expected listener, API route, readiness, and fresh service-owned log writes. A successful restart command or `active/running` state alone is not recovery proof.
