# Offline player, live `playerdata` write through the Pterodactyl panel

> **Automated:** `scripts/set_player_location.py <player> --server <id>` (destination from `scripts/get_spawn_location.py`) performs this entire sequence (Steps 0-6, including the rename backup, size+sha256 gate, temp-name promote, and read-back) in one command. Read this reference only for the manual path, a spawn-point edit, or when auditing what the tool did.

Mode A2 of the parent skill. The player must be moved but is offline, so no `teleport` can run and the only lever is `/world/playerdata/<uuid>.dat` on the live server.

Panel client API only — no MCP file tools required, no server restart. Paths below assume TGH layout (`/world/playerdata`); read the real path from `<level-name>` in `server.properties` when it differs.

## Why each gate exists

| Gate | What it prevents |
|---|---|
| Fresh roster read first | An online player's live entity re-saves over your file at next save/chunk-unload; the edit silently vanishes |
| Rename backup, not copy | A copy costs bandwidth and leaves two writes; a rename is atomic and is itself the rollback |
| Temp-name upload | A direct upload that truncates leaves the player with a corrupt `.dat`; the temp name keeps the live file intact until the bytes are proven |
| Size **and** sha256 verify | The wings upload route can return `200` for a body it did not persist, and can silently persist a partial body |
| Post-rename read-back + NBT parse | Proves the bytes at the final path, not just that an HTTP call returned `204` |

## Endpoints

All under `GET|PUT|POST {PANEL}/api/client/servers/{sid}/...` with `Authorization: Bearer <client key>`.

- `files/list?directory=<urlencoded dir>` — enumeration
- `files/download?file=<urlencoded path>` → `attributes.url`, a **wings** signed URL; fetch it separately with no panel auth header
- `files/upload` → `attributes.url`; POST multipart to `<url>&directory=<urlencoded dir>`
- `files/rename` PUT with `{"root": <dir>, "files": [{"from": <name>, "to": <name>}]}`

Directory listings report directory sizes as `0`. Do not use them to compute usage.

## The sequence

```python
UID = '<uuid>'; DIR = '/world/playerdata'

# 0. roster — player must be absent
#    (see parent skill: prefer the log line, quote its timestamp)

# 1. download the live file through the signed URL to a local working copy
live = dl(f'{DIR}/{UID}.dat')            # signed-URL fetch helper
verify_roundtrip(live)                    # serializer must be byte-identical before editing

# 2. build the candidate offline (see NBT rules below)
want = sha256(candidate)

# 3. rename the live file out of the way — this IS the backup
backup = f'{UID}.dat.pre-<reason>-{utcstamp()}'
rename(DIR, UID + '.dat', backup)

# 4. upload under a temp name, then verify on the node
tmp = f'hermes-upload-{UID}.dat'
upload(candidate, tmp, DIR)
assert listing_size(DIR, tmp) == os.path.getsize(candidate)
assert sha256(dl(f'{DIR}/{tmp}')) == want          # download it back and hash

# 5. promote
rename(DIR, tmp, UID + '.dat')
assert listing_size(DIR, UID + '.dat') == os.path.getsize(candidate)
assert tmp not in listing(DIR)
assert sha256(dl(f'{DIR}/{UID}.dat')) == want

# 6. parse the read-back, not just its hash
read_playerdata_pos(dl(f'{DIR}/{UID}.dat'))
```

Each step aborts before the next. If the upload size or hash check fails, the live file is still sitting under its `.pre-...` name — restore it by renaming back and stop.

## Rollback

Rename `<uuid>.dat.pre-<reason>-<stamp>` → `<uuid>.dat`, with the player still offline. Rename again rather than uploading the backup: the backup's bytes are already known-good on the node.

## NBT rules that bite

- **Dead-state:** `Health = 0.0` + `DeathTime > 0` means a pos-only edit is discarded on login — the client respawns at `SpawnX/Y/Z`. Also write `Health = max_health` (read `minecraft:generic.max_health` from `Attributes`; packs raise it), `DeathTime = 0`, `HurtTime = 0`, `Motion = [0,0,0]`, `FallDistance = 0`, `OnGround = 1`.
- **Gzip header matters for reproducibility, not for the game.** Write with `mtime=0` and a fixed level so repeated runs hash identically; MC accepts any valid gzip.
- **Only `Pos`/`Dimension`/death-state fields should change.** Diff the full key set before and after; an added or dropped tag means the serializer reshaped the record — refuse and do not upload.
- Mod capability blobs (`ForgeCaps`, `ForgeData`, mod namespaces) are preserved untouched. If one of them (a boss-mod instance id, a dungeon handler) can teleport the player back on join, say so in the report instead of promising the move is permanent.

## Picking the destination Y

Probe block occupancy at the destination before writing a Y, since `execute positioned` block reads work anywhere the chunk is loaded and cost nothing:

```text
execute if block <x> <y> <z> minecraft:air run say PROBE_<y>
```

A `say` that echoes identifies an air block. Sweep the candidate column (a few y values above and below the requested Y) and confirm solid ground below + clear space at the target. In game: if the requested Y lands inside terrain, write it and say so — the client resolves the collision; substituting an unverified "safer" Y is a silent coordinate change.

World spawn comes from `/world/level.dat` → `Data.SpawnX/SpawnY/SpawnZ` and `GameRules.spawnRadius`. It is frequently tens of thousands of blocks from the player's own `SpawnX/Y/Z` (their bed). Never assume `0 64 0`.

## Reporting

The owner needs, at minimum: before/after `Pos`+`Dimension`, every additional field you changed and why (name health restoration explicitly), the final file's size and sha256, both `.pre-...` backup names with their digests, the roster line proving the player was offline, and any mod subsystem that could re-move them.
