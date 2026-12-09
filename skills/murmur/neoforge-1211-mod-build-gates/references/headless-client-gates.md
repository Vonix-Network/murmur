# Driving a real headless client (when a bot cannot answer)

A protocol bot (mineflayer) is the cheap player session and covers entity ticking, per-player
state and clientbound packet counts. Reach for a **real rendered client** only when the proof
needs the client to actually be a client — a GUI element that must exist, a screen the server
cannot observe, an effect whose correctness is visual or client-object-shaped. Both are still
one player; the client is simply heavier and has more ways to fail before it ever connects.

## Build the instance in the project, not in a scratch path

`~/.hermes/.../cache/scratch` is pruned. A client instance built there (asset index, natives,
launch json) disappears between sessions and costs a ~800 MB re-download to recover. Put it at
`<project>/client/` beside the pack so it survives and can be reused for the playtest pass.

```sh
mkdir -p client && cd client
printf '{"profiles":{},"settings":{},"version":3}' > launcher_profiles.json
java -jar neoforge-<ver>-installer.jar --installClient .     # needs launcher_profiles.json first
```

Then resolve libraries, natives and the 1.21.1 asset index (`17`) from BOTH version jsons —
vanilla and the neoforge overlay — downloading missing artifacts from each entry's
`downloads.artifact.url`. The asset set is ~3.9k objects / ~790 MB: fetch it with ~24 threads,
serial download is the long pole by an order of magnitude.

**Native extraction:** LWJGL natives jars nest entries under directories, so an extractor that
skips names containing `/` yields **0 entries** and the client dies later in GL init. Extract
`basename(name)` from every non-directory entry.

## Suppress onboarding or quickPlay never fires

A fresh `--quickPlayMultiplayer host:port` is swallowed by the first-run accessibility dialog:
the client reaches the main menu and silently never connects, with no error in the log. Write
`options.txt` before launch:

```
onboardAccessibility:false
version:3955
```

## The client must carry the pack's mod set

A client launched with an empty or partial `mods/` is rejected at channel negotiation:

```
Channel [owo:handshake_off] failed to connect: This channel is missing on the client side,
  but required on the server!
Client disconnected with reason: Incompatible client! Please use NeoForge <ver>
```

Copy the server's mod set and **add back the client-only mods the server deliberately excluded**
(renderers, HUD/minimap, recipe viewers, particle/culling optimisers). Count the jars before
launching and confirm the client-only ones are present — a channel mismatch wastes the run and
looks like a pack bug rather than a harness bug.

## One client at a time

Overlapping launches make an unanswerable question out of "which run produced that join". A
server's log shows `X joined the game` with no launch identity, so two live clients mean you
cannot attribute a disconnect, a marker or a gap to a build. Before each run: enumerate real
PIDs (never `pgrep -f`), kill any surviving client, confirm the count is zero, then launch.

## Stage the player on land before any proof

A quickPlay join drops the player at world spawn, which can be water. A player who drowns
mid-run takes all your markers with them: the entity stops ticking with no viewer, the
remaining assertions read `No entity was found`, and the run dies looking like a mod failure.
Before asserting anything, build a platform and confirm the player is standing on it:

```
fill -6 69 -6 6 69 6 minecraft:stone
tp <player> 0 70 0 0 0
gamemode creative <player>
fill -16 70 -16 16 100 16 minecraft:air     # clear the volume the entity will occupy
```

Creative also stops fall damage and hunger from confounding a long teleport sequence.

## Disengage needs the entity ALIVE and the player genuinely out of range

`removeAll()` (death, despawn, unload) emits a **per-player remove as part of the same clear**,
so a `remove` marker that lands milliseconds after a `clear-all` is the clear's own side effect,
not an independent disengage. Two rules:

- Assert `remove` with **no `clear-all` in the same window**, and assert the entity is still
  alive afterwards.
- Assert the measured distance actually exceeded the engagement radius — a teleport into an
  unloaded chunk silently fails and the player never left range, in which case a missing marker
  proves nothing either way.

A `clear-all` caused by a chunk **unload** (server fell behind, entity evicted) is not the death
leg. Read the server log for `Can't keep up!` / re-summon events before labelling it: an unload
proves "bar clears when the entity unloads", which is a different criterion from "bar clears on
death".

## A non-zero client exit after a working session is teardown, not failure

Killing a client (or `xvfb-run` cleaning up after it) yields `Killed`, `137`, or `255` even
when the session was fully healthy. **Read the log before calling it a launch failure**: a
successful run contains `ModLauncher running: args [... --quickPlayMultiplayer ...]`, a
`joined the game` line on the server, and ordinary in-game warnings. Characterising the exit
code alone produces phantom "four launch failures in a row" when two of those runs connected
fine.

## Launch from a wrapper script, not nested quoting

Building the command with `bash -c '... $(python3 -c "...json...")'` breaks on quote nesting
(`unexpected EOF while looking for matching`). Have the generator write a JSON argv array once,
then a small script expands and execs it:

```bash
#!/bin/bash
cd "$(dirname "$0")/client" || exit 1
ARGS=$(python3 - <<'PY'
import json, shlex
print(" ".join(shlex.quote(x) for x in json.load(open("../launch_cmd_client.json"))))
PY
)
exec $ARGS
```

## Marker-based proof: capture the baseline BEFORE triggering

A proof that counts log markers "before vs after" reports a false FAIL when the marker had
already fired before the baseline was taken — the event happened, the count never moved, and a
working feature reads as broken. Sequence every marker assertion as:

1. read the marker count (baseline)
2. trigger the transition
3. wait past at least one tick boundary
4. re-read, then assert on the **new markers' content**, not merely a count delta

Better still, assert on the marker text itself (`add <player> dist=N hp=M`) — it carries the
state that makes the pass meaningful, and it survives a baseline mistake that a count alone
would hide. When a count-based assertion and the marker text disagree, **the text is the
evidence and the boolean is the bug.**

Corollary: never report a transition as PASS on a fallback branch (`not any(add)` meaning "no
add seen") — that passes when the transition never fired at all. Require the positive marker
(`clear-all`) or report the criterion open.
