---
name: minecraft-player-progress-reset
description: Use when one MC player needs a reset, move, or NBT edit.
license: proprietary
author: Venix Agent
version: 1.2.0
category: minecraft
---

<!-- provenance: hermes-oro:minecraft/minecraft-player-progress-reset sha256:5efe8291f52b55df; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Minecraft per-player progress: reset, move, and playerdata edits

## When to Use

Use when the owner targets **one** player and asks to reset/wipe/"start fresh" their progress, move/teleport them, or change fields in their playerdata — live on a server, or as an attached file handed back. Covers the per-player file set (player/quest/FTB), UUID↔name resolution, and NBT field edits.

Not for a whole-world reset, not for rolling back griefing (see the rollback/audit skills), and not for permission changes.

Goal, live mode: one named player starts over or moves — while every other player and the running server are untouched. Do **not** stop or restart unless the owner explicitly asks; a hot operation works when the target is offline.

Goal, attached-file mode: a valid drop-in file plus a diff report, with no server touched at all.

Related: `pterodactyl-mcp-file-effectors` (MCP surface, signed URLs, effectors), `pterodactyl-permission-audits`. For **location-only** work — a player who is lost, stuck, in the void, or needs moving to given coordinates — use `minecraft-player-location-recovery` instead; it carries the console read commands, the symptom→cause triage, and the location-specific NBT rules. Come here when the deliverable touches progress, quests, claims, inventory, or a multi-file wipe.

## Two delivery modes — pick one before touching anything

| Input | Deliverable | Panel access |
|---|---|---|
| Owner names a player on a live server ("reset X", "move X to spawn") | The live file change on that server | Narrow, authorized, read-back required |
| Owner **attaches** a `playerdata` / `.dat` / `.snbt` file with the request | An edited file returned in chat | None |

