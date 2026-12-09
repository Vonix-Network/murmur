# Container memory and OOM forensics (modded MC behind a panel)

Depth for the case where a modded server "crashes" with no crash report. Sequence, in order.

**If the report says `OutOfMemoryError: unable to create native thread`, stop here and use
`references/native-thread-exhaustion.md` instead.** That is not a heap problem: the heap can be a third
full, and the fix ordering is different (the mod's single-threaded config escape hatch ships before any
JVM flag). Everything below is about heap exhaustion, kills, and retention.


## 1. Classify the stop before explaining it

A cut-off log is not a crash. Test three things on the exact window:

- `crash-reports/` empty, and no `Exception in server tick loop`, no `Stopping server`, and the final line ends mid-message at the **same log rate** as the minutes before it -> the JVM was killed externally (SIGKILL): kernel OOM, panel stop, or host action.
- Compare the last ~60 timestamp deltas. A constant rate up to the cut = instant kill. Widening gaps (5 s -> 30 s -> 65 s) before the cut = GC thrash / heap exhaustion death spiral. Record which one it is; they point to the same fix but mean different things.
- `max-tick-time=-1` in `server.properties` (and ModernFix `mixin.feature.integrated_server_watchdog=false`) means no watchdog will ever write a crash report. Say so explicitly, otherwise the absence of a report is read as "nothing was wrong".

Auto-restart 5 s after the cut is normal on managed hosts and confirms a kill, not a hang.

### Pulling the killed session's log for local analysis

The panel API hands out a signed URL per file; fetch it and then the URL itself:

```
GET $PANEL/api/client/servers/$ID/files/download?file=%2Flogs%2F<name>.log.gz   -> {"attributes":{"url": ...}}
```

Send a `curl`-like `User-Agent` on both legs (see §5). Two things to expect rather than diagnose:

- **`logs/latest.log` is still being appended**, so downloading it ends with `curl: (18) end of response
  with N bytes missing` and a truncated tail. That partial file is exactly what you want — take the end of
  it. Do not retry in a loop chasing the missing bytes.
- Rotated `*-N.log.gz` snapshots from the provider can overlap in time and their ordinals are not always
  chronological, so do not build a timeline from the file numbering. Trust the timestamps inside the file;
  `/crash-reports` being empty plus a mid-line cut is the evidence, not the rotation metadata.

## 2. Read the launch command before reasoning about memory

```
curl -s -H "Authorization: Bearer $KEY" -H "Accept: application/json" \
  "$PANEL/api/client/servers/$ID" | jq -r .attributes.invocation
```

Pterodactyl Java eggs commonly ship `-Xms128M -XX:MaxRAMPercentage=95.0` and nothing else. The JVM then sizes its heap at **95% of the container**, i.e. it is entitled to grow past what the cgroup can hold once metaspace, code cache, Netty direct buffers and GC structures are added. The kill arrives as SIGKILL with no Java-level evidence. Setting an explicit `-Xmx` below the cap is the fix; `MaxRAMPercentage` is ignored once `-Xmx` is present.

Also check `limits.oom_disabled` in the server object: `false` means the kernel is allowed to kill the process.

## 3. Sample memory at 10 s, and separate burst from creep

A single-sample jump of several GB is **burst allocation**, not a leak. Both defects can exist at once and need different fixes:

| Observation | Defect | Lever |
|---|---|---|
| memory jumps multiple GB inside one 10 s sample, dies at the cap | burst: parallel worldgen / structure generation | worker parallelism, pregeneration, explicit `-Xmx` so GC runs before the wall |
| steady sawtooth with a rising floor over hours (e.g. 14 -> 23 GB) | retention: something holds objects it never releases | find the holder in a heap summary, evict it |

Only conclude OOM when the pre-death peak reaches the configured cap (a peak of 32.01 GB against a 32768 MB limit is proof). A kill at 28 GB against a 32 GB cap is not OOM; look for a panel stop or host action instead.

**Report plateau and burst separately.** A staircase curve has no single GB/hour: quoting the average over a window that contains one step produced contradictory "2.1 h to cap" and "154 h to cap" readings in successive monitoring messages. Give the plateau rate (\\~0 GB/h while idle), the burst magnitude (+3 GB in 5 min on player join), and how many bursts of the observed size would reach the cap. Never present a linear time-to-cap derived from a step function as a forecast.

Use `scripts/pterodactyl-crashwatch.py` (same skill) to run this unattended: 10 s samples, kill/restart detection, and it pulls the just-rotated session log plus debug log into a timestamped evidence directory on each kill.

