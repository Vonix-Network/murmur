# Fabric runtime and successor-freeze hygiene

Session-derived reference for multi-loader Minecraft candidates. Keep this as a reusable diagnostic/checklist, not as release evidence.

## 1. Distinguish packaged dependencies from development runtime dependencies

A release JAR can contain SQLite under `META-INF/jars/` and still fail in a Fabric Loom development boot with:

```text
NoClassDefFoundError: org/sqlite/JDBC
```

When that occurs:

1. Inspect the JAR for the embedded dependency.
2. Inspect the affected Fabric lane's runtime configuration.
3. Add the exact SQLite version as a bounded, non-transitive `runtimeOnly` dependency while retaining the packaging `include` dependency.
4. Apply the fix to every equivalent Fabric lane, not only the lane used for reproduction.
5. Rebuild every affected lane and rerun the actual platform runtime task.

Compile success, ZIP validity, and embedded-JAR inspection do not prove that the development runtime can initialize the database.

## 2. Use the platform task for activation proof

A common-module server task may start Minecraft without loading the platform-specific VSU mod. For activation evidence, use the platform task for the lane under test (`fabric`, `forge`, or `neoforge`). The readiness proof should include, as applicable:

- VSU/platform mod loaded;
- commands or listeners registered;
- VSU SQLite initialization/database readiness;
- outside-mod SPI or panel binding;
- Minecraft reaching its normal `Done`/ready line.

A planned timeout is acceptable only after the required readiness signals appear. A process exit code or a running process alone is insufficient.

## 3. Isolate disposable runtimes without creating false failures

When copying a lane into `/tmp` or another disposable root:

- copy sibling projects resolved by `settings.gradle` (for example, the shared `core` project) or preserve a verified local composite layout;
- use a unique loopback port;
- discover the effective game directory from the generated `latest.log` or explicit run configuration before writing `eula.txt` and `server.properties`;
- inspect the log and generated files from that directory;
- stop the process deliberately after readiness;
- remove the temporary world, logs, database, kits/configuration, and generated run directories.

Writing EULA/properties into the copied project root is not valid if Loom redirects the effective game directory to a nested path such as `common/run`.

## 4. Precondition the build host before quoting any ETA

Long Gradle/Loom candidates repeatedly exhaust the host, and the observed symptom is usually "the build is slow", not an error. Check host health *before* promising the owner a completion time, because a poisoned environment turns a few-minute build into an hour and the miss is visible to the user.

- **Orphaned build daemons hold the file locks.** Killing a parent shell that launched Gradle leaves the daemon running; several accumulated daemons then contend on the same caches and each build crawls. Before measuring, list the actual JVM processes and their ages, then terminate only the stale ones (older than the current run) rather than all of them. `--no-daemon` on the current invocation does not prevent older daemons from surviving.
- **Check memory and disk headroom as part of the precondition.** Concurrent JVMs plus a near-full disk produce timeouts that look like candidate defects. Reclaim space and memory first, then build.
- **A hung test is a candidate signal, not just a slow build.** If a suite stops producing results, take a thread dump of the test worker and read the stack: a spinning loop shows as a single thread with an implausible CPU time inside the code under test. Treat that as a defect to diagnose, and bound the suite with a wall-clock timeout so a hang fails fast instead of consuming the window.
- **Never leave an orphaned daemon behind when abandoning a run.** Stop the process tree deliberately; do not just kill the wrapper. Re-check for leftovers before the next authoritative build, and re-run the build after cleanup rather than trusting a result produced during contention.

## 5. Successor freeze checklist

After any source, test, metadata, dependency, build, or evidence change after a freeze:

1. Create a new candidate ID and explicitly name the immediately superseded pin.
2. Inspect the freeze script for stale suffixes, old evidence paths, and mismatched case in IDs.
3. Rebuild the required matrix and regenerate parent gates.
4. Recompute artifact hashes and the canonical pin/manifest digests mechanically.
5. Verify every referenced path exists and every recorded hash matches.
6. Exclude only proven disposable runtime output before freezing.
7. Run the stale-reference and candidate-drift scans.
8. Dispatch independent review only after the packet identifies the exact successor.
9. If any evidence is added or corrected later, supersede the prior verdict and obtain a fresh verdict; do not patch the old verdict in place.

A successful build or verifier result from before the final patch is provenance only. It cannot close acceptance for the successor candidate.

## 5. Report acceptance boundaries

Record Hermes acceptance separately from effect authority. Use an explicit pre-effect status such as `ACCEPTED_PRE_EFFECT_WITH_RESIDUALS` when appropriate, enumerate residuals, and preserve:

```text
EFFECTS=NOT_PERFORMED
```

Do not convert accepted candidate evidence into a claim of publication, push, deployment, installation, restart, live migration, or production health. Acceptance is a gate on the exact candidate, not authorization for an external effect.
