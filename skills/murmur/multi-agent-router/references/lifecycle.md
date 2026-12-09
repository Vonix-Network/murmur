<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Lifecycle

1. Inspect live state and preserve unrelated dirty work. Trace the caller through the actual effect boundary before choosing file ownership; a configuration module alone may not own the operation that needs repair.
2. Pin scope, base/candidate identity, allow paths, toolchain, gates, and authorities. Include staged changes and hashes of allowlisted untracked source/tests; `git diff HEAD` alone omits new files. If a required effect module was excluded, preserve the old attempt and issue a successor scope instead of asking the worker to violate its allowlist.
3. Dispatch one bounded worker in the approved route and workspace.
4. Observe a real startup/API/tool event; a PID, spinner, empty log, or startup line is not progress evidence.
5. Quiesce each source writer before freezing its input; hash files while archiving and verify them again afterward, refusing a snapshot if the source changed. Include committed deltas and allowlisted untracked source/tests, exclude build trees and runtime fixtures, and bind each archive to its baseline and manifest. Integrate deltas against the common baseline rather than overlaying whole shared files. Snapshot creation alone does not establish a coherent candidate. Record candidate status and scoped hashes, and run parent-owned gates.
6. Read the diff and artifacts yourself; verify every claimed file and test.
7. Assign the independent verifier when the risk/profile requires it.
8. Record acceptance separately from effect authority.
