# Verified command surface and Brigadier traps

Depth reference for `minecraft-player-location-recovery`. Load when you need console syntax
confirmation on a version/pack you have not probed, or when a command fails and you must decide
whether the *form* is absent or your *argument* was bad.

Everything below was executed through the console websocket and returned the shown output on a
1.20.1 Forge pack. **Re-verify on a different MC version before trusting the version-specific
rows** — the general lesson (probe, do not assume) outlives the table.

## Read commands

| Command | Verified result |
|---|---|
| `data get entity <player> Pos` | `[1453.95d, 71.0d, 1382.73d]` |
| `data get entity <player> Dimension` | `"minecraft:overworld"` |
| `data get entity <player> SpawnX` | `1437` |
| `data get entity <player> LastDeathLocation` | `{pos: [I; 1453, 93, 1454], dimension: "minecraft:overworld"}` |
| `data get entity <player> Health` | `42.0f` |
| `data get entity <player> Rotation` | `[5.52f, 22.55f]` |
| `list` | `There are 2 of a max of 20 players online: a, b` |
| `forceload query` | `No force loaded chunks were found in minecraft:overworld` |
| `forceload query 300 300` | `Chunk at [18, 18] in minecraft:overworld is not marked for force loading` |

## Brigadier traps, settled by parse-first zero-effect probes

| Probe (never touches a real entity) | Result | Meaning |
|---|---|---|
| `data get entity <offline-player> Pos` | `No entity was found` | Not loaded — player is offline |
| `data get entity <unknown-name> Pos` | `Invalid name or UUID` | Typo / never joined — a different cause |
| `execute as @e[tag=<never-matches>] run teleport @s 100 64 100` | parses clean | `teleport` with 3 coords is valid |
| `execute as @e[tag=<never-matches>] run tp @s 100 64 100` | parses clean | `tp` alias with 3 coords is **also** valid |
| `execute as @e[tag=<never-matches>] run teleport @s 100 64 100 minecraft:overworld` | `Incorrect argument for command` | This version has **no** 4-arg "coords + dimension" form |
| `execute in minecraft:the_nether as @e[…] run teleport @s 100 64 100` | parses clean | Cross-dimension move = `execute in` + `teleport` |
| `execute in infinity:generated_878312763 run …` | `Unknown dimension '…'` | A NBT `Dimension` value can name a world that no longer exists |
| `execute positioned X Y Z run data get block …` at unloaded coords | `That position is not loaded` | Block probes need a loaded chunk |

### Never record a syntax limitation from one failed send

An unresolvable argument (typo'd player, empty server) and a genuinely absent command both surface
as `Incorrect argument for command`, so a single failure cannot distinguish them. Settle it with a
never-matching selector before writing the limit down:

```text
execute as @e[tag=hermes_syntaxprobe_never_exists_zz] run <command under test>
```

Parses clean → the form exists and the earlier failure was the argument. Errors → the form is
absent. Do not use `@e[limit=0]` as the probe; `limit` must be ≥ 1 and fails on its own.

A false "this pack doesn't support X" written into a skill makes every later session work around a
limit that never existed. The cost of the probe is a handful of grep-able `say` lines in the log;
the cost of a wrong limit is permanent.
