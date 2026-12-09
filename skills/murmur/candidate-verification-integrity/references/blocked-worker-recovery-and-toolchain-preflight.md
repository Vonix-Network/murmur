# Blocked worker recovery and toolchain preflight

Use this reference when a delegated coding worker returns a report-only result, a blocked candidate, or a clean process exit without implementation evidence—especially for versioned Minecraft/Gradle repositories.

## Recovery sequence

1. **Normalize the worker result as candidate state, not completion.** A report-only commit, self-reported blocker, process exit `0`, or generated report is not implementation acceptance.
2. **Freeze the rejected candidate.** Read back `git status`, `HEAD`, tree, changed paths, and the report. Do not repair the rejected commit in place and do not dispatch an independent verifier against known-incomplete work.
3. **Compare against the original pin.** Confirm whether the worker changed source/build files or only evidence files. Preserve original dirty paths and source checkouts. If a source root advanced since pinning, exclude the drift or issue a successor pin explicitly; never silently take newer commits.
4. **Classify blockers from fresh evidence.** Separate source/architecture incompleteness from environment failures (toolchain, wrapper, cache, disk, network). Do not let a worker use an environmental failure as proof that the source migration is impossible.
5. **Create a successor candidate.** Start from the exact pinned baseline, carry forward only explicitly dispositioned pre-existing dirty work, and issue a new pin/digest. Strengthen the next brief with the missing executable requirement (for example: “perform a real source/build delta; do not return a survey-only report”).
6. **Prove the corrected setup in a disposable copy.** Run one representative baseline build with the exact JDK, Gradle, profile, cache root, and cwd that the successor will use. Only after the log contains the expected real build result should the implementation worker be restarted.

## Versioned Gradle/Minecraft preflight

Bind every command to its target lane; never use the host default implicitly.

```text
Minecraft 1.18.2 / 1.19.2 / 1.20.1 → Java 17
Minecraft 1.21.1                 → Java 21
Minecraft 26.1.2                 → Java 25; exact Gradle/ModDevGradle target
```

For multi-project Guardian-style builds, use the repository’s explicit profile (for example `-PbuildProfile=coreonly` or a named version profile) instead of a broad default that configures unrelated loader plugins. A successful core-only profile is only core evidence, not full matrix evidence.

Before a long build, verify:

- wrapper JAR exists and is usable, or use an explicitly approved installed Gradle distribution;
- Gradle distribution is compatible with the selected JDK;
- `JAVA_HOME` and `PATH` are bound in the command;
- `GRADLE_USER_HOME` and project `.gradle` are writable;
- the cache/build root is on persistent storage, not a small tmpfs;
- the selected profile configures only the intended cells;
- one representative baseline task returns a substantive result (`BUILD SUCCESSFUL` or a source-specific failure), not merely a launcher exit.

Do not “fix” missing wrappers by mutating the original checkout. Use the installed distribution in a candidate/disposable root or record the wrapper as a repository hygiene issue separately.

## Resource and storage checks

When a build reports `No space left on device`, inspect both the actual filesystem and the build path:

```bash
df -hT / /tmp
df -ih / /tmp
du -xhd1 /tmp | sort -h
```

Delete only task-owned disposable probe directories after confirming they are not active. Preserve source, candidate repositories, durable reports, runtime evidence, and unrelated hot work. Re-run `df` after cleanup and record actual before/after availability. Do not treat a full tmpfs as proof that the root filesystem is full.

## Evidence requirements

Record each preflight command with:

- exact cwd;
- exact `JAVA_HOME`, Gradle path, and profile/task;
- cache/build root;
- log path and exit code;
- substantive log result;
- whether the probe was a disposable copy or the successor candidate.

A corrected environment probe clears only the environment prerequisite. The successor still requires source-delta, deterministic build, artifact, runtime, parity, exact identity, and independent-verifier gates.

## Common failure distinctions

- Missing wrapper JAR: execution/setup blocker; not a source migration result.
- Broad Gradle profile triggering unrelated Fabric Loom configuration: profile-selection/build orchestration issue; narrow the profile.
- Unsupported class-file major during Groovy configuration: JDK/Gradle mismatch; bind the target JDK before retrying.
- `No space left on device`: storage/resource blocker; classify and clean only disposable task-owned paths.
- Successful compile of the original Architectury tree: baseline/toolchain evidence only; it does not prove native common extraction.
- Report-only worker commit: rejected candidate; create a successor and require implementation.
