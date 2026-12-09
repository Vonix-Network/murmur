# Minecraft optimization and correctness review

Use this reference when a Minecraft mod, mixin companion, or C2ME-style replacement is claimed to have received a **full optimization and correctness review**.

## 1. Pin the actual review target

Record:

- canonical checkout path;
- branch and `git rev-parse HEAD`;
- `git status --short --untracked-files=all` output or digest;
- complete modified/untracked scope policy;
- Minecraft version, loader/build, mappings, and Java version;
- baseline artifact and current source candidate, if both exist.

A dirty checkout is a distinct candidate. Review the live current files in scope, and do not report an older accepted JAR as evidence for unreviewed working-tree changes.

Useful parent gates:

```text
git status --short --untracked-files=all
git diff --name-status
git diff --check
./gradlew test
./gradlew clean test build
jar tf build/libs/<candidate>.jar
sha256sum build/libs/<candidate>.jar
```

Run only commands appropriate to the repository and record skipped gates rather than implying they ran.

## 2. Build the coverage matrix before reading deeply

Use one row per feature family and assign a state:

- **reviewed** — source, tests, activation, and relevant runtime/bytecode evidence checked;
- **partially reviewed** — source and some tests checked, but runtime or call-graph evidence is missing;
- **intentionally excluded** — explicitly disabled or unsupported, with the exclusion gate verified;
- **unverified** — the code exists or is activated, but the required invariant has not been proven.

Minimum rows for threaded Minecraft systems:

- entrypoint, lifecycle, configuration migration, and defaults;
- mixin/ASM registration, side separation, refmaps, priorities, and compatibility gates;
- chunk ticketing, view distance, ticking/entity-ticking status, watch packets, and unload;
- chunk loading, generation, save serialization, async completion, failure, cancellation, and shutdown;
- executors, scheduler admission, lock ordering, worker affinity, queues, futures, and callbacks;
- lighting task admission, processing, retry, and executor shutdown;
- autosave, dirty state, save generations, unload saves, and close/flush ordering;
- worldgen status dependencies, neighborhood visibility, feature thread-safety, and cross-chunk writes;
- caches, pools, `ThreadLocal`s, allocation reductions, RNG/thread safety, and bound/eviction behavior;
- diagnostics, commands, crash reporting, and error propagation;
- tests, packaged resources, manifest metadata, and final artifact contents.

A review is not full while a high-impact row is only a suspicion or a source-only claim.

## 3. Review each asynchronous path as a state machine

For every submitted unit of work, write down:

```text
producer → admission/bound → executor/affinity → state mutation
         → success/failure/cancellation → dependent callbacks
         → retry/coalescing → cleanup/unpin/unload
```

Check all of the following:

- Is admission bounded, or can producers outrun consumers indefinitely?
- Does the bound cover queued work, in-flight work, retained payloads, and callbacks—not only worker count?
- Are repeated requests coalesced by key, and are stale requests removed after completion or cancellation?
- Do failures complete dependents exceptionally and release permits/locks/ownership?
- Can a callback enqueue more work without a limit or without a server-thread escape hatch?
- Does shutdown reject new work, drain or cancel pending work, propagate the first failure, and terminate every owned executor?
- Can a stale older completion clear newer dirty state or overwrite newer data?
- Are joins, `get`, `join`, or blocking mailbox calls reachable from the server thread?

Never infer safety from a fixed thread count. A single-thread executor with an unbounded queue still has unbounded retention.

## 4. Verify optimization semantics against exact vanilla behavior

For every overwrite or redirect:

1. Inspect the mapped 1.18.2 Forge runtime with `javap -c -p` or equivalent.
2. Identify every call site, not just the method declaration.
3. Compare the original and altered control-flow edge by edge.
4. Preserve side effects, ordering, exception behavior, thread affinity, and lifecycle callbacks.
5. Add a contract test for each changed invariant and an exclusion test for each intentionally disabled family.

