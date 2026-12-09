---
name: minecraft-player-location-recovery
description: Use when one MC player is lost, stuck, or misplaced.
license: proprietary
author: Venix Agent
version: 1.6.0
category: minecraft
---

<!-- provenance: hermes-oro:minecraft/minecraft-player-location-recovery sha256:5029d3e681245d9e; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Minecraft player location recovery

## When to Use

- a player reports being lost, stuck, in the void, in a black/unloaded world, or in the wrong dimension;
- the owner gives coordinates to place one player at ("set X back to 300 68 300");
- you need one player's current position, spawn point, or last death location;
- a `.dat` file is handed over for a position edit;
- an attached Minecraft state database contains named homes or another UUID-scoped location record.

## Do not use it when

- the request is to wipe/reset progress, quests, claims, or inventory → `minecraft-player-progress-reset`;
- the goal is rolling back griefing or restoring blocks → the rollback/audit skills;
- the problem is server-wide lag, crashes, or chunk corruption → `pterodactyl-game-server-ops`.

One player, one location. Anything wider is a different job.

## Authority and safety

- **Diagnose first, move second.** Read the player's actual stored position before changing anything. A "lost" report is often a dimension mismatch, not a missing player.
- **Reading is free. Moving a player is a mutation** of live player state and needs explicit authority naming the player and the destination. Coordinates given in the request ARE that authority for that player only.
- **NEVER test a command against a live player.** Use a never-matching tag selector — `execute as @e[tag=<never-matches>] run <cmd>` — to check syntax, and an unknown name to trigger the not-found path. Neither touches a real account. See `pterodactyl-game-server-ops` → `references/never-mutate-live-players-to-test.md`.
- **Never guess a safe Y.** If the requested Y may be inside terrain, write it and say so; the client resolves the collision. Substituting an unverified "safer" Y is a silent coordinate change.
- **`Pos` and `Dimension` are one unit.** Coordinates without the matching dimension place the player at those numbers in the wrong world — worse than doing nothing.
- **A dead-state record swallows a position edit.** `Health = 0.0` with `DeathTime > 0` means the record is mid-death, not merely hurt: on next login the client runs the respawn path and lands on the player's **spawn point**, silently discarding an edited `Pos`. Check both fields on every read. When dead, the edit must also set `Health` to the entity's current `minecraft:generic.max_health` (read it from `Attributes`, never assume 20), plus `DeathTime=0`, `HurtTime=0`, `Motion=[0,0,0]`, `FallDistance=0`, `OnGround=1`. Report health restoration as its own explicit change — healing a player is a bigger mutation than moving them and the owner must see it named, not buried in a diff.
- **A position edit does not move the respawn point.** `SpawnX/Y/Z` + `SpawnDimension` are separate.
- **Attached file = offline edit.** If the owner hands you a `.dat`, edit bytes and send it back. Open no panel write, send no console command, restart nothing. If they narrow scope mid-run ("no need to change on server, just update the NBT and send back"), drop the live plan immediately.
- **An empty claims snapshot is not an empty homes store.** `chunks: {}` proves only that the supplied claims snapshot has no claim entries; it says nothing about plugin homes. If an attached SQLite state database is supplied, query its location table by the exact UUID before concluding that no destination exists.
- **A database nickname is not an in-game target.** Generate live commands only from a confirmed in-game name or a separately verified command target; use a placeholder rather than guessing from a nickname field.
- **Recovery first, diagnosis second when the owner says so.** If the owner asks for the reset/teleport now and investigation afterwards, perform the authorized write before analysing the cause. A blocked player is the urgent thing; the root-cause work does not gate it. Investigating first and writing later leaves them stuck for the duration of the investigation for no gain.
- **When the owner names a state word, verify that exact field on the live artifact.** "Make sure they're alive" is a request to read `Health` (and `DeathTime`/`HurtTime`) back from the re-downloaded `.dat`, not to cite the tool's own changed-fields line. A tool reporting `revived: true` proves what it intended to write; the re-read proves what the server holds. Quote the values.
- **Treat external notification as a separate effect.** A request that combines a player move with a Discord or other public notice authorizes the move only when it names that player and destination; it does not prove the notice was delivered. Resolve the exact channel and recipient identity, obtain any connector authorization, send only after the recovery gate passes, and read the created message back before reporting it as sent. If authorization or recipient resolution is pending, report the recovery separately and name the notice as blocked rather than guessing a mention.