An attached file is an offline edit. The owner wants bytes back, not a server operation: open no panel file route, send no console command, start no restart, delete nothing. Live cross-checks (which server the file belongs to, what the panel's own copy says) are optional support for the report — gather them only if they cost nothing, and **never mutate the panel copy of a file the owner is round-tripping themselves**, even to "sync" it.

If the owner narrows scope mid-run ("no need to change on server, just update the NBT and send back"), drop the panel plan on that message and re-deliver the artifact. Do not finish the live path first.

NBT surgery mechanics — the byte-exact round-trip proof, gzip output determinism, the `UUID` IntArray trap, and the required diff/preservation report — are in `references/playerdata-nbt-surgery.md`. Load it for any edit that is not a plain delete. For a position/dimension/spawn edit, run `scripts/edit_playerdata_pos.py <file> --pos X Y Z --dim <dimension>` instead of hand-writing the round-trip and gzip code: it refuses a lossy serializer, writes `<uuid>.dat` with a reproducible header, keeps `original.dat`, and emits the diff report. **`nbtlib.File.save()` cannot write to a buffer** — it takes a filename and rejects `buffer=`; serialize with `f.write(buf, byteorder=f.byteorder)` into an `io.BytesIO` and gzip that yourself.

To read a `.dat` without editing it (locate a player, check spawn or last death), run `minecraft-player-location-recovery` → `scripts/read_playerdata_pos.py <file>`.

## Owner authority boundary

A reset is destructive but narrowly scoped. Confirm two facts from the owner before deleting, and only these two:

1. **Target offline** — prove it (`list` in console, or log scan), never assume.
2. **Server may stay up** — if the owner says keep it online, keep it online.

"Back up current files" means the uuid-named files only, not a world archive. Never make a 15–25 GB `tar.gz` because the word *backup* appeared; that blocks the panel and is not what was asked.

If the owner sends corrections mid-run (e.g. "no need to stop server", "just the files/folders with the uuid"), treat them as narrowing the scope and drop the wider plan immediately.

## Exact file scope

Resolve UUID → name from `/usercache.json` (top-level) before touching anything. Then walk `/world` and collect every entry whose **name** contains that UUID. On a typical FTB/Forge pack the set is 9 files at depth ≤ 3:

| Path | What it holds |
|---|---|
| `world/playerdata/<uuid>.dat` + `.dat_old` | inventory, XP, position, health |
| `world/playerdata/<uuid>.cosarmor` | cosmetic armor (Cosmetic Armor Reworked) |
| `world/advancements/<uuid>.json` | advancements |
| `world/stats/<uuid>.json` | statistics |
| `world/ftbquests/<uuid>.snbt` | quest progression (large — tens of KB) |
| `world/ftbchunks/<uuid>.snbt` | claims |
| `world/ftbteams/player/<uuid>.snbt` | team membership / rank / color |
| `world/ftbessentials/playerdata/<uuid>.snbt` | homes, warps, `/back` |

Mods also create sibling dirs worth a check: `world/deaths/<uuid>/`, `world/idas/`, dimension folders, and any pack-specific `playerdata` copy. Enumerate, don't assume; the list above is a floor, not a ceiling.

## Shared world data: report, don't delete

Some per-player state lives **inside** shared NBT files as a keyed entry, not as a uuid filename. Confirmed carriers on FTB-era packs:

- `world/data/player_data_manager.dat` — uuid stored as **binary** (16 bytes, big-endian pair) under `playerDataList`
- `world/data/class_enhancement_data.dat` — uuid → class string (`necromancer`, `scum`, …)
- `world/data/TitaniumReward.dat` — `ConfiguredPlayers` set
- `world/data/BloodMagic-SoulNetworks.dat` — soul network entry per uuid

Gzip-wrap then scan for the ASCII uuid **and** both binary byte orders (`uuid.bytes`, and each 8-byte half reversed) before concluding a file is clean. Deleting these wipes other players; editing them is binary NBT surgery. Leave them, and tell the owner the exact list plus the user-visible effect (stale class/reward/soul-network rows only, no quest/chunk/team progression). Offer the NBT pass as a separate scoped job.

## Procedure

1. **Identify** — `/usercache.json` → name, uuid; `resources` → `current_state`; console `list` → prove the target is offline while N others are online.
2. **Enumerate** — paginated `files/list` walk of `/world` (depth 3, `per_page=200`), collect uuid-named files and dirs.
3. **Back up + hash** — download each file through the signed-URL lane, record `bytes`, `sha256`, `modified`, and a `size_match` flag per file into `MANIFEST.json`. Abort on any size mismatch.
4. **Make it durable** — scratch dirs are pruned; copy to a stable root (`DEV/<project>-player-resets/<Name>_<uuid8>_<UTC>/` for Linggango) and re-verify sha256 on the copy. Report the path.
5. **Delete** — `POST /api/client/servers/{id}/files/delete` with `{"root": <parent>, "files": [<name>]}`, one file per call. Loose files only; never pass a directory unless you re-read the walk output for it first.
6. **Verify twice** — re-list every parent dir (expect zero uuid entries), then a full recursive `/world` rescan for the uuid in any name. Report both counts plus the new total file count.
7. **Confirm liveness** — `resources` still `running`, console `list` still shows the other players.
8. **Clean up** — delete the scratch working dir and report what was removed.

## Panel Client API gotchas

- **Cloudflare 403 `error 1010`** on `files/list` with a default client: send a normal browser `User-Agent` (the MCP sets one; bare `curl`/`urllib` does not). Symptom is `browser_signature_banned`, not auth failure.
- **MCP `get_server_file_manifest` can 500** with `DaemonConnectionException` on some directories while the same `files/list` route works fine over the raw API. Fall back to the API, don't retry the MCP.
- **`delete_server_file` defaults to `dry_run=True`** and refuses directories — for a multi-file reset the API batch call is cleaner than 9 MCP calls.
- **`files/download` returns JSON** `{"attributes":{"url":...}}` — a signed Wings URL. Fetch that URL with **no** panel `Authorization` header, and never print it.
- **`/resources` nests the metrics** under `attributes.resources` (`current_state` is a sibling). Reading `uptime`/`memory_bytes` off the top level raises `KeyError`.
- **The `list` reply is console-frame output, never log output.** `logs/latest.log` carries joins, leaves, deaths, and mod lines — the `There are N of a max of M players online:` reply exists only as a `console output` frame on the panel websocket. Grepping `latest.log` for it returns nothing and reads as a broken command. Use the websocket (`pterodactyl-game-server-ops`, "Console commands from a read-only profile") and keep the socket open long enough to capture the reply.

## What a fresh join looks like

Expect a brand-new `playerdata`, no quests/claims/team/advancements/stats. Starter gear and "first join" challenge grants (Enigmatic Legacy, Armageddon Mod) fire again as normal new-profile behaviour — say so up front so the owner doesn't read it as leftover state.
