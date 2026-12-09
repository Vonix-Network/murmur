# Nested and shared-parent cleanup guard

Use this procedure when a deletion target is a project tree, review tree, build workspace, or generated evidence spread across shared parents such as `/tmp`, a multi-project work directory, or a worker workspace.

## Exact allowlist

1. Enumerate every candidate as an absolute path with type, byte count, owner/workspace identity, and disposition.
2. Treat top-level name matches as discovery only. Convert them into an explicit path allowlist before mutation.
3. Never delete a shared parent merely because it contains a project-named child. Delete only the exact project child or file set that was approved.

## Hot/shared-parent gate

Immediately before deletion, check every enclosing directory—not only the candidate itself—for process CWDs, active workers, scheduled references, and systemd/nginx wiring. If any live process has CWD inside a shared parent, fail closed for nested project files in that parent. Do not kill or restart the process to force cleanup; report the blocker and PIDs.

Shared Hermes control-plane ledgers, skills, profiles, and unrelated sibling-project work are protected by default. Deleting a project's source or evidence does not authorize deleting reusable procedures or shared orchestration state.

## Residual scan

After the first deletion pass, re-scan the original roots and all nested shared parents for:

- product markers and case variants;
- old artifact names and compiled archives;
- project-specific logs, pins, manifests, and review evidence;
- nested wave/build/runtime directories that were not immediate children of the original target.

Any residual is a new candidate set: run a fresh process/reference check, create a new exact allowlist, and delete only non-conflicting entries. A clean check of the initial allowlist is not proof of complete cleanup.

## Retained remote copy

When the owner retains a remote release/source snapshot, read back its authoritative URL, tag, release state, and asset count after local deletion. Explicitly report that the remote effect was untouched.

## Reporting

Report deleted path count, apparent bytes, observed `df` delta, exact residual blockers, blocking PIDs, and a left-untouched list. Never claim complete cleanup while nested residuals or active-parent blockers remain.