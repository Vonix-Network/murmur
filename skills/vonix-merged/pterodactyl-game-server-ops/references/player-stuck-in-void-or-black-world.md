# Player stuck in void / "black world" / can't interact

Triage flow when a player reports being unable to do anything, seeing a black/void world, chunks not loading, or being unable to move/interact — but the server is up and other players are fine.

## The classic misdiagnosis: "playerdata corruption"

Operators often first-guess corruption. **Verify before touching `.dat`.** Real corruption is rare; the symptom overlaps with several benign causes.

### Small `.dat` file is NOT a corruption signal

A player's `<uuid>.dat` under `/world/playerdata/` can legitimately be as small as **~1.4 KB** for a brand-new player. Do NOT infer corruption from size alone.

**New-player fingerprint** (all of these together = fresh player, not corruption):
- `Tags` contains a first-join marker (e.g. `collective.firstJoin.starterkit`)
- `Inventory` has 1-3 items matching a known starter kit (guide book + starter satchel is typical on Berk / HTTYD packs)
- `XpTotal = 0`, `XpLevel = 0`
- `Health = 20.0`, `foodLevel = 20`
- `/world/stats/<uuid>.json` shows `minecraft:play_time` under a few thousand ticks (< ~5 min)
- `/world/advancements/<uuid>.json` shows only the first-join / starter-tree advancements

**Actual corruption fingerprint** looks different:
- `.dat` fails to gunzip (`file <uuid>.dat` → not gzip, or truncated stream)
- Gunzip succeeds but NBT parse throws (`nbtlib.load()` raises)
- NBT parses but **required top-level keys missing** (no `Pos`, no `Inventory`, no `Dimension`, no `UUID`, no `DataVersion`)
- File is byte-identical to `<uuid>.dat_old` **AND** both are noticeably smaller than the average playerdata file for that pack (compare to ~5-10 KB peer files in same directory)

### Mandatory inspection before any destructive action

Never delete or overwrite `.dat` on operator suspicion of corruption. Download and parse first. The reproducible recipe:

```bash
# Download both current and backup
python3 <<'PY'
import os, json, urllib.parse, urllib.request, subprocess
from pathlib import Path
env = {}
for line in Path("/root/.hermes/.env").read_text().splitlines():
    if "=" in line and not line.strip().startswith("#"):
        k, _, v = line.partition("=")
        env[k.strip()] = v.strip().strip('"').strip("'")
key = env["PTERODACTYL_CLIENT_API_KEY"]
panel = env.get("PTERODACTYL_PANEL_URL", "https://panel.thegamehosting.com")
SID = "<server-id>"
UUID = "<player-uuid>"
for fname in (f"{UUID}.dat", f"{UUID}.dat_old"):
    path = f"/world/playerdata/{fname}"
    enc = urllib.parse.quote(path, safe="")
    url = f"{panel}/api/client/servers/{SID}/files/download?file={enc}"
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {key}", "Accept": "application/json",
        "User-Agent": "Hermes/1.0",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        signed = json.load(r)["attributes"]["url"]
    subprocess.check_call(["curl", "-sS", "-A", "Hermes/1.0", "-o", fname, signed])
    print(fname, os.path.getsize(fname))
PY
```

**NEVER** cat / grep / echo `/root/.hermes/.env` — it holds the raw `ptlc_...` client key. Load via `Path.read_text()` inside a Python block that only uses the parsed value; do not print it.

Then parse the NBT. `nbtlib` is the tool. On a host whose interpreter already has it, use that interpreter directly (`python3 -c "import nbtlib"`); on a bare host install it into a throwaway venv:

```bash
mkdir -p /tmp/nbt && cd /tmp/nbt
uv venv .venv --python 3.11
uv pip install --python .venv/bin/python nbtlib
.venv/bin/python -c "import nbtlib; print(nbtlib.__version__)"
```

Do not run a system-wide `pip install` where PEP 668 blocks it, and always pass `--python .venv/bin/python` to `uv pip` — without it uv cannot find the target interpreter. If `pip install nbtlib` reports success but `import nbtlib` still fails, you are looking at a **different interpreter** than the one pip wrote to: print `sys.executable` and invoke that path explicitly instead of guessing.

Then dump the top-level keys and the diagnostic fields:

```python
import nbtlib
n = nbtlib.load("<uuid>.dat")
r = n.root if hasattr(n, "root") else n
print("Pos:", list(r["Pos"]))
print("Dimension:", r["Dimension"])
print("Tags:", list(r["Tags"]))
print("Inventory:", len(r["Inventory"]), "items")
for item in r["Inventory"]:
    print(" ", item.get("Slot"), item.get("id"), item.get("Count"))
```

## Diagnostic decision tree

Once you've ruled out actual corruption, the "black world" symptom decomposes into these causes. Work top to bottom.

