# Runtime entity-loop triage reference

Use this reference for Forge/Pterodactyl Minecraft servers that emit blank `Skipping Entity with id` warnings, duplicate UUID warnings, entity movement spam, or severe `Can't keep up` backlogs.

## Evidence sequence

1. Pin server identity, loader/version, Java, modpack build, UTC window, and player impact before mutation.
2. Download logs and the newest watchdog/crash report read-only. Preserve them locally with timestamps; never print credentials or signed download URLs.
3. Count and time-bucket exact signatures. Record the first/last occurrence and whether the warning is continuous or a burst.
4. Read the surrounding lines. Strong correlation is: blank-ID burst → `grieflogger` 10,000-entry rollover → duplicate UUID warnings → tick backlog.
5. Inspect the watchdog stack. A `GlowSquid`/`Squid` tick identifies the entity that blocked a tick, but does not automatically explain blank-ID spam; keep separate causal tracks.
6. Download the affected `world/entities/r.<x>.<z>.mca` files read-only and parse NBT. Check for persisted blank/missing entity IDs, duplicate UUIDs, affected mod namespaces, passengers, owners, and coordinates. Absence of bad saved NBT means prefer a runtime spawn/registration/passenger loop hypothesis.
7. Correlate coordinates and names from duplicate-UUID lines with the loaded mod stack. For Isle of Berk-style packs, inspect the core mod, add-ons, variant loaders, and dragon/vehicle integrations together; do not blame the first warning-producing mod without stack/lineage evidence.

## Safe containment and fix path

- Keep an already authorized player-safe restart schedule; do not launch a duplicate countdown after a watcher reports an ambiguous exit. Verify the actual PID and log before retrying.
- Do not mass-kill entities, delete region files, or edit production NBT as an exploratory test. Preserve backups and affected regions first.
- Reproduce on a disposable copy with one dependency variable changed at a time. Prefer disabling/updating/rolling back the implicated add-on combination before world edits.
- A durable code fix must validate entity IDs before registration, reject duplicate UUID insertion, validate passenger/owner references, and null-check ownership paths. A restart alone is containment, not a fix.
- After candidate remediation, require fresh boot plus an observation window proving zero new blank-ID warnings, zero duplicate-UUID warnings, no recurring `Can't keep up` backlog, and acceptable tick performance. Only then perform targeted cleanup of confirmed broken entities, with owner authority and rollback.

## Pitfalls

- `running` is not health; require current logs and readiness.
- A crash report's top stack frame may identify the entity causing a stall without identifying the source of a different warning loop.
- Region files may be valid even while runtime entity registration is broken.
- GriefLogger rollover proves log volume, not root cause.
- Do not claim a specific mod is proven until its runtime stack, version, and reproduction line up.
