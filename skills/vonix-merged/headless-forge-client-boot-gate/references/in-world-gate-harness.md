# In-world gate harness (level 3)

A boot gate proves the client starts. This proves the player can actually do the thing. Everything
here is throwaway scaffolding in the profile scratch dir; none of it ships.

```bash
cd ~/.hermes/profiles/<profile>/cache/scratch && mkdir -p gate && cd gate
```

## 1. Dedicated server on the same pin set

```bash
export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
java -jar neoforge-installer.jar --installServer $PWD/server
mkdir -p server/mods server/config && cp mods/*.jar server/mods/
printf 'eula=true\n' > server/eula.txt
```

`server.properties` keys that matter for a harness:

```
online-mode=false
allow-flight=true
enable-rcon=true
rcon.port=25575
rcon.password=<pw>
max-tick-time=-1
spawn-protection=0
level-type=minecraft\:flat
```

**`allow-flight=true` is not optional.** Teleporting a client to a test altitude without it produces
`Flying is not enabled on this server` and a kick ~4s later — which reads exactly like a mod crashing
the session. `max-tick-time=-1` prevents a slow software-GL client from being watchdog-killed mid-test.

**Set keys by rewriting, never by appending.** `sed -i '/^online-mode/a allow-flight=true'` on a file
that already contains `allow-flight=false` leaves both lines and Minecraft honours the **first**, so the
teleport kick returns and looks like a regression. Dedupe by key in a small script and re-read the file
to confirm exactly one occurrence:

```python
lines = [l for l in open(p).read().splitlines() if l.strip()]
out, seen = [], set()
for l in lines:
    k = l.split("=")[0]
    if k in seen:
        continue
    seen.add(k)
    out.append(f"allow-flight=true" if k == "allow-flight" else l)
open(p, "w").write("\n".join(out) + "\n")
```

Start it:

```bash
java -Xmx3G @user_jvm_args.txt @libraries/net/neoforged/neoforge/<ver>/unix_args.txt nogui
```

## 2. RCON driver

No client library needed. Packets are length-prefixed little-endian int32; type 3 = auth, type 2 =
command; response payload is `id,type,body\x00\x00`.

```python
import socket, struct

class Rcon:
    def __init__(self, host="127.0.0.1", port=25575, pw="<pw>"):
        self.s = socket.create_connection((host, port), timeout=120)
        self._send(3, pw); self._recv()

    def _send(self, t, b):
        d = struct.pack("<ii", 1, t) + b.encode() + b"\x00\x00"
        self.s.sendall(struct.pack("<i", len(d)) + d)

    def _recv(self):
        ln = struct.unpack("<i", self.s.recv(4))[0]
        p = b""
        while len(p) < ln:
            p += self.s.recv(ln - len(p))
        return struct.unpack("<ii", p[:8])[0], p[8:-2].decode("utf8", "replace")

    def __call__(self, cmd):
        self._send(2, cmd)
        return self._recv()[1]
```

Commands that carry the gate:

| Purpose | Command |
|---|---|
| summon | `execute positioned X Y Z run summon <ns>:<entity> ~ ~ ~` |
| optional NBT | append `{NoAI:1b,Silent:1b,PersistenceRequired:1b}` |
| mount | `ride <player> mount @e[type=<ns>:<entity>,limit=1]` |
| unmount | `ride <player> dismount` |
| authoritative check | `data get entity <player> RootVehicle.Entity.id` |
| mount report | `data get entity <player> RootVehicle` (full NBT, truncate when printing) |
| reconnect-safe spawn | `setworldspawn X Y Z` + `gamerule doImmediateRespawn true` |

`NoAI:1b` keeps the subject still so a behavioural measurement is not polluted by pathfinding — but
it also suppresses idle animation only partially, so do not use it as a substitute for a proper
metric (see §4).

### Mounting a subject that gates riding on taming

`ride ... mount` is a server-side teleport into the seat. It **skips the mod's own consent path**, so
when a mod gates riding on taming/bonding you get a mounted-but-inert entity (or a mount that silently
no-ops), which reads exactly like a mod defect. Order of operations that works:

1. confirm the gate exists: `javap -p` the rideable class and look for `canBeTameRidden`,
   `isTame`, `getOwner`; then check NBT for `Owner`/`Sitting`. A `Sitting:1b` dragon will not fly.
2. make it deterministic — summon with the owner pre-set:
   `summon <ns>:<entity> ~ ~ ~ {PersistenceRequired:1b,Silent:1b,Owner:[I;<p1>,<p2>,<p3>,<p4>]}`
   where the four ints are the player's UUID from `data get entity <player> UUID`.
