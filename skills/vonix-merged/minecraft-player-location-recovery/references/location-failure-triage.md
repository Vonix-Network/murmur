# Location failure triage — symptom → cause

Work top to bottom. Each row assumes you already ran `locate_player.py` and have the player's real `Pos`, `Dimension`, and roster state. **Do not act on the player's description alone** — the description and the stored state disagree often enough that the disagreement is the diagnosis.

## Decision table

| Observed state | Likely cause | Correct recovery | Wrong move |
|---|---|---|---|
| `Dimension` is a mod id (`infinity:generated_…`, `pack:some_world`) and the player is fine otherwise | The dimension was removed, renamed, or never existed in this pack version | Teleport to a valid dimension + safe coords | Re-saving the same `Dimension` value; it will bounce again |
| `Dimension` valid, `Pos` at extreme coords (hundreds of thousands) with `Y` at build ceiling | Mod-driven teleport into ungenerated chunks (advancement/ability far-cast) | `teleport` back to spawn or a known-good base | Deleting `playerdata` — loses inventory for a position bug |
| Server-wide `Can't keep up!`, tick mean > 45 ms, memory > 90% | Tick starvation: chunk packets never ship, client renders void | Announced restart (see `pterodactyl-game-server-ops`) | Teleporting — the new position may also fail to stream |
| One player only, server healthy, others fine, client shows black/stale world | Client-side desync — stale chunk bubble | Ask for F3+A; if it persists, kick for reconnect | Repeated teleports; each one re-sends a position the client cannot render |
| `Pos` Y=319 or negative deep, `OnGround` irrelevant | Teleport-out ceiling or void fall from a pack mechanic | Teleport to ground; check `LastDeathLocation` for where they fell from | Setting `OnGround=1` in NBT — you did not check the block |
| Player is **offline** (`No entity was found`) | Not loaded: they left, or never joined this server | Read stored position from `playerdata` file; edit offline; or wait for join | Trying console `tp` on an offline name — it will not resolve |
| `data get entity` returns `Invalid name or UUID` | Wrong name / wrong server / account never joined here | Re-check `usercache.json` and the server identity | Treating it as "offline" — different message, different cause |
| `Pos` is correct but player reports being stuck inside blocks | Destination was solid terrain | Teleport to a verified-open Y | Guessing a new Y and calling it fixed |
| Player in a dimension the mod no longer registers, and console rejects `execute in` | Dimension registry changed under old NBT | Overworld/valid-dimension teleport; note that the old value is dead | Assuming the pack still has that dimension |

## Diagnostic order that earns its keep

1. **`list`** — is the player even connected? A "stuck player" who is offline is a file job, not a console job.
2. **`data get entity <p> Dimension`** — the single most common root cause. Players report "lost" when they are simply in a mod dimension they entered by accident.
3. **`data get entity <p> Pos`** — only meaningful together with the dimension.
4. **`data get entity <p> LastDeathLocation`** — tells you where they actually were when things went wrong, which is usually more informative than where they respawned.
5. **`forceload query <x> <z>`** — cheap check whether the destination chunk is loaded at all.
6. **Server tick health** — last, because if this is the problem, no amount of teleporting fixes it.

## Reading a `data get` reply correctly

- `[1453.95d, 71.0d, 1382.73d]` — the `d` suffix means double. Coordinates are `X Y Z` in that order, and `Y` is **feet**, not eyes.
- `{pos: [I; 1453, 93, 1454], dimension: "minecraft:overworld"}` — `LastDeathLocation`. The `I;` prefix means int array. No decimal points: death records are block-aligned.
- `42.0f` — the `f` suffix means float. Health is in half-hearts: `42.0f` = 21 hearts.
- `"minecraft:overworld"` — quoted string. An unquoted value would be a numeric or a boolean.

## Coordinates: what "300 68 300" means

Write exactly the numbers given: `300.0 / 68.0 / 300.0`.

- **Do not recenter to block middle (`300.5`).** That is a different position, and an unreported rounding is indistinguishable from a bug.
- **Do not adjust Y.** If `68` might be inside terrain, the client pushes the player out on join. A guessed "safe" Y is a silent coordinate change you cannot defend.
- **`Pos` is feet-position.** A player at `Y=68` occupies `68.0`–`69.8`. Block `Y=68` is the block their feet are in.
- **Spawn is separate.** `SpawnX/Y/Z` + `SpawnDimension` control respawn and the compass. Moving `Pos` alone leaves the bed where it was.

## Delivering a file instead of a live change

When the owner attaches a `.dat`, the deliverable is bytes back, not a server operation.

- **No upload, no panel write, no console command, no restart** — even if the panel is reachable and the copy looks stale.
- **Never "sync" the panel copy** of a file the owner is round-tripping. That overwrites their source of truth with your edit and destroys the ability to compare.
- **State which version/pack the file belongs to**, derived from `DataVersion` + the mod namespaces in the NBT. If the panel's live file for the same UUID has a different `DataVersion`, the attached file is a different install — say so rather than naming a server.
- **Ship `original.dat`** beside the edit so the owner can diff or revert.
- **Report siblings untouched:** `.dat_old` can resurrect the pre-edit position if Minecraft falls back to it, and `.cosarmor` holds cosmetic armor separately.

## Verified behaviour to re-check per version

Command syntax is version-specific. Treat these as the current answer, and re-probe with a never-matching tag selector (`execute as @e[tag=<never-matches>] run <cmd>`) on a different MC version before relying on them.

- `data get entity <p> Pos|Dimension|SpawnX|LastDeathLocation|Health|Rotation` all return their value; `list` returns the roster; `forceload query` works.
- **Present:** `teleport @s x y z`, `tp @s x y z`, `execute in <dim> run teleport @s x y z`, `spawnpoint @s x y z`.
- **Absent:** `teleport @s x y z <dimension>` (4-arg form) → `Incorrect argument for command`. Cross-dimension moves need `execute in <dim> as <target> run teleport …`.
- **Attribution trap:** `teleport <unknown-name> 0 64 100` returns `Incorrect argument for command`, which reads like bad syntax but is caused entirely by the unresolvable argument. Never record a syntax limit from one failed send; confirm with the tag probe first.
- **`DataVersion` decides the server.** An attached file whose `DataVersion` and size disagree with the panel's live `<uuid>.dat` for the same UUID is a different install, not a stale save — say so rather than naming a destination. A console `execute in <dimension>` answering `Unknown dimension` proves the world the file names does not exist there.