#### Capture mid-ramp, not only at the kill

Evidence fires only on death unless the watcher also samples the moment memory crosses a band. Most bursts do not kill, and those are the cheap samples. Wire the recorder so that on each threshold crossing (e.g. 24 / 28 / 30 GB, hysteretic, one capture per crossing) it immediately downloads `logs/latest.log` **and** `logs/debug.log`, keeps the last few hundred non-spam lines of each, and writes a template-namespace tally of the debug log beside them. That single artefact turns "it spiked" into "these 141 templates were loading when it did", and it survives the kill that follows.

Add a turbo snapshot tier: while memory is above a high-water mark (e.g. 20 GB) snapshot the log every 30 s instead of every 5 min, so the spike has a timeline rather than one point. Keep the slow cadence otherwise — a dense snapshot ring on a 10 s loop fills disk for no benefit.

The panel's own metric refreshes roughly every 20 s, so 10 s samples duplicate values. Treat a jump between adjacent samples as "inside ~20-40 s", never as a 10 s ramp, and do not compute GB/s from it.

## 4. Heap summary without a heap dump

A 20 GB `.hprof` is not worth moving. `/spark heapsummary` produces a class histogram that uploads itself:

1. `send_console_command` -> `spark heapsummary` (needs console approval; do not substitute a full heap dump).
2. Read `config/spark/activity.json` on the server — it records `{"type":"Heap dump summary", "data":{"value":"https://spark.lucko.me/<key>"}}`.
3. The raw payload is `https://bytebin.lucko.me/<key>` (`application/x-spark-heap`, protobuf, usually uncompressed). The viewer URL itself returns HTML.
4. Parse without a schema: top-level field 1 is metadata, repeated field 2 is one entry per class. Each entry is `[index (varint), instances (varint), shallow bytes (varint), className (string)]`. Summing instances and shallow bytes per class gives the histogram; grep the class names for the subsystem under suspicion.

What the numbers mean for modpacks: `byte[]` and `Object[]` dominating by *instance count* is allocation churn from chunk generation and is normal. A class with **hundreds of thousands to millions of instances** and a plausible owner is the retention defect.

Confirmed on 1.20.1: vanilla `StructureTemplateManager.structureRepository` never evicts. A pack with many multi-piece structures ends up holding hundreds of templates and millions of `StructureTemplate$StructureBlockInfo` for the life of the JVM. Treat "N templates resident" as a first-class suspect in any modpack memory question, and bound it (LRU on `get()`, or clear past a threshold) before recommending more RAM.

Cross-check the holder against `debug.log` `Using cached upgraded version of <template>` lines: distinct template ids there ≈ resident template count.

### Attribute a burst to a mod by tallying template namespaces

Retention has a holder; a burst has a **trigger**, and the trigger is usually one mod's structure set. Tally the namespaces in the last few minutes before the kill:

```
grep "Using cached upgraded version" debug.log | tail -120 \
  | grep -o "version of [a-z_0-9]*:" | sort | uniq -c | sort -rn | head -8
```

A single namespace dominating that window names the culprit mod (a stronghold-overhaul mod supplied 40 of the templates in every burst observed). A single namespace dominating that window names the **trigger set**, not the bytes: a stronghold mod supplied 40-80 templates in every burst, while the bursts themselves were 6-16 GB. Templates are MBs, so report the tally as attribution of *what was loading*, and keep the magnitude question open (chunk sections, block state palettes, entity spawns, datafixer upgrade cost) until a profiler answers it. Never let "namespace X topped the tally" become "X causes the crash".

Also count distinct vs total lines: if the counts are equal, **every** load is a first touch, not a re-read — which is the whole mechanism below.

**Restarts arm the burst.** These caches are per-JVM, so after every restart the first player into a region pays for all of its templates again. That is why kills cluster 40 min - 2 h after boot instead of on a schedule, and why "it was fine for hours" proves nothing. Check it directly: distinct templates touched in the final 3 minutes versus distinct templates in the whole session. When 77 of a session's 111 templates land in its last three minutes, the burst is a cold-cache first-touch event, and no retention policy can prevent it — only an explicit `-Xmx` (so GC collects mid-burst), fewer parallel workers, or pregeneration does.

Concrete parallelism levers on a 1.20.1 pack: `config/fastchunkgen.toml` `globalExecutorParallelism` (defaults to a value far above core count — 30 workers on a 14-core box was observed) and `threadedWorldGen.allowThreadedFeatures`. Halving worker count shrinks the simultaneous peak without slowing single-player exploration much.

#### Capture the burst before it kills the JVM