3. or exercise the real interaction: stand adjacent, aim, and right-click (`xdotool click 3`). Most
   mods auto-tame on creative right-click, which is also the fastest manual check.
4. then mount: `execute as <subject> run tp <player> ~ ~ ~` followed by `ride <player> mount @e[...]`.

A taming gate is a **design finding worth reporting**, not just a harness obstacle: it usually means
the pack's progression is supposed to introduce the mechanic after the bond.

### Timed velocity instead of a step-distance threshold

A fast mount legitimately covers many blocks between samples, so a `step > N blocks` rule mislabels
speed as a teleport. Sample position with wall-clock timestamps and compute blocks/second:

```python
samples = []                      # [(t, [x,y,z])]
while time.time() - t0 < 12:
    samples.append((time.time(), vec(rcon(f"data get entity {sel} Pos"))))
    time.sleep(0.02)
vels = [math.dist(p1, p2) / (t2 - t1)
        for (t1, p1), (t2, p2) in zip(samples, samples[1:]) if t2 - t1 > 0.001]
```

Read the distribution, not one number: a continuous band (e.g. 20–30 b/s with a populated histogram)
is flight; a single spike sitting between ordinary samples is a teleport. Also separate
phase-transition artefacts (mount reposition) from sustained behaviour by discarding the first
samples after each input change.

### Reading state the server cannot see

`EntityDataAccessor` fields registered through `defineSynchedData` are network-synced to the client
and are **absent from `/data get entity`** — the harness reports `Found no elements matching <field>`.
Confirm with `javap -p` (grep `EntityDataAccessor`) before concluding the feature is missing, and plan
to read it with the client-side probe harness (SKILL.md) rather than RCON.


## 2b. Verifying worldgen, biomes and tags — this needs a player, not forceload

For any gate about biome tags, spawn rules, structures or worldgen (`if biome`, `locate biome`, tag
membership), the single most expensive mistake is assuming the server can answer without a client.

**`forceload` does not reliably generate a chunk — it may only mark it. Measure, never assume.** The
behaviour is version- and timing-dependent. One 1.21.1 NeoForge run had 120 s of polling return `That
position is not loaded` for every query after `forceload query` confirmed the mark — the chunk never
generated, so `if biome` failed for want of a loaded chunk and read as a clean tag miss. A later run on
the same major version answered `Test passed` ~12 s after `forceload add` printed `Marked N chunks`.

Because both happen, the rule is procedural: after forceloading, poll `execute if block <pos> <block>`
for a bounded window (say 60 s) and classify the outcome:

- `Test passed` / `Test failed` → the chunk is loaded, the probe is valid
- `That position is not loaded` → **VOID/unknown**, never a "no"

For worldgen *presence* specifically, do not probe a single position at all: scan the region files
for the mod's block ids (`scripts/scan-generation.py`). That reads what was actually written into
every generated chunk and is immune to both the loading question and the tag-miss confusion.

Correct instrument, per biome, one at a time:

1. `locate biome <id>` → coords. **Those coords are frequently in a chunk that is not generated yet.**
2. Walk a **real connected player** there. Do not teleport thousands of blocks in one hop: heavy
   worldgen under software GL starves the client and it times out (`Client disconnected with reason:
   Timed out`), voiding every subsequent sample. Hop in steps of a couple hundred blocks, pausing to
   let chunks stream, and abort loudly if `list` stops showing the player.
3. **Confirm identity at the position before testing the property**:
   `execute positioned X Y Z if biome ~ ~ ~ <that-same-biome>`. Scan a few y offsets — cave biomes sit
   far below the surface. If identity does not confirm, the sample is **VOID**, never a "no".
4. Only then test tag membership: `execute positioned X Y Z if biome ~ ~ ~ #<ns>:<tag>`.

**`locate biome` searches the EXECUTOR's dimension.** With no player online the executor sits in the
Overworld, so an End or Nether biome returns `Could not find a biome of type ... within reasonable
distance` for every single id — a clean-looking 0/N that says nothing about the mod. Neither the
command nor the log tells you it searched the wrong dimension. Always scope it:

```
execute in minecraft:the_end        run locate biome betterend:<id>
execute in the_nether               run locate biome <ns>:<id>
execute in <ns>:<dim>               run locate biome <ns>:<id>   # modded dimensions
```

The same scoping applies to `if biome` — test identity and tag membership in the dimension the biome
actually lives in, otherwise a correct tag reads as a miss. Prove the scoping works with a vanilla
control in the same dimension before sweeping the mod's ids:
`execute in minecraft:the_end run locate biome minecraft:end_highlands` must succeed first.

