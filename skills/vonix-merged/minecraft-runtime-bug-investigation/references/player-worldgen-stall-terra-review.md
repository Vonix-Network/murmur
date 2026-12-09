# Player-loaded worldgen stall and Terra review reference

Use this reference for a modded Minecraft server that degrades during active multiplayer exploration, ends abruptly, and has no Forge crash report.

## Evidence matrix

| Question | Required evidence | Non-claim |
|---|---|---|
| Which build was live? | Exact log mod filename/version, candidate JAR metadata, candidate SHA-256 | Filename prefix is not a live-emitted hash |
| Was the relevant feature active? | Mixin application lines plus the plugin/config gate | Source presence alone is not runtime activation |
| Did the server stall? | Timestamped `Can't keep up`/MSPT lines and player movement/exploration context | Escalating lag is not proof of a specific terminal mechanism |
| What ended the process? | Watchdog/JVM/OOM/panel/Wings/container/host evidence across the last log line and restart | Abrupt log end is not proof of OOM, watchdog, native crash, or deadlock |
| Is a compatibility exception causal? | Exception stack, catch boundary, retry/latch behavior, later recurrence or thread dump | A caught warmup exception is not itself a proven process crash |
| Is source behavior responsible? | Exact method/redirect/executor/lock code mapped to live mixin evidence | Static risk is not runtime causation without thread ownership/profile evidence |

## Code-to-log checklist

1. Separate later startup failures from the earlier player-loaded interval. A startup `InvalidMixinException` may be a different build or a later restart attempt.
2. Verify the exact loaded JAR/version before discussing source. Hash the candidate artifact separately and state whether the live log emitted a hash.
3. For constructor-time async warmup, inspect:
   - submitted executor;
   - catch boundary;
   - generated/latch flag write timing;
   - companion-mod initialization state;
   - whether on-demand retries can escape the catch.
4. For worldgen threading, inspect:
   - stage-to-threading mapping;
   - `CompletableFuture` continuation executors;
   - redirects to inline executors or `Runnable::run`;
   - lock radius and pipeline admission/release;
   - mid-tick task polling;
   - feature-stage opt-in and actual live config.
5. Classify every claim as `proven`, `strongly supported`, `plausible`, or `rejected`. Reject “the log stopped, therefore OOM/watchdog/deadlock” unless independent evidence supports it.

## Reusable causal pattern

A strong but bounded diagnosis often has this form:

```text
player exploration / remote terrain
  -> active TH worldgen and structure work
  -> executor/continuation/lock contention or inline continuation risk
  -> escalating server-thread delay
  -> log ends before terminal cause is recorded
```

If a companion cache NPE occurs in an async warmup:

```text
constructor warmup
  -> companion cache not initialized
  -> caught NPE and failed warmup
  -> success latch remains false
  -> later retry remains possible
```

This proves a compatibility/order defect and retry opportunity. It does not prove that the NPE killed the server unless an uncaught later occurrence or matching runtime stack is captured.

## Staged repair matrix

| Stage | Change | Purpose | Required gate |
|---|---|---|---|
| 0 | Threaded worldgen off; mid-tick tasks off; threaded features off | Safe compatibility baseline | Full pack boot, no relevant TH mixins, clean stop |
| 1 | Constructor async warmup disabled or separately gated | Remove early companion-cache race | Stronghold lookup/generation after server-ready, no cache-null NPE |
| 2 | Keep inline executor and `Runnable::run` redirects off | Restore executor ownership | Server/worker stacks show no terrain body on server thread |
| 3 | Re-enable structural stages only | Isolate structure compatibility | Fixed-seed route, bounded queues/locks, no generation exceptions |
| 4 | Add terrain stages | Isolate noise/biome/surface/carver behavior | Matched MSPT and thread ownership evidence |
| 5 | Enable features last | Exercise arbitrary modded decorations | No feature exceptions or lag threshold breach |
| 6 | Enable mid-tick polling last | Test scheduling optimization separately | Controlled multiplayer-equivalent load with threshold captures |

Never combine several stage re-enables in the first retry; otherwise a recurrence is not attributable.

## Diagnostics before another player test

At sustained lag thresholds (for example 5s, 10s, and 20s behind), capture:

- server-thread and TH-worker thread dumps;
- ForkJoin active/running/queued work;
- scheduler pending locks, raw tasks, permits;
- pipeline occupancy and waiters;
- stage/status, target chunk, lock radius, and lock wait duration;
- generation completion/failure counts;
- GC, heap, CPU, disk I/O;
- warmup attempt/result and companion cache-null count;
- panel/Wings/container/JVM termination reason after abrupt stop.

Add rate limiting/cooldowns so diagnostics do not become the workload.

## Terra review contract

Send Terra an immutable candidate pin, exact log paths, exact source paths, and the owner’s known runtime facts. Require:

1. one-paragraph bounded verdict;
2. proven evidence table with exact paths/lines;
3. ranked causal candidates with counterevidence;
4. ranked repairs with file/method/config target and gates;
5. minimal staged test matrix;
6. unresolved questions and evidence needed to resolve them.

Pin `openai/gpt-5.6-terra` and the live configured provider. Verify the usage report contains the exact model and `completed=true` before calling the result Terra. If a provider override produces a model-not-found error, do not use that output; retry through the provider binding recorded in the active Hermes configuration and verify the successful usage record.

Terra is an advisory worker. It cannot accept the candidate, authorize production changes, or replace independent runtime verification.

## Incident-specific proven pattern

The 2026-08-20 Threaded Horizons review established the following reusable pattern:

- exact candidate: `threaded-horizons-mc1.18.2-0.1.0-alpha.5-3ee8739c495e`;
- live debug session applied TH worldgen and mid-tick mixins;
- ModernFix `StrongholdLocationCache` was null during TH async warmup;
- warmup caught the failure and the success latch remained false;
- server delay escalated to 23.411 seconds / 468 ticks while players reached remote terrain and TH workers continued worldgen/NPC work;
- the log ended without proof of the terminal process-loss mechanism;
- the safe repair order was baseline disablement, dedicated warmup gating, inline-path isolation, then one-family-at-a-time re-enable.

Treat those as a method pattern, not as evidence about another server or build.