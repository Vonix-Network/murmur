# Server-side effects: particles, sounds, and other client-visible output

How to emit visual/audio effects from a dedicated server, and how to prove they actually
reach clients. This is the class of bug where every signal looks green and the player sees
nothing.

---

## `Level.addParticle` is a client render hook — empty on a dedicated server

`Level.addParticle(ParticleOptions, x, y, z, dx, dy, dz)` and
`Level.addAlwaysVisibleParticle(...)` are **not** broadcast APIs. Their body in the vanilla
server jar is literally:

```java
public void addParticle(...) { return; }        // no-op
```

`ServerLevel` does **not** override either method. So on a dedicated server:

- the call compiles,
- the enclosing tick handler runs,
- every coordinate is computed correctly,
- and every particle is silently discarded.

No exception, no warning, no log line. `addParticle` is called by the *client* level
renderer; on the server it is an inherited stub.

**Rule:** any effect that must be seen by players goes through
`ServerLevel.sendParticles(...)`, never `addParticle`.

```java
// WRONG — silently does nothing on a dedicated server
serverLevel.addParticle(options, x, y, z, 0.0, 0.04, 0.0);

// RIGHT — builds and broadcasts a ClientboundLevelParticlesPacket
serverLevel.sendParticles(options, x, y, z,
        1,          // count
        0.0, 0.04, 0.0,   // dx, dy, dz spread
        0.0);       // speed
```

### Signatures worth knowing

```java
// broadcast to everyone who can see the position
int sendParticles(T type, double x, double y, double z, int count,
                  double dx, double dy, double dz, double speed)

// broadcast to one player only (respects their view distance; "longDistance" overrides)
boolean sendParticles(ServerPlayer player, T type, boolean longDistance,
                      double x, double y, double z, int count,
                      double dx, double dy, double dz, double speed)
```

`count` matters: `addParticle` was "count-free" because it spawned exactly one particle,
which is why per-particle loops were written against it. With `sendParticles` you pass the
count you want at one position, so a ring of N particles wants either N calls with
`count = 1` or one call with a spread. Do not forward a loop written for `addParticle`
without deciding which of those you want — forwarding it verbatim emits `count` particles
per loop iteration.

### Same trap, other names

Check for the same client-only shape before shipping any effect:

- `Level.addParticle` / `addAlwaysVisibleParticle` — empty on server, as above.
- `level.playLocalSound(...)` — client-only; the server counterpart is
  `ServerLevel.playSound(null, x, y, z, sound, source, volume, pitch)`.
- `Level.levelEvent(...)` vs `ServerLevel.levelEvent(...)` — the server form takes a
  nullable player or broadcasts; verify which overload you bound to.
- Screen shake, camera effects, HUD overlays: **client-only by definition**. A server-side
  mod cannot draw them; it can only send a custom payload that a client-side component
  interprets. Do not claim to have shipped one from a server-only jar.
- Anything named `...Local...` or taking a `LocalPlayer`/`Minecraft` argument is client-side.

### Verifying which method a jar actually calls

Do not trust source or comments — a shipped jar can be built from a different tree than the
checkout. Disassemble the artifact:

```bash
mkdir -p /tmp/jarcheck && cd /tmp/jarcheck && unzip -oq /path/to/mod.jar
javap -c -p -classpath . com.example.mymod.trail.TrailTicker \
  | grep -E "Method net/minecraft.*(addParticle|sendParticles|playSound|levelEvent)"
```

A comment claiming "this is the cross-platform broadcasting API" sitting next to an
`addParticle` call is a real, shipped pattern — the comment was written from the intent, not
the implementation.

---

## Proving an effect reaches clients without a human player

`Done (Xs)!` proves the server booted. A green command reply proves Brigadier parsed your
input. **Neither proves a particle was sent.** Measure the packets.

### 1. Count the clientbound packet

Drive a real protocol client and count `world_particles` packets. A headless bot library
(e.g. mineflayer against an `online-mode=false` server) is enough — no GUI, no GPU, no
human.

```js
let counts = {}
bot._client.on('packet', (data, meta) => {
  counts[meta.name] = (counts[meta.name] || 0) + 1
})
```

Run **two windows against the same session**:

```text
baseline:  feature OFF, player standing still   -> expect ~0
under test: feature ON, player moving           -> expect > 0
```

A `0` in the baseline is what makes the second window meaningful; a nonzero-under-test result
with no baseline can be ambient world effects.

### 2. Always run a positive control

When the measured count is `0`, the null hypothesis is "my harness does not decode this
packet type", not "the feature is broken". Separate them with a **vanilla** command that
uses the correct API, fired at the same player:

```
execute at <Player> run particle minecraft:flame ~ ~1 ~ 1 1 1 0.1 50
```

- Control packet **arrives** → packet path and decoder are fine → the defect is in the mod.
- Control packet **also absent** → your harness is wrong; fix it before drawing conclusions
  about the mod.

Without this step a harness bug reads as a product verdict.

### 3. Keep the bot alive long enough to be a valid test

A bot on a headless server is subject to normal gameplay. A mob that spawns and kills it
mid-window produces a truncated measurement that looks like `0`.

```
difficulty peaceful
gamerule doMobSpawning false
gamerule doDaylightCycle false
time set noon
kill @e[type=slime]
```

Watch for a reconnect inside one run — a re-spawn message in the middle of a measurement
window means the earlier counts are void, not that the window is short.

---

## Standing rules

- A cosmetic or effect feature is **not** verified by: jar loading, `@Mod` constructor firing,
  command registration, config generation, command success replies, or player-state
  persistence. Each of those can pass on a mod that renders nothing. The gate is the packet
  count (or the equivalent observable effect).
- Probe the **shipped artifact**, not the source tree. Extract and `javap` it. A fix branch
  that was never built, or a `dist/` directory of hand-copied jars, will not match what users
  download — compare sha256 against the published checksum before claiming the artifact you
  tested is the artifact users get.
- "It degrades gracefully / admins can still use it" claims need the absent-dependency path
  executed. A permission bridge that returns `false` when its optional dependency is missing
  turns every gated feature off for everyone including operators — the opposite of graceful.
  Test with the dependency genuinely absent, not just installed-and-working.
- Jars checked into `dist/` and also attached to a release are two artifact sets with one
  version number the moment either is rebuilt. Prefer the CI-produced release asset; if both
  exist, diff their sha256 and report the divergence.
