# Pterodactyl console-effector recovery and HPROF analysis

## Use case

Use when a live Minecraft memory investigation needs an owner-authorized console command, but the active Hermes session does not expose the expected Pterodactyl console tool, or when a fresh Spark HPROF must be retrieved and analyzed.

## Verified sequence

1. **Keep Oro’s default surface narrow.** A capability report, configured Venix profile, MCP source inventory, and active Discord-session tool injection are different surfaces. Do not widen Oro’s default permissions just to expose one console operation.
2. **Resolve the exact target.** Match the human server name, compact server ID, and full UUID from a fresh live inventory/snapshot. Pin the target immediately before the command.
3. **Find a configured scoped route.** Use an existing profile-specific route or helper only if it restricts the exact server, preserves owner authority and data-class limits, and does not perform power/config/file mutations beyond the authorized command. Do not guess raw API endpoints or substitute an undocumented request.
4. **Run only the authorized command.** For Spark capture, the bounded command is `/spark heapdump`. Do not combine it with restart, stop, config edits, uploads, or deletion.
5. **Verify the effect independently.** A panel `204` or `sent=true` is transport acknowledgement. Read back Spark activity and `/config/spark` inventory, confirm the exact `heap-<timestamp>.hprof` path and byte size, and take a fresh server snapshot to confirm the server remained online.
6. **Preserve the remote artifact.** Retrieve the dump through the configured host-key-verified SFTP route when available. Do not delete the server copy. Verify the local byte count, Java HPROF header, and SHA-256 before analysis.
7. **Analyze with enough local heap.** A 5.24 GB HPROF containing about 86 million objects required a heap analyzer with a multi-gigabyte JVM allocation. Eclipse MAT’s headless parser completed with `-vmargs -Xmx10g` and produced `Leak_Suspects.zip` and `Top_Components.zip`. A launcher’s default 1 GiB heap failed during index construction; that failure was corrected by placing the JVM argument after the launcher arguments.
8. **Correlate, do not overclaim.** Use retained/dominator paths, class counts, exact live JAR hash, active config, and runtime chronology. A post-dump RSS drop is useful operational evidence but is not a root-cause proof. Keep secondary `ChunkMap`, saved-data, profiler, or world-state clusters separate until ownership and lifecycle are proven.
9. **Report directly.** Lead with the conclusion, then the smallest evidence set, blockers, and separately authorized next experiment. Do not narrate routine transfer or parser polling.

## Worked Isle of Berk result

On 2026-09-05, a fresh dump from server `a0b7f085` was created and independently read back. The remote and local dump size was `5,238,149,656` bytes; the local SHA-256 was `aeee49bbf4fe863dd1983ce4b63834791a2ff6990930eb5fefaf6657d841ce4d`. MAT parsed `86,092,357` objects.

The dominant retained path was one `net.minecraft.world.level.levelgen.structure.templatesystem.StructureManager` retaining `2,685,067,440` bytes (`57.75%`) through its Guava `LocalCache`. Its top retained classes were `31,857,432` `StructureBlockInfo` objects and `31,858,819` `BlockPos` objects. The live performance-patch JAR hash matched the published 1.3.7 candidate, and `structure_cache_max_entries = 512` was active. This proved the mitigation was deployed and the targeted cache still retained a large workload-dependent set; it did not justify claiming that the leak was fixed.

## Failure boundaries

- Missing active-session exposure is not proof that the MCP server is broken.
- A successful helper call is not proof that the external command ran.
- A Spark file is not proof of a culprit until parsed.
- A MAT report is not proof of causality unless the exact live artifact/config and retained path are correlated.
- Acceptance of the evidence does not authorize lowering the cache, restarting the server, changing world data, or modifying Lootr/unrelated mods.