Pay special attention to:

- `ChunkHolder` full/ticking/entity-ticking futures and status transitions;
- `ChunkMap.updateChunkTracking`, `prepareAccessibleChunk`, `playerLoadedChunk`, and unload processing;
- `ServerChunkCache.tickChunks`, natural spawning, entity iteration, and forced ticks;
- `DistanceManager` player/ticket updates and tracker replacement;
- `IOWorker`/region-file sequencing, flush, close, and disk-failure recovery;
- `ThreadedLevelLightEngine` mailbox scheduling and retry behavior.

A method name or source signature is insufficient evidence when a Mixin target has multiple overloads, invokes the method from several paths, or uses a mapped descriptor.

## 5. No-tick/view-distance review checklist

Treat no-tick view distance as a memory and semantics feature, not as a distant-LOD cache unless the implementation actually stores compressed representations.

Prove separately:

- what ticket level is added and which `FullChunkStatus` it produces;
- whether ordinary full `LevelChunk` objects remain resident;
- whether no-tick chunks are excluded from random block/fluid/entity ticking and spawning;
- whether block changes, lighting changes, watch packets, and entity visibility still reach accessible chunks;
- whether source ownership is reference-counted when multiple players share a source position;
- whether player movement, disconnect, dimension change, view-distance change, and reload remove exactly the right tickets;
- whether ticket admission/removal queues are bounded and drain under lag;
- whether `ChunkHolder`, `LevelChunk`, pending unloads, and save futures actually disappear after source removal;
- whether ordinary ticking chunks take a separate path from no-tick-only chunks;
- whether entity filtering and packet hooks allocate or scan on every tick even when no no-tick chunks exist;
- whether accessible-chunk packet callbacks are restricted to the transition that needs them and cannot duplicate vanilla tracking.

Test at least: zero no-tick chunks, one player, two players on one chunk, player movement across a boundary, disconnect/dimension change, view-distance shrink/expand, and severe-lag backlog. Unit map membership is not proof of runtime chunk unload.

## 6. Compatibility and configuration gates

If a helper accepts a version range, verify that it actually parses and enforces the range before enabling the module. A version range in a log message or method parameter is not a compatibility gate.

For every feature and companion:

- trace config default → migration → Mixin plugin decision → resource registration → runtime effect;
- test enabled, disabled, missing-mod, unsupported-version, and side-specific states;
- ensure disabled features do not leave hidden callbacks, fields, executors, or altered vanilla trackers active;
- verify `required`, `defaultRequire`, `expect`, and `require` values match the intended fail-open/fail-closed policy;
- reject coexistence with overlapping C2ME-branded behavior when the product is a standalone replacement, unless a separately reviewed compatibility contract exists.

## 7. Evidence and report rules

Use exact file:line evidence and classify each result:

- **confirmed defect** — the invariant fails directly in source, bytecode, deterministic test, or reproducible runtime;
- **conditional pressure point** — the mechanism can grow or regress under a named configuration/workload, but ownership or impact is not yet measured;
- **unverified hypothesis** — plausible explanation lacking the required runtime or artifact evidence;
- **external blocker** — missing crash artifact, unavailable runtime, dependency, or independent evidence.

For memory findings, separate Java heap retention, post-GC occupancy, allocation rate, direct/native memory, thread stacks, OS RSS retention, and intentional concurrency peak. RSS growth alone is not a Java heap leak.

End with:

```text
STATUS=<reviewed|partially_reviewed|blocked>
CANDIDATE=<path and digest>
COVERAGE=<matrix summary>
FINDINGS=<severity-ranked list>
EVIDENCE=<commands, paths, hashes, test results>
BLOCKERS=<exact missing proof>
EFFECTS=NOT_PERFORMED
```

Do not create a patch or replacement artifact from static suspicion alone. If remediation is requested, create a successor candidate, rerun fresh gates, and obtain independent review of that successor.