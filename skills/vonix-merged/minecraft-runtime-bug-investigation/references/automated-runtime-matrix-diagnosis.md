# Automated runtime-matrix diagnosis

For distributed Minecraft modpacks, a development lane such as Java 17 is a reproducible reference, not a universal user prerequisite. Test the actually available Java majors and Forge versions through a bounded disposable harness.

## Required harness behavior

- Hash exact candidate/dependency JARs and effective configs.
- Launch isolated Forge runtimes with cloned worlds.
- Capture runtime identity, mod discovery, logs, stderr, exit markers, thread dumps, and JFR where supported.
- Trigger thread dumps when save exceeds a threshold; enforce a hard timeout.
- Compare FastQuit's waiting UI with the underlying server save producer.
- Use mod removal only for attribution A/B, never as a proposed workaround.
- Classify each runtime as supported-reference, supported-candidate, unsupported, or unknown.
- Require manual owner testing only after automation identifies the final user-visible case.

## Minimal matrix

1. Full stack.
2. Full stack without the suspected save-path mod.
3. Full stack without the suspected companion.
4. Full stack without FastQuit to separate UI from save ownership.
5. Runtime-version comparison for each available Java/Forge combination.

Do not disable required behavior in the candidate merely to make a runtime pass. Any code repair requires fresh parent gates and exact independent review.