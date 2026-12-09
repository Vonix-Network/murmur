# VonixGuardian semantic-audit route pattern

Use for parent-orchestrated VonixGuardian post-release semantic audit leaf routes under `.hermes/waves/<wave>/`, especially when the route asks whether a vX.Y.Z fix remains semantically correct rather than asking for code changes.

## Workflow

1. Treat the route as leaf/read-only unless the contract explicitly says otherwise. Do not patch source/tests/config/docs; write only the assigned report path.
2. Read the wave contract, intent index, and fan-out plan before source inspection. They define the route scope, report path, allowed commands, and whether targeted tests are permitted.
3. Collect intent evidence from the route's named docs/changelog/tests, then inspect the implementation call chain with `path:line` citations.
4. For mirrored loader-cell command contracts, search all cells for the same structural shape and cite representative cells plus any structural all-cell test that enumerates the fleet.
5. Use targeted test commands only. For VonixGuardian core-only routes, prefer:
   ```bash
   ./gradlew -PbuildProfile=coreonly :core:test --tests <TestClass> [--tests <OtherTestClass> ...]
   ```
   This keeps verification scoped to core and avoids unrelated loader-cell configuration. If an unprofiled targeted command configures unrelated loader cells and fails before tests run, retry with the core-only profile and report the unprofiled failure as verification context, not as a route finding.
6. The assigned report should include:
   - exhaustive files opened/scope inspected,
   - commands and exit codes,
   - an empty/no-actionable findings row when clean,
   - a "Verified clean" section with semantic evidence for each route subclaim,
   - PASS/CONCERN/FAIL and a one-sentence bottom line.

## Pitfalls

- Do not count transient Gradle loader-plugin configuration errors as semantic defects unless they directly affect the audited route.
- Do not stop at existing tests passing; the user asked for semantic audit, so show intent → implementation → coverage alignment.
- For exact replay/undo-style routes, verify both command wiring and lower-level query/compiler preservation of ID filters; command-only grep is necessary but not sufficient.
