# Random world-generation hang triage

Use this reference when a modded Minecraft server becomes intermittently unresponsive, disconnects players, or remains in an ambiguous `running`/`stopping` state without a conventional clean crash.

## Evidence contract

Pin the panel lane, human server name, server identifier/UUID, Minecraft and loader versions, Java target, exact modpack/JAR hashes, UTC incident window, player impact, and current state before mutation. Collect logs, crash reports, utilization, file metadata, and world coordinates read-only. Never treat a panel `running` state, a fresh log mtime, a crash-report filename, or a worker/self-report as health or acceptance.

Use the narrowest read surface that proves the evidence. For a Pterodactyl client lane, the durable sequence is:

1. Read server inventory and resolve the exact panel/server identity; never reuse an identifier across panels.
2. Read current resources/state and record `current_state`, CPU, memory, disk, uptime, and the log mtimes.
3. Read `/logs/latest.log`, `/logs/debug.log`, recent rotated logs, and every newest crash report through the panel's bounded/signed download path. Do not print signed URLs, credentials, player IPs, or full sensitive log lines.
4. Preserve a local evidence packet with timestamps and hashes when the incident may become a candidate repair or rollback.

## Signature separation

Keep distinct causal tracks instead of blaming the first mod named in a warning:

### Join/command-tree compatibility

A stack containing `PlayerList.sendPlayerPermissionLevel` → `Commands.sendCommands` → an e4mc command registration method and:

```text
NoSuchMethodError: boolean net.minecraft.commands.CommandSourceStack.hasPermission(int)
```

is a player-login/command-tree compatibility path. It is not proof of a world-generation defect. Verify the exact e4mc/loader compatibility artifact and its hash separately; retain a scoped patch in the candidate if its runtime scope does not overlap worldgen.

### World-generation/structure path

A stack containing:

```text
Exception chunk generation/loading
Caused by: java.util.NoSuchElementException
```

with `EnhancedBeardifierHelper.computeDensity`, `Beardifier`, structure terrain-adaptation, or related structure/worldgen mixins is a worldgen/structure-stack candidate. The immediate throwing helper is evidence of the failed mechanism; the complete mod combination and saved world state still require reproduction before assigning final ownership.

### Watchdog/partial-shutdown path

Correlate the first worldgen exception with later lines such as:

```text
A single server tick took 60.00 seconds
Considering it to be crashed, server will forcibly shutdown.
```

If the watchdog then reports a missing `ThreadInfoUtil` or `Module ... has been closed`, classify that as a secondary shutdown/crash-reporting failure. It explains ambiguous control-plane state and incomplete crash evidence; it does not replace the original worldgen exception as the primary candidate.

## Coordinate and region correlation

When a crash report includes player or affected-level coordinates, use mathematical floor division, including for negative values:

```text
chunk_x = floor(x / 16)
chunk_z = floor(z / 16)
region_x = floor(chunk_x / 32)
region_z = floor(chunk_z / 32)
```

For modern dimension storage, record the expected path, for example:

```text
world/dimensions/minecraft/overworld/region/r.<region_x>.<region_z>.mca
```

Repeated failure at the same chunk is stronger evidence than a generic warning burst. A region file existing or having a plausible size does not prove that its persisted structures are valid, and a worldgen exception alone does not authorize region deletion or NBT repair. If region/entity directory listing fails at the daemon boundary, record the effector blocker rather than substituting an unverified local path.

## Correlation table

For each incident, record one row per failure:

| UTC | First signature | Player/trigger | Coordinates | Chunk/region | Watchdog/stop result | Candidate track |
|---|---|---|---|---|---|---|
| exact timestamp | first causal exception | join, explore, relogin, command, or unknown | source coordinates | floor-mapped values | 60s watchdog, clean stop, stuck stop, or unknown | login, worldgen, entity, external, or unresolved |

Compare the first and last occurrence across `latest.log`, `debug.log`, rotated archives, and crash reports. Do not count repeated stack lines as independent incidents without timestamp grouping.

## Safe repair boundary

Do not probe the failing chunk by loading it on the live server. Do not delete region files, mass-kill entities, edit production NBT, remove a mod, or change the watchdog timeout as exploratory tests. If players are present, any stop/kill/restart requires fresh player evidence, owner authority, backup/read-back, and a rollback path.

Stage a disjoint candidate copy with the exact world, configs, loader, Java, and mod hashes. Reproduce the affected chunk(s) or an equivalent fresh-world trigger. Change one worldgen/structure variable at a time—prefer a provenance-pinned update, rollback, or narrowly scoped compatibility candidate—and keep unrelated login fixes unchanged. Preserve the original archives and production hashes.

## Candidate acceptance

Require all of the following for the exact candidate:

- clean dedicated-server boot with exact mod discovery and readiness;
- target chunk/world load or the defined reproduction trigger;
- unchanged-client login/relogin and command-tree path when the pack also has a login compatibility patch;
- no new primary worldgen exception, watchdog 60-second tick, or partial-shutdown signature during a bounded soak;
- stable panel state plus real player-path evidence, not merely `running`;
- independent read-only verification against the pinned candidate and fresh logs.

A restart that clears the symptom is containment, not a fix. Acceptance does not authorize deployment, publication, or live world mutation.

## Session-derived differential lesson

A useful differential pattern is a pack carrying both a narrowly scoped e4mc command-tree patch and a separate YungsApi/structure worldgen failure. Verify the live patch hash and inspect its actual scope before removing it. If the worldgen stack contains no e4mc or patch classes and repeated chunk-generation failures point to terrain-adaptation code, keep the login patch out of the causal blame and investigate the worldgen stack independently.