A burst that ends in SIGKILL destroys in-memory profiler state: spark buffers samples and uploads only on stop, so a long `spark profiler start --alloc --timeout 900` started before the spike produces **nothing** when the process dies — the sample is lost and `config/spark/activity.json` gains no new entry. Two rules follow:

- **Short window, auto-upload, sized below the burst-to-kill latency.** Kills observed here landed 40-60 s after the allocating minute began, so a 90 s profile died with the JVM and uploaded nothing (twice). Use ~45 s, and grade the attempt by `config/spark/activity.json`: a new `Profiler` entry is data; a `Profiler (live)` entry means it was still running when the JVM died, i.e. no data — never report that as a captured profile.
- **Trigger on the precursor, not the symptom.** The burst announces itself with a CPU spike first (observed: ~1400% CPU on 14 cores, then +15.7 GB of RSS inside one minute). Have the watcher fire the profiler when CPU crosses roughly 7 cores per 10-cores-of-host while memory is already elevated but below the cap (e.g. `cpu >= 700 and 15 <= mem <= 30`), debounced ~10 min. Waiting for the memory band means the profile starts when there is no headroom left.
- **Do not start a profiler into an already-critical window.** Adding profiler overhead at 13.8 GB and high CPU on a `MaxRAMPercentage=95` heap accelerates the kill and yields no data. If memory is already above the band ceiling, take a heap summary instead (it forces a GC and returns a histogram) rather than a profiler.

The profiler is the only instrument that names the allocating call site; the template-namespace tally and the heap diff only narrow the suspect. When console access is approval-gated, say which evidence class you are missing instead of presenting inference as attribution.

### One histogram is not a leak diagnosis — diff two

A single snapshot only tells you what exists. Take a second `/spark heapsummary` on the **same JVM**
(confirm `resources.uptime` grew and did not reset) 60-90 minutes later and diff the two histograms per
class (instances and shallow bytes). Interpretation rules:

- **A class that doubles over a session is the leak.** Two summaries are what turn "444 templates"
  into "444 -> 885 in 88 min, +1.4M block infos" — a rate you can extrapolate and a number the fix can
  be graded against.
- **A shrinking count exonerates a suspect.** Chunks going *down* (`LevelChunk`, `ChunkHolder`) while
  the suspect grows rules out chunk leaks and entity leaks in one comparison; say so explicitly rather
  than leaving them as "possible".
- Benign movers that look alarming: `jdk.internal.vm.FillerElement[]` (free-space bookkeeping),
  `SavedTick` (scheduled ticks in loaded chunks), `ConcurrentHashMap$TreeNode` growth (hash collisions,
  usually single-digit MB).
- Compare RSS with the histogram total. A multi-GB gap between process RSS and reachable objects means
  expanded-but-unreturned heap, which is why a `MaxRAMPercentage` heap stays parked near the cap and the
  next burst has nowhere to go. Note that a heapsummary itself forces a full GC and will drop RSS by a
  GB or two — do not read that drop as the leak being fixed.
- Save the pre-fix numbers to a small JSON baseline (`StructureTemplate`, block-info count, `LevelChunk`,
  uptime, RSS) so the post-fix run is graded apples-to-apples: the success criterion is the leaking class
  staying **flat**, not merely smaller.

### Bounding the provider: soft references before count caps

Check what the pack's other mods already do to the same class before adding machinery. ModernFix exposes `mixin.perf.dynamic_structure_manager` (default **true**) and `mixin.perf.cache_upgraded_structures` in `config/modernfix-mixins.properties` — verify their live values first. With `dynamic_structure_manager=false` the vanilla manager is untouched and a companion mixin has no priority race to lose; leaving it true means two mods replace the same field and ordering is unproven.

Preferred fix order, cheapest and least invasive first:

1. **Soft values** — replace the repository with a GC-reclaimable view rather than a size cap. `@Shadow @Final @Mutable` the field and assign `CacheBuilder.newBuilder().softValues().build().asMap()` to it. The result is still a `Map`, so vanilla's `computeIfAbsent`/`remove`/`clear` keep working; under heap pressure the GC drops templates and the next lookup re-reads from disk. This converts a hard OOM kill into a few extra reads and needs no per-entry policy.
   - **Swap point:** in the constructor (`@At("RETURN")`) on a single version you have mappings for; **on the first lookup** (`@Inject` at `@At("HEAD")` of the repository accessor, guarded by an identity check against the view you installed) when the same source must cover several Minecraft versions. The constructor signature is the part that changes most between 1.18/1.19/1.20/1.21, so the lazy swap is what makes one source tree portable. Cost is one extra reload of the first template.
   - **Target class renames per version**, so do not assume one mixin covers all: 1.18.2 is `structure.templatesystem.StructureManager` (accessor SRG `m_163774_`), 1.19+ is `StructureTemplateManager` (`m_230407_` on 1.20.1). The annotation processor failing with `Unable to locate obfuscation mapping for @Inject target <name>` is the signal that you targeted the wrong class or method for that version — it is a mapping error, not a code error.