| Signal | Likely cause | Fix |
|---|---|---|
| Server-wide `Can't keep up!` warnings + `Overall mean tick time` > 45 ms + memory > ~90% of allocation + uptime > few hours | **GC thrash / tick starvation.** Chunk streaming shares the server thread with ticks; when ticks lag, chunk packets don't ship, so the player sits at "black world" because their client never received a chunk. | Announced restart (30/15/5/1 min sequence). New JVM = fresh heap = tick budget restored. |
| Player's `Pos` is at extreme coordinates (Z or X in the tens/hundreds of thousands) AND `Y = 319` (1.18.2 build-height ceiling) or another mod's teleport-out ceiling | **Mod-driven teleport into ungenerated chunks.** Packs like HTTYD / Berk / Archipelago have advancements that shoot the player far out (e.g. `archipelagoadditions:.../to_the_great_beyond`). If the server is also lagging, chunk generation for that region can't complete. | Non-destructive: `execute at <player> run tp @s <spawn-x> <spawn-y> <spawn-z>` OR just `spawnpoint`-based `tp <player>`. Puts them in pre-generated cached chunks; client draws immediately. Restart afterward if the pack lag persists. |
| Only ONE player affected, others fine, server tick time healthy (< 30 ms), no `Can't keep up!` | **Client-side desync.** Their client is in a stale bubble — screenshot may show items server-side NBT doesn't have, or vice versa. | Ask them to F3+A (reload chunks) first. If that fails, kick them with `kick <player> reload` — they rejoin on a fresh connection, chunk sync restarts. |
| `data get entity <player> Dimension` returns a mod dimension id, and `execute in <that-dimension> run …` answers `Unknown dimension '<id>'` | **The dimension no longer exists.** The pack was updated or the world was regenerated and the NBT still names a world that is gone. | Teleport to a dimension the server actually registers, with fixed coordinates. Do not "fix" the NBT back to the same id — it will bounce again. |
| Player reports "black world" AND `.dat` NBT parse fails OR required top-level keys missing | **Actual corruption.** Rare. | See "Real corruption recovery" below. |

**Check the dimension before the coordinates.** A player who says "I'm lost / stuck" is most often simply standing in a mod dimension they entered by accident, or in one that was removed under an old save. `data get entity <player> Dimension` costs one command and reorders the whole triage.

**Cross-dimension teleport form:** there is no 4-argument "coords plus dimension" `teleport`. Use `execute in <dimension> as <player> run teleport @s <x> <y> <z>`. Verify a syntax conclusion with a never-matching tag selector (`execute as @e[tag=<never-matches>] run …`) before recording it as a limitation — an unresolvable player name also returns `Incorrect argument for command` and looks like a syntax error.

## Non-destructive first: teleport-to-spawn beats `.dat` deletion

**Rule:** when the player is stuck at extreme coordinates in ungenerated chunks, `tp <player> <spawn>` fixes the symptom without any data loss. Deleting `.dat` also fixes it, but wipes inventory, waystone bindings, current position, and play-time feel. Data preservation wins when both paths reach the same outcome.

Operator preference (observed 2026-07-02, WeedMeister on Berk): prefer the non-destructive option and offer it as the recommendation, even when the operator has already asked for the destructive one. Explicitly list what would be lost if they still pick delete.

## What `.dat` deletion actually costs (and does NOT cost)

If the operator confirms deletion (e.g. for a genuinely-new player where a fresh spawn is fine), the loss surface is:

**Lost:**
- Everything in `Inventory` (including current starter kit — will respawn when the `firstJoin` tag is cleared and the kit fires again)
- `EnderItems`
- Current `Pos` / `Dimension` / `Rotation`
- Waystone bindings under `ForgeData.PlayerPersisted.BalmData.WaystonesData.Waystones`
- XP, hunger, health state
- All `ForgeCaps` (mod-attached per-player data — e.g. `curios:inventory`, `inferno:player_variables`, `carryon:position`)

**Survives** (separate files, not touched by `.dat` delete):
- `/world/advancements/<uuid>.json` — all advancement progress
- `/world/stats/<uuid>.json` — play time, walk distance, custom counters
- LuckPerms group / permission data (in LP database)
- Any mod-side per-UUID data stored in its own file/DB (VonixGuardian, Xaero claims, OpenPartiesAndClaims claims, etc.)

Always call out this split explicitly to the operator so their decision is informed.

## Real corruption recovery

If the NBT genuinely fails to parse or is missing required fields:

1. **Try `.dat_old`** first — if that parses and `.dat` doesn't, the auto-backup already saved you. Rename `.dat` → `.dat.broken-<date>`, rename `.dat_old` → `.dat`, tell the player to rejoin.
2. **If both `.dat` and `.dat_old` are broken and identical**, the corruption survived a save cycle. Look for a panel-level world backup taken before the corruption timestamp.
3. **If no clean backup exists**, only then is delete-and-respawn the answer. Rename to `.dat.broken-<date>` rather than `rm` so you can post-mortem later.

## Session anchor

- 2026-07-02 Berk (a0b7f085) — ducklil "essentially can't do anything" / "black world". Initial small-file misdiagnosis of corruption; NBT parse showed a valid new-player file with `collective.firstJoin.starterkit` tag, 2-item starter inventory, and 41 min of play time. Real cause was server tick-starvation (48 ms mean, 30/32 GB memory) preventing chunk streaming to his Z=100,148 Y=319 mod-teleport spawn. Fix path: `tp` to spawn (non-destructive) + announced restart for the GC pressure. This reference file exists because the same misdiagnosis pattern will recur on other packs with mod-driven long-range spawns.
