# Persistence readback and egress-isolated runtime

Use when a modded-server test must prove that container or block-entity state survives save → stop → restart, or when any test JVM must be kept off the network.

## 1. Container shape

- One disposable root: copied `mods/` (hash every jar after copying), `config/fml.toml` with `versionCheck = false`, `server.properties` with `server-ip=127.0.0.1`, a dedicated port, `enable-rcon=false`, `eula=true`, and nothing that points at live state. One server JVM at a time.
- Keep the synthetic world in place between boots; that world IS the test fixture. Never copy a live world in.

## 2. Prove egress is blocked before the loader starts

```bash
unshare --user --map-root-user --net bash -c 'ip link set lo up && exec <jvm or probe>'
```

Verify, and record:

- a probe JVM inside the namespace reports outbound blocked (e.g. `Network is unreachable`) while a loopback echo answers;
- from the host, `readlink /proc/<jvm-pid>/ns/net` differs from `readlink /proc/self/ns/net`;
- the host cannot reach the server port (a refused/timed-out connect on the host is isolation evidence, not a failure).

`versionCheck = false` only silences Forge's own update checks. Any other mod can still open sockets, so the namespace is the containment; if isolation cannot be proven, report the runtime gate BLOCKED and never retry JVMs with normal network.

## 3. Watch the console wording, not the driver's flag

Forge 1.18.2 prints specific strings, and a driver waiting for a phrase the server never prints silently skips the step (scoring a false negative):

| Command (dimension-qualified via `execute in`) | Success line | Notes |
|---|---|---|
| `forceload add x z` | `Marked chunk [x, z] in minecraft:<dim> to be force loaded` | `No chunks were marked for force loading` means a ticket from a previous boot was still present |
| `setblock x y z minecraft:chest replace` | `Changed the block at x, y, z` | On an identical existing chest it fails with `Could not set the block` — `setblock … minecraft:air` first, then place |
| `data merge block x y z {Items:[…]}` | `Modified block data of x, y, z` | Do NOT wait for "block entity data" phrasing; that match never fires and the merge step is skipped |
| `data get block x y z Items` | `x, y, z has the following block data: [{Slot: 0b, id: "…", tag: {…}, Count: Nb}]` | `That position is not loaded` is the unloaded-position response |
| `save-all flush` | `Saving the game (this may take a moment!)` then `Saved the game` | require the completion line, not the dispatch |
| `stop` | `Stopping server`, then JVM exit 0 | SIGKILL is not a clean stop |

Score from the raw server log lines, never from the driver's own ok-flag when the two disagree — and when a flag contradicts fresh console output, re-read the log before recording the step.

**Match the reply by its logger, and expect asynchronous lines inside the response window.** A matcher that accepts *any* recent game-log line as a command's reply intermittently captures an asynchronous warning instead: on a lagging boot `Can't keep up! Is the server overloaded?` is emitted by `MinecraftServer` and lands between dispatch and response, so the step gets scored against the wrong text and normally reads as a false failure. Accept only lines from the command-response logger (`[minecraft/DedicatedServer]` and equivalent), skip the known asynchronous warning classes explicitly, and time the step out rather than returning whatever arrived. After a driver-side failure mid-sequence the marker set is not trustworthy: re-run the whole phase (re-write every marker, re-take the pre-stop reads) instead of resuming from the failed step.

## 4. Readback order (all dimensions before any ticket is removed)

1. Fresh `Done (…)!` after launch.
2. `execute in minecraft:overworld run forceload add …` and the same for `minecraft:the_nether`.
3. Place each chest (`air` first), then `data merge block` with a unique marker per dimension and a distinct count (e.g. overworld diamond ×11 marker `…OW-…`; nether emerald ×13 marker `…NE-…`).
4. **Read both chests BEFORE removing any forceload** — this pre-stop snapshot is the baseline the restart is compared against.
5. Remove every ticket (`Unmarked chunk …`), then re-read: `That position is not loaded` in each dimension is the unload-adjacent evidence. With no `Unloading chunk` log line, do not claim a logged unload.
6. `save-all flush` → `Saved the game`; `stop` → exit 0.
7. Second boot in a new namespace, same world: fresh `Done`, re-add tickets, dimension-qualified `data get` on both positions, compare id/count/marker exactly, clean `stop`.
8. Keep per-boot stdout/event logs in a dedicated evidence dir and hash them; record which boot produced each line.

## 5. What this does NOT prove

- Player GUI paths (backpack open/edit/relog), a forced disk failure with retry, and indirect third-party causality each need their own gate; record them UNRUN rather than implying them from the healthy path.
- A `That position is not loaded` readback is not the same evidence as an observed `Unloading chunk` line; state which one you have.
- A healthy save's success log exercises only the no-failure path; it says nothing about the barrier-failure path.