## Inputs and preconditions

Before acting, know:

1. **Which server** — panel (`tgh` / `kinetic`) and server identifier. IDs are per-panel, never global.
2. **Which player** — exact in-game name or dashed UUID. Case matters for display, not for matching. Confirm the name↔UUID pair from the panel's `/usercache.json` rather than trusting a name the request implies.
3. **Live vs file mode** — is the deliverable a server change, or an edited file?
4. **"Spawn" is a value you read, not a value you assume.** World spawn lives in `/world/level.dat` → `Data.SpawnX/SpawnY/SpawnZ` (+ `GameRules.spawnRadius`), and it is almost never `0 64 0` and rarely the player's `SpawnX/Y/Z` (that is their bed). Read it before moving anyone "to spawn"; a player's own `SpawnX/Y/Z` can sit tens of thousands of blocks away from the world spawn.

IF any of the three is unknown, STOP and ask. Do not resolve ambiguity by picking a server.

## Fast path — two commands (default; use these first)

Two thin CLIs over a shared `scripts/mclib.py` (bootstrap, panel client, NBT patch, upload gates). Both self-bootstrap `nbtlib` into a cached venv — never install a dependency by hand.

If you are tempted to write a throwaway script that imports `mclib`, save it to a file and run that file. The bootstrap module works by `os.execv`-ing the cached venv's interpreter with `sys.argv[0]`; a heredoc/stdin script has no path to re-exec, so the import succeeds only by accident on an interpreter that already has `nbtlib`.

`locate_player.py` additionally needs the `websocket-client` package for its read-only console probe. If the active interpreter lacks it, create a disposable cached venv with the Hermes `uv` tool, install only `websocket-client` there, and rerun the script with that venv's Python; do not install into the system interpreter or replace the read with guessed player state.

**1. Read the spawn location** (read-only, caches the result):

```text
python3 ~/.hermes/profiles/oro/skills/minecraft/minecraft-player-location-recovery/scripts/get_spawn_location.py \
  --server <identifier>
# SPAWN=1317 66 3033   radius=10   dimension=minecraft:overworld   DataVersion=3465
```

**2. Edit the player's location** (defaults to the spawn cmd 1 cached):

```text
python3 ~/.hermes/profiles/oro/skills/minecraft/minecraft-player-location-recovery/scripts/set_player_location.py \
  <player-or-uuid> --server <identifier>
```

Command 2 reads spawn itself if the cache is missing, so it also works standalone; `--pos X Y Z` overrides the destination entirely.

Safety is built into command 2 — no flags required:

- refuses if the player is online (their live entity overwrites the file on relog) → exit 3;
- revives a dead record automatically (see the dead-record trap below);
- renames the live `.dat` to `<uuid>.dat.pre-hermes-<UTC>` first — that rename is the backup and the rollback;
- uploads under a temp name and gates on size **and** sha256 before promoting.

**Assume it worked when it exits 0.** It performs its own size+sha256 read-back. Do not re-read, re-download, or re-probe the world afterwards. `--no-verify` skips even that last download. `--dry-run` builds the candidate and prints the diff without writing. `--file <x.dat> --pos X Y Z` edits an attached file offline and touches no server route.

Confirm independently from the server's own join line (`logged in with entity id N at (<x>, <y>, <z>)`) only when the player actually rejoins — not as a precondition for reporting the write.

Exit codes: **0** applied+verified · **3** player online or name not in `usercache.json` · **4** upload/verify gate failed and the live file was left untouched.

The manual modes below remain for surgery these tools do not cover (custom spawn-point edits, SQLite homes, diagnosing a specific reported bug).

## The dead-record trap (the reason a bare Pos edit silently fails)

A playerdata write that changes only `Pos`/`Dimension` is **discarded** when the record is in a dead state. On next login the client respawns at its bed/spawn point instead, and the operator sees the move "not work" with no error anywhere.

Check `Health` and `DeathTime` before trusting any position edit:

