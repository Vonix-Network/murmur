# Minecraft performance candidate gates

Use this matrix for a separate performance companion to an existing Forge/Fabric/NeoForge mod.

## Scope and target

- Create a sibling workspace and distinct mod ID/artifact; do not merge deadlock, safety, compatibility-adapter, or performance behavior.
- Read the deployed control before implementation. Record its version, artifact hash, runtime/config identity, and resource snapshot; a newer source or artifact is not live merely because it exists.
- Inventory every existing Mixin/helper before editing and classify allocations, repeated lookups, cache growth, lifecycle invalidation, side separation, and behavioral boundaries. Choose the smallest bounded change supported by that audit.
- Inspect the exact upstream bytecode before choosing mixin selectors and shadow fields.
- Query the current upstream release state. If discontinued or superseded, pin the exact version under test and record the re-audit requirement.
- Bind Minecraft, loader, Java, upstream-mod, library, side, artifact path, size, SHA-256, and complete new-file manifest in one successor pin.

## Cadence/scan patch review

- Test interval `1` as an upstream-cadence baseline.
- Phase work by stable entity identity (UUID or equivalent); never synchronize a large entity population to the same tick unless that is the intentional design.
- On skipped activation, clear every state field that upstream continuation/stop code can observe, including target/partner/look-at references.
- Inspect and test null, stale-state, successful subsequent activation, completion, and lifecycle paths.
- Confirm injection is limited to the intended method. Explicitly verify that continuation, start, stop, tick, navigation, breeding, and other execution methods are not changed unintentionally.
- Treat defaults above `1` as behavioral changes requiring responsiveness/AI regression evidence, not merely tuning knobs.

## Parent gates

1. Clean build with the pinned Java toolchain.
2. Deterministic pure-policy fixture.
3. ZIP integrity, duplicate-entry check, metadata, manifest, refmap, mixin declaration/package bidirectional check, and absence of unrelated fix/adapter classes.
4. Exact packaged-JAR runtime with the pinned Java version, exact upstream jar, readiness, mod discovery, mixin application, and clean shutdown.
5. Recompute artifact and runtime-copy SHA-256 after all final edits.

A prior runtime log is invalid after any source, test, documentation, metadata, or packaging edit; issue a successor pin.

## Performance evidence

Do not call a candidate a performance improvement from build success, startup, `Done (...)`, mixin application, a heap-size experiment, or a cadence arithmetic test. Compare the deployed control and candidate on the same hardware/JVM, world, entity population, workload, warm-up, duration, server flags, and measurement method. Change one suspected variable at a time; for retention/cache experiments, run the predeclared conservative pair before considering a larger bound. Capture:

- MSPT/tick-time distributions: median, p95, p99, maximum, and watchdog/deadlock outcomes;
- CPU and allocation attribution where feasible;
- heap/RSS, GC frequency/pause, and retained-object behavior where feasible;
- scan/query counts or profiler attribution for the patched path;
- responsiveness/behavior checks for the affected AI paths;
- repeated runs with raw samples and variance reported.

Report package/runtime correctness, behavioral compatibility, measured RAM/CPU evidence, and release readiness separately. If workload measurements or lifecycle tests are missing, independent review may clear bounded package/runtime correctness but the candidate remains `BLOCKED` for performance and release claims.

## Matched comparison procedure

1. Freeze the exact cell matrix before launch. Pin the candidate/config identity, supporting JAR closure, Minecraft/loader/Java lane, heap/JVM flags, fixed seed/world, workload population, warm-up, sample duration, loopback ports, and evidence root. Change only the named patch or setting between cells.
2. Stage every cell into a fresh disposable root. Record the exact staged artifact/config hashes before launch; never let a base runtime, prior world, active mod directory, or stale log become an implicit control.
3. Exercise the same workload in every cell and collect separate RSS, heap, CPU with its denominator, GC event/pause data, direct tick/MSPT samples, workload completion counts, readiness, clean-stop, and post-stop listener evidence. Save raw samples and per-cell logs before removing the runtime.
4. Build the aggregate only after reading back all raw result files. Validate that every cell is present, the candidate/config identity matches the matrix, workload counts agree, fatal markers are empty, clean shutdown passed, and comparison ports are closed. If aggregation fails after valid cells completed, repair serialization and rebuild from raw evidence; do not rerun valid workloads merely to recreate a summary.
5. Parse direct comparison/harness logs for ordered measurement windows. If multiple logs are concatenated for fatal-marker scanning, deduplicate repeated measurement lines or use one canonical log for numeric results; otherwise the same `/forge tps` response can be counted several times.
6. Interpret one repetition as preliminary. Report per-cell raw windows and variance/replicate count, keep memory, CPU, GC, tick time, compatibility, and release readiness as separate dispositions, and recommend repeated randomized cells before any quantified release claim.

A host-wide process scan is a separate safety check, not a comparison result. Match a process by exact PID lineage, working directory, runtime root, and port before attributing it to the matrix; leave unrelated listeners untouched and record the distinction explicitly.

## Review disposition

Report separately:

- package/runtime correctness;
- behavioral compatibility evidence;
- measured performance evidence;
- candidate defects and residual blockers;
- unavailable user/client evidence;
- owner effect authority.

Acceptance never authorizes deployment, publication, upload, restart, or production mutation.