A mod may also *inject* its biomes into a vanilla dimension instead of shipping a dimension of its own
(there is then no `data/<ns>/dimension/` entry at all). Decide which by grepping the jar for
dimension/noise-settings files, and read the boot log for the biome-source line — a
`<lib> - The End BiomeSource` / `Merged N additional Surface Rules for Dimension minecraft:the_end`
pair is direct evidence the injection happened, which is what makes a 19/19 sweep believable rather
than lucky.

Report every sample as CONFIRMED / VOID / PARTIAL. A gate whose whole sample set is VOID has produced
no finding, and saying so is the correct result.

**Always include a positive control that must be true.** Test a vanilla biome against a tag you know
contains it (e.g. `minecraft:forest` in that mod's `forests` tag). If the control fails, the method is
broken, not the mod — that single check is what distinguishes a real 0/10 from an instrument defect.

### Gating a custom structure on biomes: use the merged vanilla tag, not an id list

When authoring a structure that must appear in "deep ocean" (or any vanilla category), gate it on the
**vanilla tag** (`"biomes": "#minecraft:is_deep_ocean"`) rather than enumerating biome ids. Worldgen
datapacks commonly merge into vanilla tags rather than replacing them:

```json
// terralith: data/minecraft/tags/worldgen/biome/is_deep_ocean.json
{ "replace": false, "values": ["terralith:deep_warm_ocean"] }
```

`replace: false` means the runtime tag is **vanilla's membership PLUS this entry**. An enumerated list
built from the worldgen mod's own biome names would therefore miss every vanilla biome the mod merely
reshapes — and that mod may contribute only one ocean biome while its terrain shaping covers all of
them. Confirm the merge with two reads before writing the gate:

```sh
unzip -l <worldgen>.jar | grep 'worldgen/biome/' | wc -l          # how many it DEFINES
unzip -p <worldgen>.jar 'data/minecraft/tags/worldgen/biome/is_deep_ocean.json'
```

**`replace` is the whole answer, so read it every time.** `replace: true` means the listed values are
the *entire* membership and vanilla biomes are gone; `false` means union. Getting this backwards
excludes the majority case silently.

**A biome id that is referenced is not a biome id that exists.** A tag can name a biome the jar never
defines, and the structure then never generates with no error anywhere. Verify every id you write is a
**defined** biome, by listing the jar's `data/<ns>/worldgen/biome/` entries (`--block`-style presence
check, not a grep over the whole jar), and mark optional entries with `"required": false`.

Runtime confirmation that the gate matched, cheap and decisive:

```
execute if biome <x> <y> <z> minecraft:deep_ocean     -> Test passed
```

**Never read zero spawns as a finding on a fresh world.** Spawn gates routinely include
`world_age.min_days`, an active-time window, player distance, and per-world caps — a freshly created
world on day 0 with a spectator player and an 8-second wait cannot produce spawns by construction.
Spawn density needs a real session and belongs in a build-phase playtest, not a pre-build gate.

## 3. Send the client straight into the world

Append to the launch argument list:

```
--quickPlayMultiplayer <host>:<port>
```

Also write `<gameDir>/options.txt` with `onboardAccessibility:false`, otherwise the first-run
accessibility dialog blocks a headless client forever with no way to dismiss it. Confirm arrival by
polling the server for the player name rather than trusting the client log.

## 4. Measure a geometric property, not pixel difference

**Reject frame-difference as a stability metric.** Mean absolute pixel difference between frames
reports the *subject's own animation* as instability. One core mod's animated dragon scored 475x
baseline this way; disabling that mod's own `turbulenceEnabled` and `cameraRollEnabled` did not move
the number (4.80 -> 4.79), proving the metric was reading animation. A difference metric cannot
distinguish the subject from the camera.

Measure the thing that only the property under test can change. For camera roll, that is the horizon:
in a flat superflat world under open sky, the sky->terrain boundary is level iff the camera is level.

Detector shape (see `scripts/measure_camera_roll.py`):