2. **Optional LRU count cap** — only if steady-state size still matters; keep it configurable and default it off (`0 = no cap`) so the soft-value behaviour is the shipped default.
3. Avoid writing a conditional Mixin plugin/mod-presence gate to solve an overlap that a one-line existing config toggle already resolves.

Prove the swap happened instead of inferring it: log the replacement once at install (`...[LPP] repository replaced with soft-value cache (com.google.common.cache.LocalCache)`) and expect that line in the boot log next to `Mixing <Mixin> from <config> into <target>`.

#### An installed log filter is not a working log filter

For per-tick spam, `LoggerContext.addFilter(...)` is a trap: it attaches to the Configuration, which filters **configuration events, not log events**. It reports success and drops nothing. Install on the root `LoggerConfig` (`ctx.getConfiguration().getRootLogger().addFilter(f)`) *and* on every appender (`appender instanceof Filterable -> addFilter`), then `ctx.updateLoggers()`; log the appender count so the boot line proves the wider install.

Grade it by absence: emit one startup probe line that matches the first configured pattern. The pass condition is "install line present at boot **and** probe line absent from every log file". A flat dev world cannot validate a filter aimed at another mod's tick loop — that mod never ticks there, so only the live server catches the no-op.

### Splitting the cache patch out of a pack-specific companion jar

When a pack already ships its own perf jar that bundles the structure-cache patch, you can hand the owner a manager-free build for A/B testing without the source tree:

1. Unzip the released jar into a scratch directory.
2. Remove the mixin's entry from the jar's mixin JSON `mixins` array, delete its `.class`, and delete its node from the jar's refmap JSON.
3. Repack with Python `zipfile` walking the directory (`zip` is not guaranteed present, and `carton`-style tools reorder entries).
4. Verify by re-reading the produced jar: count of entries matching the removed class name is **0**, the JSON array length dropped by exactly one, `META-INF/mods.toml` still present.

A mixin-config plugin that references the removed mixin by name only via `shouldApplyMixin(...)` is inert once the entry is gone — check the plugin bytecode for the name, but do not delete the helper. **Do not relabel the result with a version number you do not have** (e.g. calling a derivative of 1.3.8 "2.8.9"): a stripped jar is a test artifact, and a release build must come from source or from the real artifact.

## 5. Answering "can this be fixed without more RAM?"

The honest answer is no, not guaranteed — and say so. What is available is a small set of levers whose *effect* is deterministic even when uptime is not. Rank them by what they deterministically change, not by optimism:

| Lever | Deterministic effect | Limit |
|---|---|---|
| Explicit `-Xmx` well under the container cap | The cgroup wall becomes unreachable: the failure class "silent SIGKILL" is gone, replaced by GC pauses or a legible `OutOfMemoryError` with a crash report | Converts the failure mode; does not guarantee uptime |
| Swap near-zero -> several GB | The same burst has somewhere to go: stall and a slow save instead of a kill | Needs cgroup swap accounting enabled; the server feels dead for that minute |
| Pregeneration with nobody connected (overworld **and** the dimension players are exploring) | Removes the trigger: first-touch cost is paid offline | Bounded to the pregenerated radius; travel past it re-arms the burst |
| Fewer parallel worldgen workers | Shrinks the simultaneous peak | Mitigation, not a cure; verify the config value is actually honoured before claiming it |
| More RAM | Absorbs the observed peak | Buys headroom for offline-payable work; a burst that scales with player count outgrows it |

Two honesty rules. Say plainly that "guaranteed" is not available, then give the ranked levers with their limits — the owner is deciding spend, so an unbounded promise is worse than a bounded plan. And do not let a config edit count as applied until the boot log proves it: a `Default worker threads: 30` line after writing `globalExecutorParallelism = 8`, with only workers #1-#3 seen in a light session, is **unproven**, and must be reported as unproven.

## 6. API access quirk

Cloudflare in front of a hosting panel returns `403 Error 1010` for `python-urllib`'s default User-Agent. Set `User-Agent: curl/8.5.0` on any request made from Python; `curl` itself is fine. A `423`-style lockout or blanket 403 is then known to be the WAF, not a bad key.
