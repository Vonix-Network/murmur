# Fresh source-versus-runtime audit

Use this reference for read-only production migration/remediation audits where historical candidate evidence may no longer match the live tree.

## Identity matrix

Record both identities separately:

- **Runtime:** systemd unit, active/substate, user/group, working directory, executable, main PID/start time, and redacted environment-file path.
- **Candidate/source:** repository HEAD/branch, tracked modifications, untracked count, exact changed-file hashes, generated artifact hashes, and the revision used for tests.

`systemctl active`, a healthy liveness endpoint, or a successful local build proves only one narrow property. It does not prove source parity, deployment parity, migration completion, readiness, rollback, or remediation acceptance. Dirty or untracked-heavy trees are not whole-tree deployment candidates; verify only an explicitly bounded file set.

## Historical finding revalidation

1. Bind every prior P0-P2 claim to its original commit/hash and artifact identity.
2. Compare those identities with the current HEAD, working tree, generated output, service unit, and runtime.
3. Mark the historical claim stale on any mismatch.
4. Rerun the affected gate against the exact current candidate.
5. Never carry forward a historical pass summary by topic alone.

A bounded remote metadata probe may establish reachability and redacted service state only. It cannot establish candidate parity or migration completion without exact remote identity/read-back.

## Test interpretation

If syntax or module-load validation fails, stop acceptance at that blocker. Report the exact file:line/error and separate static tests that passed from runtime tests that could not load. Never average partial passes into migration or remediation acceptance.

## Safe report fields

Include exact commands, exit codes, candidate/runtime hashes, modified/untracked scope, test scope, stale historical evidence, migration staging state, rollback evidence, and blockers. Do not include secret values, private tenant payloads, or credential-bearing URLs.