1. per column, walk down to the first non-sky pixel that stays non-sky for several rows (so clouds,
   leaves and a subject's silhouette do not trigger it)
2. RANSAC a line through those points — a least-squares fit alone smears over vertical scenery and
   produces confident nonsense
3. report `atan(slope)` in degrees, plus inlier count and residual

**Calibrate before reporting.** Rotate a real captured frame through known angles and recover them:

```sh
python3 scripts/measure_camera_roll.py --calibrate frame.png
```

A correct detector recovers the applied angles within a fraction of a degree and exposes a constant
offset, which you then subtract from the reported figures. An uncalibrated version of this reported
15 deg of roll on a level camera; the residual (tens of pixels) was the giveaway that it was fitting
scenery, not the horizon.

Interpretation bands for a mounted-at-rest camera check:

| Result | Reading |
|---|---|
| roll within ~1 deg of the on-foot baseline, frame-to-frame spread < 1 deg | no tug-of-war |
| large constant offset | one mod's camera transform is winning outright |
| oscillation / drift across frames | genuine two-camera fight |

## 5. Capture the game window, not the X root

`xvfb-run -a` picks a display, and **stale displays from earlier runs remain in the process list**, so
"the first Xvfb" is frequently not yours. Resolve from the client process itself:

```sh
CLIENT=$(for p in $(ps -eo pid,comm | awk '$2=="java"{print $1}'); do
  tr '\0' ' ' < /proc/$p/cmdline 2>/dev/null | grep -q BootstrapLauncher && echo "$p"; done | head -1)
DISP=$(tr '\0' '\n' < /proc/$CLIENT/environ | grep '^DISPLAY=' | cut -d= -f2)
XAUTH=$(ps -eo args | grep "[X]vfb $DISP " | sed -E 's/.*-auth ([^ ]+).*/\1/')
WID=$(DISPLAY=$DISP XAUTHORITY=$XAUTH xdotool search --name Minecraft | head -1)
DISPLAY=$DISP XAUTHORITY=$XAUTH import -window "$WID" shot.png
```

A root capture embeds the game window at an offset inside a larger canvas with black borders, which
breaks any per-column measurement that assumes the frame is the world.

## 6. Attribute every disconnect before passing a "stays connected" criterion

"The player stayed connected" is easy to pass on a session that quietly dropped, and easy to fail on a
drop you caused yourself. Separate the two by reading the reason string, not the presence of a drop.

```sh
grep -h -iE 'Client disconnected with reason|kicked|Lost connection|Internal Exception' client.log | sort | uniq -c
# server-side, which names the cause the client often does not
grep -h -iE 'lost connection|was kicked|left the game' server/logs/latest.log | tail
```

Read it as a table:

| Evidence | Cause | Verdict |
|---|---|---|
| `lost connection: Disconnected`, no reason string, 0 `[ERROR]`/`[FATAL]` | client process ended | harness — your kill or a hold window expiring |
| `Client disconnected with reason: <text>` | server rejected the client | real; read `<text>` |
| `was kicked for floating too long` / `Flying is not enabled` | `allow-flight` off | harness config |
| a kick or `SocketException` with an exception stack in the client log | mod or network | real; capture the stack |

Two harness habits remove most of this class of noise:

- **Give the run window a large margin and assert liveness, not presence.** A hold window that expires
  mid-test ends the client cleanly — indistinguishable from a crash in a log tail. Size it well past the
  longest expected run and poll `list` before each phase, aborting loudly when the player is absent.
- **Never use a shell `pkill -f <pattern>` to clean up between runs.** The pattern matches the shell
  running the pkill, so the command kills itself and the run dies with signal 15 in the middle of
  whatever it was doing. Find the pid by scanning `/proc/<pid>/cmdline` for `BootstrapLauncher` and kill
  that number.

## 7. Teardown

Stop the client, `stop` the server over RCON, then confirm nothing is listening:

```sh
ss -ltnp | grep -E ':<gameport>|:<rconport>' || echo clean
```

A `java` process stuck in state `Z` with a `[java] <defunct>` command line is a reaped zombie child,
not a running server — check ports rather than process count before concluding the teardown failed.

### A second test rig will collide with the first on 25565, and killing the wrapper does not free it

Two rigs (an original playtest server and a fresh world for a structure gate) cannot both bind the
default game port. The second dies at `io.netty.channel.unix.Errors$NativeIoException: bind(..) failed:
Address already in use` followed by `IllegalStateException: Failed to initialize server` — which reads
like a mod defect and is purely a port collision. Give every concurrent rig its own `server-port` and
`rcon.port` in `server.properties`, and dedupe by key rather than appending (see §1).

**The launched `java` process is not the pid the background task reports.** The shell wrapper that
`cd`s and `exec`s the JVM is the tracked pid, while the server itself is a separate process; killing
the wrapper leaves the JVM holding both ports indefinitely (it keeps answering RCON, so it looks
healthy). Free a port by the **owner** of the port, resolved from the socket, never by the task id:

```sh
ss -ltnp | grep ':25565' | grep -oE 'pid=[0-9]+' | cut -d= -f2
```

After any `kill -9` of a server, stop the client too before relaunching it: a client left connected to
a killed server reconnects into `java.util.zip.DataFormatException: incorrect data check` on the
packet stream, which looks like a protocol/compression defect and clears on the first clean restart.
