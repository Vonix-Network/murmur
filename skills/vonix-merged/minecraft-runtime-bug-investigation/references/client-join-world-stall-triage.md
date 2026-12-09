# Client join-world stall triage

Use for a player report that a modded Minecraft client freezes on `Joining World`, especially after adding a Forge performance or compatibility companion.

## Evidence matrix

| Observation | What it proves | What it does not prove |
|---|---|---|
| Client launch args, game directory, `[Render thread]`, or `[Netty Client IO]` | The artifact is a client log | That the server is healthy or that the client is stuck |
| `Connecting to` | The connection attempt began | That login completed |
| `Connected to a modded server` | Network handshake reached a modded-server state | That the player can interact normally |
| Dimension initialization, `LoggedInEvent`, server-config receipt, advancement receipt | The client crossed the login/level handoff | That a later render or gameplay stall is impossible |
| Log continues after those markers | The process and logging path remain active | That the user saw a usable world |
| `Server has additional mods` / `Client has mods that are missing on server` | Client/server composition differs | That every difference is fatal |
| `Registry ... missing id from the world` | A registry or pack-parity discrepancy exists | That the discrepancy caused a deadlock |
| Patch-specific Mixin/linkage/watchdog/disconnect evidence at the join timestamp | A causal candidate exists | That the named mod is solely responsible without A/B proof |

## Procedure

1. Pin Minecraft, loader, Java, original mod, companion version, exact artifact hash, server/world, affected player, and the join timestamp.
2. Classify the file as client or server evidence. Never infer a server-side join failure from a client log alone. A username in client launch arguments or `Setting user:` proves only the local profile; require a server-side `"<player> joined the game"`/player-list record to claim server acceptance.
3. Search the client log for positive join markers before reading warnings. If the log reaches `LoggedInEvent`/dimension handoff, server-config receipt, and advancement receipt and continues, label the supplied artifact `not reproduced` or `blocked` for an initial-connection failure. If the server also shows the player online, move the boundary to a post-login client/render/packet investigation rather than continuing to debug the handshake.
4. Build a differential mod inventory from Forge `Found mod file ...` lines (or the equivalent loader inventory) for a known-working and affected log. Compare exact filenames, versions, and hashes—not the user’s recollection of “same version.” If the inventories are otherwise identical and the only difference is a companion artifact, that artifact remains a legitimate candidate; it is not proof of causality. An artifact promotion that changes only metadata/source version still requires an exact-artifact test, while avoiding an unsupported claim of behavioral change.
5. Scan both handshake mismatch directions. A client line such as `Client has mods that are missing on server: <id>` means the server runtime did not advertise that ID at that moment; a JAR merely existing in a server folder is not proof that it loaded. For a companion with common/server mixins or `mods.toml` `side="BOTH"`, install the same exact artifact on client and server if its runtime contract requires it. Do not evaluate a client-only installation as the intended multiplayer configuration.
6. Treat an `Unknown custom packet identifier: <mod>:<channel>` after login as a concrete post-login parity lead, not automatic proof of a freeze. Check the server’s additional-mod list, then inspect the exact artifact’s metadata (`mods.toml` `side`, Fabric `environment`, entrypoints, and protocol/packet code). “Server-side” in a description does not mean “server-only”; metadata declaring `side="BOTH"` requires client parity for the supported path. Verify the official hosting/download source instead of guessing a CurseForge slug; if no verified listing exists, provide the upstream repository or official Maven/artifact URL and its validated game/loader version and hash.
7. Count and group missing registry IDs by namespace. Treat them as an independent client/server mod-version or generated-registry finding. Correct pack parity before assigning ownership of a join stall. If the same missing IDs appear in a known-working log, they are not the first explanation for an affected-player-only failure, though they remain a pack-integrity defect.
8. Rank errors by causal proximity: patch Mixin application, linkage, disconnect, watchdog, server-thread stall, or an affected-only post-login packet/render warning at the join time comes first; background update-check failures and optional resource/config warnings remain secondary until tied to a reproduced user path. Warnings common to both working and affected logs are controls, not discriminators.
9. Run a minimal A/B comparison in a disposable or owner-approved test boundary: exact pack without the companion on both sides, then the same pinned companion on both sides. Keep world, player, versions, hardware, and join path constant. When a working client exists, replace only the first differential artifact before removing unrelated mods.
10. Collect fresh client `latest.log` plus server `latest.log`/`debug.log` for the same attempt. If the process truly freezes while the server still sees the player, add a timestamped client thread dump (and server watchdog/thread evidence if available); do not treat an advancing panel state, `Connected`, or server-side presence alone as proof of a usable player path.

## Reporting template

- **Status:** `NOT REPRODUCED`, `BLOCKED`, or a bounded causal candidate.
- **Positive path:** last confirmed login marker and timestamp.
- **Mismatch:** exact client/server mod differences, separated from fatal errors.
- **Independent findings:** registry parity, resource/config warnings, and network background failures.
- **Next discriminating test:** one reversible A/B step and the exact logs required.
- **Authority boundary:** no world deletion, config purge, production mutation, release, or public blame without a pinned candidate and independent evidence.

## Common pitfalls

- Calling a mod the cause merely because its JAR appears in the mod list.
- Treating `Connected`, server `Done`, or an advancing log as proof of a healthy user path; each is only one gate.
- Treating all mod-list differences as errors when client-only/server-only mods are expected.
- Testing a common-mixin companion on the client only and then drawing conclusions about the supported multiplayer setup.
- Treating missing registry IDs as a deadlock without correcting the pack/version matrix.
- Requesting only `latest.log` when the suspected work is server-side; pair client and server logs by timestamp.
- Fixing warnings or deleting configs before a failing reproduction and a causal stack exist.
