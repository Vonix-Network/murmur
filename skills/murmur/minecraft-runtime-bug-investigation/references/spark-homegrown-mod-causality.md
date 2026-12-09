# Spark causality for homegrown Minecraft performance mods

Use this reference when the owner asks whether a user-owned mod is causing TPS/MSPT degradation.

## Evidence matrix

| Claim | Required evidence | What it does not prove |
|---|---|---|
| The exact package is present | Artifact path, byte size, SHA-256, metadata, and live activation evidence | That the live file has identical bytes when the remote hash is unavailable |
| The server is unhealthy | Fresh Spark TPS/MSPT distributions and the sampler start/end time | Which mod caused the load |
| The mod is on the hot path | Raw Spark sampled call tree containing exact mod package frames on the server-thread path | That the mod is the dominant source of tick time |
| The code has a plausible mechanism | Exact source/JAR mapping for the sampled frames, live config semantics, and target mixin activation | That the mechanism materially dominates the observed MSPT |
| The mod caused the regression | Matched TH-on/TH-off or isolated-feature-toggle comparison | A single static Spark report, poor TPS, CPU/RAM utilization, or source plausibility |

## Read-only procedure

1. Pin Minecraft, Forge, Java, modpack, world, server identifier, exact candidate artifact path/size/SHA-256, and Spark report URL/raw payload.
2. Fetch/retain the raw Spark payload. Parse sampler type, start/end, interval, included ticks, platform versions, TPS/MSPT percentiles, player count, entity count, memory/GC, and stack/tree data. A static report is a time window, not continuous telemetry.
3. Search the raw tree for the mod’s exact package/classes. Confirm the frames occur on the server-thread path. An installed-mod inventory or class occurrence outside the sampled tree is not hot-path evidence.
4. Map sampled methods back to the exact source/JAR. For a mid-tick chunk scheduler, verify both the config default and the injected execution path. In the Threaded Horizons 1.18.2 Forge port, `doMidTickChunkTasks = "default"` is resolved by `ConfigUtils` to the supplier default `true`; the mid-tick `MixinServerWorld` runs after `tickBlock`/`tickFluid`; and `MixinMinecraftServer.executeTasksMidTick()` checks the server thread then polls every world’s chunk task processor. This is a mechanism proof, not a performance measurement.
5. Quantify only what the sampler supports. Inclusive node sums double-count nested frames; label them inclusive sampled attribution and do not convert them into exclusive CPU percentages. Separate mod frames from entity ticking, other worldgen/chunk work, GC, I/O, network, and player-driven load.
6. Use the following verdict vocabulary:
   - `PROVEN`: matched control isolates the mod/feature and shows a reproducible degradation under the same workload.
   - `PARTIAL/LIKELY CONTRIBUTOR`: exact mod frames are sampled, source maps to a plausible server-thread mechanism, and the server is unhealthy, but no matched control isolates magnitude/causality.
   - `NOT_PROVEN`: no meaningful exact-mod attribution in the raw tree or evidence contradicts the claim.
   - `BLOCKED`: the required raw payload, exact artifact, or runtime evidence could not be inspected.

## Matched-control gate

For `PROVEN`, compare TH-on and TH-off (or one isolated feature toggle) with:

- the same world or byte-preserving disposable copy;
- the same Minecraft/Forge/Java/modpack and all configs except the named toggle;
- the same player count, route, activity, view distance, and fresh-terrain workload;
- the same entity population and warm-up period;
- the same hardware/JVM settings, duration, and Spark profiler method;
- fresh raw reports, with mean/median/p95/max MSPT and worst-tick attribution compared.

Do not restart, edit config, upload, deploy, or toggle a production mod merely to create a control. Prefer a disposable server or a separately authorized controlled window.

## Live Pterodactyl evidence boundary

Use read-only server snapshot/utilization, `/mods` manifest, exact config reads, crash-report manifest/read, and bounded `latest.log` filters when the approved route exists. A panel filename with `.working`, a matching byte count, or startup activation text does not cryptographically prove remote artifact identity when the remote hash is unavailable. CPU/RAM utilization confirms load only. A startup crash repair, later crash absence, successful boot, active worker count, and valid chunk generation are stability/correctness evidence, not TPS causality.

Do not guess console syntax or perform a live profiler/restart/config mutation. If a bounded profiler command is explicitly authorized, verify its exact syntax and expected load first, preserve the fresh report, and read back the result. Keep production/effect status separate from the diagnostic verdict.