| Stored state | What login does |
|---|---|
| `Health > 0`, `DeathTime == 0` | honours `Pos` — a pos-only edit is enough |
| `Health == 0` or `DeathTime > 0` | treats the player as dead — `Pos` is ignored, they respawn at `SpawnX/Y/Z` |

`set_player_location.py` handles this automatically (sets `Health` to the entity's own `minecraft:generic.max_health` base, `DeathTime`/`HurtTime` 0, `Motion`/`FallDistance` 0, `OnGround` 1). For a hand edit, do the same — and verify `Health` against the `generic.max_health` attribute in the same file rather than assuming 20.

`SpawnX/Y/Z` + `SpawnDimension` are still **not** touched: reviving is not the same as moving a bed. If the owner wants the respawn point itself changed, that is a separate, explicitly authorized edit.

## A repeat recovery means the cause is upstream

Treat a second recovery for the same player as evidence, not as bad luck. The second write restores them and changes nothing about what put them there, so without the upstream cause they cycle forever.

1. **Do the recovery** (owner-authorized, above), then immediately **read back the pre-recovery position from the file you backed up**. Where they were stuck is the diagnostic — their bed vs an arena vs the same coordinates as the last time tells you which subsystem returned them there.
2. **Compare the two incidents' before-state.** Same death dimension and same `LastDeathLocation` both times means a respawn/death loop; a return to their own `SpawnX/Y/Z` means the client is running the death path and ignoring `Pos` (the trap above), which is a symptom of whatever is killing them, not a separate defect.
3. **Ask for or locate the client crash report.** A player who dies, respawns into an arena, and dies again is usually crashing or being killed by a boss encounter that does not clear on death. Mod instances write `crash-reports/`; the owner can paste one. A client-side render crash disconnects them mid-fight and leaves the death state behind. When a report arrives, triage it under `minecraft-mixin-compatibility-diagnostics` — read the terminal exception and stack, not the launcher's mod-taint banner — and treat a confirmed client crash as the upstream cause this section is asking for.
4. **Say plainly that the location fix is a band-aid.** Ongoing repetition needs the crash or the arena logic fixed, and the report should name that as the open item rather than presenting the second successful write as the resolution.

Do not silently keep re-running the recovery: three identical writes is one defect that nobody diagnosed.

## Workflow

### Mode A — live server

1. **Read the current state.** Call `terminal`:

   ```text
   /home/vibegonex/.hermes/tools/python-3.14.9+*/bin/python3 \
     ~/.hermes/profiles/oro/skills/minecraft/minecraft-player-location-recovery/scripts/locate_player.py \
     --server <id> --player <name>
   ```

   Done when: exit 0 and `Pos` + `Dimension` print. Exit 3 = offline or invalid name; exit 2 = transport problem. Read the printed `raw list reply` for the authoritative roster.

2. **Classify the symptom against the state you just read**, not against the report. The decision table is in `references/location-failure-triage.md`; load it when the player is not simply "at the wrong coordinates".

3. **Choose the minimal recovery.** In order of preference:

   | Situation | Action |
   |---|---|
   | Player online, wrong position | `/teleport <player> <x> <y> <z>` |
   | Player online, wrong dimension | `/execute in <dimension> as <player> run teleport @s <x> <y> <z>` |
   | Player online, wants to go home | read `SpawnX/Y/Z` + `SpawnDimension` first, then teleport there |
   | Player offline | console teleport is unavailable — edit `playerdata` in place (Mode A2), or wait for join |
   | Player online but client shows black/stale world | kick for reconnect **before** teleporting — see triage reference |

4. **Apply it** through the console websocket (`pterodactyl-game-server-ops` → "Console commands from a read-only profile"). A command echo or a `204` is transport evidence only.

5. **Verify with a fresh read.** Re-run `locate_player.py`, or `data get entity <player> Pos`. Done when: the printed `Pos` and `Dimension` match what you sent. Do not report success from the send.

6. **Report** the before → after pair, the exact command, and the roster state.

### Mode A2 — offline player, live `playerdata` edit through the panel

Used when the owner names a live server and a destination but the player is offline, so no `teleport` can run. **`scripts/set_player_location.py` implements this whole recipe — run it instead of doing the steps by hand.** The manual sequence is in `references/offline-live-playerdata-write.md`. Non-negotiables if you do run it by hand:

1. Confirm the player is absent from a fresh roster read before touching the file — an online player's entry is rewritten by the server at its next save and will overwrite your edit.
2. **Back up by rename**, not by copy: `PUT /files/rename` the live `<uuid>.dat` to `<uuid>.dat.pre-<reason>-<UTC stamp>` at `root=/world/playerdata`. A rename is atomic, costs no bandwidth, and is the rollback path.
3. Upload the candidate under a **temporary name**, and verify it on the wings node by **size and sha256** before renaming it to `<uuid>.dat`. A `200` from the upload host is transport evidence only.
4. Read the file back after the rename, hash it, and parse the NBT. Done when the sha matches the candidate and `Pos`/`Dimension` read back as intended.
5. Report both backup filenames and the digest of each, or the owner has no rollback.

### Mode B — attached `.dat` file

**Use `set_player_location.py --file <path> --pos X Y Z` first** — it does the read, the revive check, the transparent round-trip gate, and the sha256 report in one pass. Only use the two-script chain below when you need the explicit `DIFF.txt` artifact or a spawn-point edit.

1. **Read the file first.**

   ```text
   python3 ~/.hermes/profiles/oro/skills/minecraft/minecraft-player-location-recovery/scripts/read_playerdata_pos.py \
     <file> --json
   ```

   Done when: UUID, `DataVersion`, `Dimension`, `Pos`, spawn, and last death print. If the script reports `nbtlib not installed`, create a throwaway venv rather than installing into a system interpreter: `uv venv <dir>/nbtvenv --python <python3>` then `uv pip install --python <dir>/nbtvenv/bin/python nbtlib`, and run both scripts with that venv's interpreter.

2. **Edit with the existing verified script**, not hand-written NBT code:

   ```text
   python3 ~/.hermes/profiles/oro/skills/minecraft/minecraft-player-progress-reset/scripts/edit_playerdata_pos.py \
     <file> --pos X Y Z --dim <dimension> --out-dir <dir>
   ```

   Done when: `round-trip: byte-identical` prints, exit 0, and the diff lists only the intended fields. It refuses a lossy serializer and emits `DIFF.txt`.

3. **State the output's provenance** — `DataVersion` pins the MC version, mod namespaces pin the pack. If the panel's own copy for that UUID differs in `DataVersion`, say the file is not that server's copy instead of naming a destination.

4. **Send the artifact** with an `EVIDENCE.md` beside it, plus the untouched `original.dat`. Report sha256 of both.

### Mode C — attached SQLite homes/state database

1. Open the database read-only and inspect the schema, table counts, `PRAGMA integrity_check`, and `PRAGMA foreign_key_check`; do not dump the whole database when a UUID-scoped query is sufficient.
2. Query the exact location table with a bound UUID parameter, preserving `world`, `x`, `y`, and `z` exactly. Distinguish named homes from claims, death/back locations, and the player's current live position.
3. If the owner asks for commands, generate one command per named destination only after resolving the actual in-game target. Keep the stored dimension paired with the coordinates and never substitute a safer Y or a guessed player name.
4. Treat the database as an offline candidate. No panel write, console command, or live-state claim follows from the attachment alone; live teleports require the server identity, target identity, explicit effect authority, and fresh read-back.

For old→new SQLite snapshot merges, use `sqlite-snapshot-merge`; it defines conflict policy, WAL handling, source preservation, and independent union verification.

NBT mechanics, the `UUID` IntArray decode, and the reproducible gzip header are in `minecraft-player-progress-reset` → `references/playerdata-nbt-surgery.md`.

## Command surface

Load `references/command-surface-and-brigadier-traps.md` when you need verified console syntax, the
offline-vs-unknown-name distinction, or the never-matching-selector probe for settling whether a
command form exists at all. The short version, applicable everywhere: **never record a syntax
limitation from one failed send** — an unresolvable argument and an absent command both return
`Incorrect argument for command`, so probe with
execute as @e[tag=hermes_syntaxprobe_never_exists_zz] run <command under test> first.

## Stop conditions and pitfalls

- **STOP** if the target server is `suspended` — every file and console route 409s. Report `suspended`, do not probe around it.
- **STOP** if `locate_player.py` exits 2 — fix the transport/credential problem; do not fall back to guessing state.
- **STOP** before teleporting a player who is currently in a dangerous state (low health, in lava, falling) unless the owner asked for exactly that; a teleport can save or lose them depending on the destination.
- **`list` output is per-server, so try the log before declaring it missing.** Some packs write `There are N of a max of M players online: ...` (or Forge's count-only `Players Online: N/M`) into `logs/latest.log`; others keep the reply only in console websocket frames. One authenticated log download is far cheaper than pumping a socket, so read the log first, quote the line's own timestamp beside the count, and fall back to the websocket only when the line truly is not there. Never record "`list` never reaches the log" as a property of Minecraft — it is a property of one server's logging.
- **A stale roster line parses perfectly and answers the wrong question.** `latest.log` spans days, so the last matching line can be hours old. Compare its timestamp against the probe clock and report `unverified` rather than `zero` when it is stale.
- **A `Dimension` string from NBT is not proof the dimension still loads.** Mod dimensions are frequently removed between pack versions.
- **Teleport does not fix a stale client bubble.** If the player still sees a black world after a correct position, they are desynced — a reconnect fixes it; another teleport does not.
- **Panel `running` is not proof a player is reachable.** Same for `list` showing them — a frozen client still counts as online.

## Verification checklist

- [ ] server identifier and panel resolved explicitly, not inferred;
- [ ] player's stored position read **before** any change (and quoted in the report);
- [ ] symptom classified from live state, not from the player's description alone;
- [ ] mutation authority covers this player and this destination;
- [ ] no live player was used as a test fixture;
- [ ] the player was offline at write time (or `--force-online` was a deliberate, stated choice);
- [ ] `Health`/`DeathTime` checked — a dead record makes a pos-only edit a no-op;
- [ ] `Pos` and `Dimension` changed together;
- [ ] fresh read-back confirms the new position;
- [ ] if the owner named a state word (`alive`, `full`, `not dead`), that exact field was read back from the re-downloaded artifact and quoted;
- [ ] a repeat recovery for the same player was recognised, the upstream cause named as an open item, and the recovery reported as a band-aid rather than a fix;
- [ ] for file mode: round-trip proven transparent, key count unchanged, diff is exactly the intended fields, sha256 of input and output recorded;
- [ ] siblings (`.dat_old`, `.cosarmor`) reported as untouched;
- [ ] report states whether any server effect happened.

## Report format

```text
Mode: LIVE | FILE
Server: <panel>/<id>   Player: <name> (<uuid>)
Before: Pos=[...] Dimension=<dim>        (source: <console read | file read>)
After:  Pos=[...] Dimension=<dim>        (source: fresh read-back | artifact sha256)
Command/Action: <exact>
Roster: <N online: names>
Effects: NONE | <exact server change>
Untouched: .dat_old, .cosarmor, SpawnX/Y/Z, LastDeathLocation
Blockers: <exact or none>
```

## On-demand references

| Need | Load |
|---|---|
| read world spawn / any server's spawn coords | `scripts/get_spawn_location.py` |
| move one player to spawn or explicit coords | `scripts/set_player_location.py` |
| symptom → cause decision tree (void, black world, wrong dimension, unloaded chunks) | `skill_view(name='minecraft-player-location-recovery', file_path='references/location-failure-triage.md')` |
| NBT surgery mechanics, UUID decode, gzip determinism | `skill_view(name='minecraft-player-progress-reset', file_path='references/playerdata-nbt-surgery.md')` (in the sibling skill, not this one) |
| console websocket, panel lanes, suspensions | `skill_view(name='pterodactyl-game-server-ops')` |
| verified console syntax, offline-vs-unknown-name, command-form probe | `skill_view(name='minecraft-player-location-recovery', file_path='references/command-surface-and-brigadier-traps.md')` |
| the client crash report behind a repeat recovery | `skill_view(name='minecraft-mixin-compatibility-diagnostics')` |
| never mutate a live player to test | `skill_view(name='pterodactyl-game-server-ops', file_path='references/never-mutate-live-players-to-test.md')` |
| offline player, live `playerdata` write: rename-backup → temp upload → hash gate → rename → read-back; block-occupancy probe | `skill_view(name='minecraft-player-location-recovery', file_path='references/offline-live-playerdata-write.md')` |
