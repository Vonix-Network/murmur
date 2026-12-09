# Bounding an unbounded entity population without editing world files

Use when a modded pack accumulates entities faster than anything removes them and
the source is either unknown or cannot be closed. The deliverable is containment,
not a source fix dressed up as one.

## Decide the shape before writing code

Two facts make containment correct even when causality is unresolved:

1. **Prove nothing removes the entity.** Check the mod's `requiresCustomPersistence()`
   and `isPersistenceRequired()` overrides and read vanilla `Mob.checkDespawn`'s
   early-return. If both hard-return `true`, no config key that only gates
   `super.checkDespawn()` can ever matter — a population ceiling is the only lever.
2. **Prove the population is unbounded.** Confirm no cap, no cull-by-distance, no
   natural despawn. If a ceiling exists anywhere, fix that instead.

Containment is defensible with only these two. Do not gate it on naming the
producer; a gate aimed at an unproven source is a guess that also removes the
evidence you needed.

## Hook selection: verify capability, never infer it

For KubeJS on NeoForge, the spawn-family hooks differ in ways that decide whether
the fix is possible at all. Verify each with `javap` against the installed jar
before designing around it.

| Hook | Backing event | Cancellable | Exposes `loadedFromDisk` |
|---|---|---|---|
| `EntityEvents.spawned` | `EntityJoinLevelEvent` | **yes** — KubeJS applies it via `EventResult.applyCancel(ICancellableEvent)` | **no** — the wrapper `EntitySpawnedKubeEvent` carries only `entity` and `level` |
| `EntityEvents.checkSpawn` | `FinalizeSpawnEvent` | yes | n/a |

Consequences that are easy to get wrong:

- **`checkSpawn` does not fire for `addFreshEntity`.** A mob created by mod code or
  by another mod's spawn routine never reaches `FinalizeSpawnEvent`, so a gate
  written there misses precisely the case being investigated.
- **`spawned` cannot distinguish a fresh spawn from a disk load**, because the
  KubeJS wrapper does not forward `loadedFromDisk()` even though the underlying
  NeoForge event has it. "Refuse entities restored from an existing save" is
  therefore not implementable through KubeJS; it needs a companion mod or a
  repeated removal pass. Do not write a rule that assumes the flag is reachable.
- Confirm cancellability by reading the handler that posts the script event and the
  event's own `implements ICancellableEvent`, not by assuming that a hook about
  spawning can refuse a spawn.

## Density check must be section-bucketed

A per-spawn `getAllEntities()` scan is O(n²) and gets worse exactly when the
population is large — the case the cap exists for. Use
`Level.getEntities(EntityTypeTest, AABB, predicate)`, which is bounded by the box
and section-indexed:

```js
const $AABB = Java.loadClass('net.minecraft.world.phys.AABB')
const $EntityTypeTest = Java.loadClass('net.minecraft.world.level.entity.EntityTypeTest')
const $Entity = Java.loadClass('net.minecraft.world.entity.Entity')

const box = new $AABB(x - R, y - R, z - R, x + R, y + R, z + R)
const near = level.getEntities($EntityTypeTest.forClass($Entity), box,
                                e => String(e.type) === id).size()
```

## Cap values and what they mean

- Cap **by locality**, not only globally: a global cap alone lets one doorway become
  the pile while the total looks acceptable.
- Set the local cap above a healthy natural concentration (a normal roost is 1–2)
  and far below the observed failure. A cap that forbids legitimate worldgen is a
  new bug.
- Count every variant that shares the behaviour. A gate on one entity id misses the
  sibling types that reproduce the same way.

## Order of operations

Gate first, drain second — in that order, and only then touch config.

1. **Measure read-only on a disposable copy.** Population by dimension; a sample of
   persisted-NBT field sets; and a bounded join-event count compared against the
   stored count. If joins greatly exceed what is stored, something is creating them
   live and that is the real lead.
2. **Ship the gate and verify it refuses** before removing anything. A drain without
   a live gate refills during the drain and destroys the measurement. See "Verify the
   counter before trusting the gate" below — this step is where a false pass is most
   likely.
3. **Drain with a verified backup.** Prefer a repeated bounded removal pass per load
   window over region-file surgery. Prove the backup restores before relying on it.
4. **Document inert config keys** rather than presenting them as controls — a key
   whose branch is unreachable misleads the next operator. Changing it is a config
   edit and needs its own authority.
5. **Treat re-accumulation after the gate as evidence**, not nuisance: it is the
   live demonstration of the still-unknown source.

