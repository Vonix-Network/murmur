# Minecraft companion deadlock-hardening and evidence pattern

Use this reference when a small Forge/Mixin companion mod protects a third-party or upstream entity method from off-thread world access, owner loss, or optional-loader absence.

## Scope boundary

- Treat confirmed deadlocks, confirmed null-owner crashes, unrelated mod exceptions, and later watchdog hangs as separate failure domains.
- Do not add an unrelated compatibility fix merely to create a new version. For example, a standalone Simply Swords/WildfireEffect companion remains separate from an Isle of Berk deadlock companion unless the owner explicitly changes ownership.
- If no second incident is reproduced, label the candidate as preventative hardening rather than claiming a new deadlock fix.

## Minimal implementation pattern

- Intercept the narrowest upstream method that can perform the unsafe block/chunk probe.
- Prefer a constant-time guard with no allocation, loop, global event listener, synchronization, background task, scan, or logging on the hot path.
- Preserve the normal server-thread path exactly; return the original result when execution is on the server thread.
- For server-side level access, prefer semantic server-thread identity (`ServerLevel.getServer().getRunningThread()`) over thread-name heuristics such as `startsWith("Worker-Main")`.
- Null-check the server reference and running-thread reference so the guard itself cannot create an early-lifecycle NPE. Treat a missing server/thread as an explicit fail-safe decision and verify that semantics with the candidate’s source review.
- Apply sibling hardening only when source/bytecode inspection shows the sibling method has the same unsafe access shape and the guard remains narrow. A structurally similar method is not proof of a production deadlock.
- Keep optional compatibility Mixins in a separate config with `required: false`; verify both dependency-present and dependency-absent packaged boots. The absent-target warning must be exact and expected, not a blanket allowance for all class-loading failures.

## Required inspection

Inspect the exact candidate source and the upstream/dependency bytecode for:

- target method names and descriptors after mappings/reobfuscation;
- every Mixin injection and its remap setting;
- direct block/chunk reads, pathfinding, navigation, entity scans, loops, allocation, locks, and thread assumptions;
- normal callers and whether they run on worldgen workers, the server thread, or both;
- optional target classes and config loading behavior;
- unchanged owner-present and player-triggered behavior.

Do not infer safety from source presence alone. The packaged JAR must be inspected and exercised.

## Candidate packet and Git identity

- Base the successor on the exact effective release tag, not a superseded local branch. When the tag is annotated, record both the tag name and `git rev-parse TAG^{commit}`; plain `git rev-parse TAG` may be the tag object.
- Pin the artifact bytes, source manifest, changed paths, build command, runtime roots/logs, and verifier packet before review.
- If a final source or metadata correction changes the candidate, issue a successor pin and rebuild. Prior artifact hashes, runtime logs, and verifier results are stale even when the correction appears null-safe or documentation-only.
- For self-hashing JSON pins, define the canonical digest as the compact sorted-key JSON with the digest field omitted and record the raw file SHA-256 separately.

## Runtime gates

At minimum, run these against the exact staged artifact:

1. Clean build/package gate.
2. Dependency-present dedicated-server boot to readiness and clean shutdown.
3. Dependency-absent negative boot for optional Mixins.
4. Matched baseline boot with the previous effective artifact and the same disposable stack.
5. Exact log checks for candidate discovery, intended Mixin application, worldgen worker activity where relevant, readiness, clean shutdown, and absence of unrelated fatal/linkage/injection/watchdog errors.
6. Artifact read-back: ZIP validity, metadata/version, required entries, forbidden-content exclusion, and SHA-256 equality between build and staged runtime JAR.

Use semantic log parsers. An intentionally missing optional target such as `nordmods.iobvariantloader.util.alt_navigation.AltFollowGoal` may be allowed only when the exact warning is expected and the server still reaches readiness; unrelated `ClassNotFoundException`, `NoClassDefFoundError`, or linkage failures remain blockers.

## Performance evidence wording

- Static review can establish that a guard is constant-time and low-overhead in structure.
- Matched startup timing is only smoke evidence. It does not prove MSPT, GC, allocations, entity-tick, worldgen, or in-world stress behavior.
- If MSPT/GC/in-world stress was not run, record it as unavailable and make no quantitative server-performance claim.
- A candidate can be accepted as a bounded preventative hardening candidate while remaining unpublished and undeployed; acceptance and release/deployment authority are separate records.

## Reusable evidence fields

Record:

- `confirmed_new_deadlocks`: `0` or an exact incident identifier;
- `preventative_hardening`: named methods and semantic guard changes;
- `artifact_sha256`, artifact size, exact candidate commit, dereferenced base commit;
- dependency-present, dependency-absent, and matched-baseline runtime log paths and hashes;
- `quantitative_mspt_gc`: `RUN` with measurements or `NOT_RUN`;
- `in_world_owner_loss_reproduction`: `RUN`/`NOT_RUN`;
- `concurrent_deadlock_reproduction`: `RUN`/`NOT_RUN`;
- verifier route, model, sandbox, reasoning setting, verdict, mutation claim, and raw verdict hash;
- effects: `NOT_PERFORMED` unless a separately authorized publication/deployment record exists.

The final report must distinguish: accepted candidate, effective published release, and live deployed artifact. Never collapse those states into “released” based on a local build or verifier acceptance.
