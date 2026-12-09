# Silent restart and post-restart entity evidence

Use this reference when a modded Minecraft server restarts without a crash report and an entity warning appears only after the next boot.

## Evidence pattern

Build two separate timelines:

1. **Pre-termination window:** the last complete log from the old JVM, including the final player/entity activity.
2. **Post-boot window:** the first log from the new JVM, including startup readiness and warnings emitted while reloading saved entities.

Do not merge the two windows into one causal narrative. A warning observed only after the new JVM starts is an aftermath or reload finding until pre-termination evidence links it to the failure.

## Classification matrix

| Observation | Supports | Does not prove |
|---|---|---|
| Log ends abruptly, with no `Stopping server`, crash report, watchdog report, or Java fatal error | hard process termination, external restart, node/container event, or missing log tail | which authority killed the process |
| New `ModLauncher running` line appears seconds later | panel/Wings restart or process supervisor recovery | whether the old process crashed or was intentionally restarted |
| `ServerHangWatchdog` or a 60-second tick report | watchdog termination | that an unrelated historical crash caused this incident |
| `OutOfMemoryError`, cgroup OOM, or node kernel OOM record | memory termination | that current post-restart memory proves historical OOM |
| `moved too quickly` on a custom mounted entity immediately before log loss | application-level trigger candidate; inspect vehicle/entity movement code | fatality; this is normally a movement-validation warning |
| `UUID of added entity already exists` only during the next boot | duplicate saved/runtime entity state, interrupted persistence, or pre-existing world duplication | cause of the preceding process termination |
| incomplete rollback batches already present on the first boot in the supplied window | stale/pre-existing rollback state | cause of a later restart |

## Required reporting split

Report three separate fields:

- **Trigger candidate:** the closest preceding application event, such as a burst of custom dragon vehicle movement warnings.
- **Termination mechanism:** the best-supported process classification, such as `silent hard termination / external restart candidate` when the JVM leaves no shutdown or crash signature.
- **Post-restart aftermath:** entity UUID collisions, incomplete save state, or reload warnings seen only after the new JVM starts.

Use confidence labels. A final log line is a proximity clue, not root-cause proof. If the same custom entity movement warning recurs across the window, elevate it as a compatibility/runtime hypothesis, but still require exact source/JAR inspection or a disposable reproduction before calling it causal.

## Verification boundary

For the exact incident, collect read-only evidence from:

- the old JVM's final log tail and the new JVM's first boot;
- Pterodactyl/Wings lifecycle or activity events;
- node/container journal entries for OOM, SIGKILL, SIGTERM, segfault, and resource-limit events;
- crash-report and JVM-fatal-error inventories;
- entity/world-save evidence only in a copy, never by deleting entities in production.

If the node or panel logs are not the same execution host, state that limitation explicitly. A clean local journal cannot rule out a remote node or panel event.

## Example sanitized finding

A supplied log ended after seven `Custom Dragon (vehicle of <rider>) moved too quickly` warnings within a fraction of a second. The next JVM began roughly thirteen seconds later. No watchdog, Java exception, OOM, or clean shutdown was present. The correct conclusion was: **custom dragon vehicle movement is the strongest application trigger candidate; the actual termination is an unresolved silent hard-termination/external-restart candidate; a duplicate UUID reported only after boot is aftermath, not the restart cause.**