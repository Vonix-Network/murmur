# Dirty-tree static build and rollback guardrails

Use this reference when a production service or nginx serves artifacts directly from a working tree that also contains uncommitted source changes.

## Failure pattern

A normal frontend build may write directly to `admin-mui/dist/`. If that path is the active nginx root, the build is already a public effect. A later systemd restart does not mark the beginning of the frontend deployment. If the prior `dist/` was not captured before the build, an archive named `pre-deploy` can silently contain the new candidate instead of the rollback artifact.

The same distinction applies to backend source: a copy made after the candidate patch preserves the candidate, not the previous runtime file. Do not use a candidate archive as a rollback claim.

## Safe sequence

1. Read the active nginx root, systemd unit, PID/start time, and current tree/artifact identity.
2. Pin the accepted changed paths and candidate hashes. Enumerate dirty changes; do not mirror the whole repository.
3. Before any build, copy or archive the active static tree and exact backend files into a root-only, mode-0600 rollback directory. Verify archive readability and record tree/file hashes.
4. Build in an isolated staging tree or with an explicit staging output directory. Keep the active root unchanged until the candidate is hashed and the staged tree passes gates.
5. Compare candidate and prior tree digests. Give archives semantic names such as `admin-dist-prior` and `admin-dist-candidate`; avoid ambiguous `pre` names after an effect has occurred.
6. Atomically swap the staged static directory under the unchanged nginx root. Preserve ownership and modes, then verify the edge serves the new hashed asset.
7. Restart the backend only after source/migration backups, syntax/tests, and `nginx -t` pass. Verify fresh PID, active/running state, restart count, startup logs, migration ledger/schema, and user-path probes.
8. Record every effect and the exact rollback handles. Retain the prior static tree and database dump until owner cleanup authority.

## Recovery after an in-place build

If the build already wrote to the active root, do not pretend the operation was staged. Preserve the current candidate and label its archive `candidate`; search only independently verified prior releases/archives for the rollback tree. If no exact prior backend file exists, record `exact_pre_candidate_source_unavailable` and do not reconstruct it from `HEAD` when unrelated dirty runtime edits were already active. The deployment record should distinguish database/static rollback from backend-source rollback.

## Evidence minimum

- Candidate and prior static tree digests, with file counts.
- Public hashed asset SHA-256 equal to the local candidate asset.
- Database backup path plus `pg_restore --list` read-back.
- Exact changed-file hashes and accepted pin/review handles.
- Service PID/start time, active state, restart count, and current boot markers.
- Explicit note for any rollback domain whose exact prior artifact was not captured.
