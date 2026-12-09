# Editable-tree deployment gate

Use this compact gate when a production service imports code directly from a working tree rather than an immutable release.

## Required checks

```bash
systemctl show <unit> -p ExecStart -p WorkingDirectory -p MainPID -p ActiveEnterTimestamp
systemctl cat <unit>
git status --short --untracked-files=all
git diff --name-only
git diff --check
systemd-analyze verify <unit-file>
```

Record the service's actual import root and compare it with the candidate root. Enumerate all dirty tracked and untracked paths, including files outside the intended feature. A clean candidate review does not authorize activation of unrelated dirty files.

## Decision

- **Scoped activation:** stage/copy only the reviewed candidate into an immutable release, then verify the service's runtime path points to that release before restart.
- **Whole-tree activation:** require explicit owner authority for every dirty path that the service can import, not merely for the named feature.
- **Neither:** leave the live service unchanged and report the exact blocker.

After activation, verify a new `MainPID`/activation timestamp, candidate-specific artifact identity, readiness, and related-error logs. Process-active alone is insufficient.

A full-suite failure caused by missing test dependencies is an environment gate failure. Do not relabel it as a candidate pass; either run the canonical environment with the dependency or record the blocked gate separately from passing focused tests.