## Verify the counter before trusting the gate

A gate that refuses everything and a counter that counts nothing produce **the same
output**: zero. If the measurement harness is broken, "the cap rejected all 24
spawns" and "my harness cannot see entities" are indistinguishable, and the run
looks like a pass.

Cause an entity to exist by a route you control, then confirm **three independent
witnesses** agree before running the A/B:

1. the mod's own log signature for a created entity (a load/read line, a spawn log);
2. a vanilla ground-truth command such as `execute if entity @e[type=<id>] run say …`;
3. the script API's own count (`getAllEntities()`, typed AABB query).

If (1) says the entity was built and (2)/(3) report zero, the harness is broken —
stop and fix it. Do not proceed to a capped-vs-uncapped comparison, and do not
report the gate as working. An unverified gate is reported as unverified; shipping
it as proven means a future session trusts a control that has never been shown to
work.

Practical notes that saved time:

- Load the target chunks explicitly with `forceload` before summoning anything. A
  summon at distant coordinates, and even at world spawn in a player-less window,
  fails into unloaded chunks and reads as "gate refused it". See "`forceload` is
  mandatory" below.
- Rhino rejects a second `var x` in the same scope, so wrap probe code in an IIFE and
  build loop coordinates without redeclaring names, or the scheduled callback throws
  and never reports.
- A killed test server leaves `session.lock`; clear it and confirm the port is free,
  or the next launch dies with `DirectoryLock$LockException` before any test runs.

## `forceload` is mandatory for every entity probe

In a player-less test window, entities placed in unloaded chunks are discarded and
`@e` returns nothing. This produces a **false zero** that reads exactly like "the
gate refused every spawn" or "nothing is piling up". Measured on a real pack: a
summoned pig plus two summoned dragons reported `0` through every path — KubeJS
`getAllEntities()`, the typed AABB query, and `execute if entity` — and every count
became correct the moment the chunks were force-loaded.

So before summoning or counting anything:

```
forceload add <x1> <z1> <x2> <z2>     # block coords, MUST be multiples of 16
```

- Summons must land **inside** the loaded box. An entity 100 blocks outside it is
discarded and reads `0`.
- `forceload add` takes x/z only — no y, no dimension argument. Use
  `execute in <dim> run forceload …` for other dimensions.
- Always `forceload remove …` afterwards. Leaving tens of chunks force-loaded on a
  live server is an effect nobody asked for.
- A short box is enough for a probe (32×32 blocks); a survey of a known pile needs
a box covering its whole region file (region `r.X.Z` spans x `X*512 … X*512+511`,
  z `Z*512 … Z*512+511`).

Corollary for the pile itself: the population only grows while those chunks are
loaded, so "it grows whenever the chunks load" is a chunk-loading observation, not
a chunk-load spawner.

## When the owner has no shell — deliver console commands, not scripts

A hosted Minecraft server often exposes only a web panel: no shell, no Python, no
Java, no file access. A scanner script or a KubeJS file is then **undeliverable**,
no matter how well verified. Ask (or establish) the access surface before choosing
the deliverable shape, and default to commands that can be pasted into a console.

Working command patterns for an entity census and a bounded removal:

```
scoreboard objectives add cnt dummy
scoreboard players set dragons cnt 0
execute store result score dragons cnt run execute if entity @e[type=<id>]
scoreboard players get dragons cnt
```

```
kill @e[type=<id>,x=<x>,y=-64,z=<z>,dx=<size>,dy=384,dz=<size>]
```

- `dx/dy/dz` are **sizes, not end coordinates** — the most common silent no-op.
  A volume kill that matches nothing reports "No entity was found" while the
  population is untouched.
- `y=-64` with `dy=384` spans the full world height.
- Scale the box to the area actually force-loaded, or the selector matches nothing.
- Read persisted entity NBT with `execute as @e[type=<id>,limit=N] run data get
  entity @s <Key>`, which works from the console and needs no file access.
- `runCommandSilent` returning `undefined` is not a result — do not build a verdict
  on its return value; capture the effect (a score, a log line) instead.

## Pitfalls

- Lowering a spawn-probability or breeding-time config is not containment. Raising a
  timer only slows a pile and hides the mechanism; lowering it accelerates it.
- Do not present a density cap as having fixed the cause. It bounds a symptom while
  causality is open, and must be described that way.
- A spawn gate that only stops `checkSpawn`-path mobs, or only one entity id, or that
  scans the whole level per spawn, is a false fix — each passes a casual test and
  fails the real one.
