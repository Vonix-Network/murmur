# Neruina-suspended player tick (`neruina$errored=1` NBT flag)

## Symptom

Player reports: **"the game says '[Neruina] There is 1 suspended ticking entry' and I can't see anything, can't move, can't eat."**

Or any combination of:
- Frozen player but UI/chat still works
- Can log in but stuck immediately
- Symptom persists across rejoins
- Symptom persists across server restart
- Teleporting to a fresh location does NOT fix it

This is **NOT** a rollback. **NOT** a corrupted world. **NOT** a chunk problem. It's a persistent flag on the player's own `.dat` file.

## Root cause

[Neruina](https://github.com/Pyrofab/Neruina) (the "stop-crashing-from-ticking-entities" mod) catches ticking exceptions. When a **player's** tick errors, Neruina:
1. Marks the player as "errored" by writing `neruina$errored: 1` (Byte) at the top level of their player NBT.
2. Suspends future ticks on that player until the flag clears.

The flag survives logout AND server restart because it's serialized to disk. Vanilla autosave persists it. Until you manually clear it, every login re-loads `errored=1` and Neruina re-suspends the player.

## Verifying the diagnosis

Read the player's NBT (after stop). Top-level keys should include:

```python
import nbtlib
n = nbtlib.load('Rhaet.dat')
print('neruina$errored:', int(n['neruina$errored']))   # if this prints 1, that's the freeze
```

If the key is absent or `0`, Neruina is not the cause — look elsewhere.

## Companion log signature

Look in the previous-session log gz files for what originally triggered the player-tick error. Common triggers seen on Vonix fleet:

- **Goety `Doppelganger` PlayerInfo class-load** (Polarice3/Goety#19, open) — `[ModernFix]: Skipping entity ID sync for com.Polarice3.Goety.common.entities.ally.Doppelganger: Attempted to load class net/minecraft/client/multiplayer/PlayerInfo for invalid dist DEDICATED_SERVER`. Fires every login that has a Doppelganger summon active. ModernFix catches the throw but Neruina still flags the player.
- Other mod-internal class-leak bugs that throw from a tick path the player owns (familiars, pets, possession-style effects).

The ModernFix line confirms the leaked class but the **freeze comes from Neruina's flag** — clearing the class leak fixes future freezes; clearing the flag unfreezes the existing victim.

## Fix workflow — clear the flag

Server-side, player offline, safe sequence (verified Linggango 2026-06-28 on Rhaet `16e653c5-0677-4b93-9c80-7cda55a10280`):

1. **Identify the UUID.** Grep `latest.log` for `UUID of player <Name> is <uuid>`.
2. **Kick the player** if online: `kick <Name> Fixing your account — rejoin in 30 seconds`. Wait for logout line in log (vanilla writes playerdata on logout).
3. **Stop the server** — clean stop, not kill. Wait for `current_state=offline`.
4. **Download** `/world/playerdata/<uuid>.dat` via signed URL (the file may not be readable via `/files/contents` if it's large).
5. **Back up** locally AND server-side (upload a copy with timestamp suffix BEFORE you overwrite).
6. **Edit with nbtlib.** Set `neruina$errored = Byte(0)`. Also zero `Motion` and `FallDistance` defensively if the original tick that fired was throwing the player around (Rhaet had `-4.45` z-motion baked in). Optionally re-position `Pos` to spawn if you suspect the original chunk is also bad.
7. **Upload** the edited file using the multipart-signed-URL pattern (see "Hot jar swap during maintenance window" in main SKILL — same signed-URL-leakage pitfall applies).
8. **List `/world/playerdata`** to verify both backup and edited file are present; sizes should differ (cleared file is smaller by ~1 byte minimum since Byte tag value changed but key remained).
9. **Start the server.** Boot should show `Done (Ns)!` with no playerdata corruption errors.
10. **Tell the player to rejoin.**

Use `scripts/clear_neruina_flag.py` (packaged with this skill) — it codifies steps 4-8 into a single argv-driven helper that takes `<sid> <uuid>` and writes the cleared file. Always run with the server STOPPED, never while running (you'd race the autosave).

## Pre-flight: nbtlib install on servercheap

`nbtlib` is not in the base Python env. Standard prep:

```bash
cd /tmp && uv venv nbtfix && source nbtfix/bin/activate && uv pip install nbtlib
# then in your script:
#   source /tmp/nbtfix/bin/activate
#   python3 your_script.py
```

`nbtlib.load()` returns root-level Compound directly — not wrapped under `''`. For `level.dat`, access `n['Data']` for SpawnX/Y/Z. For `<uuid>.dat`, access keys directly (`n['Pos']`, `n['ForgeCaps']`, `n['neruina$errored']`).

## Don't skip the inventory teleport-only path

If the player is *also* stuck in a cursed chunk that re-fires the underlying tick error every time they're loaded, just clearing `neruina$errored` will let them tick once → re-throw → re-set the flag → freeze again. In that case, **combine** the flag clear with a `Pos` teleport to a clean location (world spawn `(SpawnX, SpawnY+1, SpawnZ)` from `level.dat` is the safe default). For Rhaet this was `(-24.5, 96, 57.5)` overworld; the Doppelganger leak fires on EVERY login regardless of position so the teleport alone was insufficient — the flag clear is what actually unstuck her.

Decision rule:
- If the underlying mod bug fires on **every login** (Goety Doppelganger class leak) → teleport irrelevant, flag clear is the fix.
- If the underlying bug fires on **specific chunk content** (cursed entity in a specific region) → both teleport AND flag clear.
- Always do both when uncertain. Defensive, no downside.

## Future prevention layers

Once a player is unstuck, decide how to prevent re-occurrence:

### Layer 1 — Neruina blacklist (zero-risk, no restart)

Neruina supports a per-class blacklist that suppresses tracking for given entity types / mod sources. Add the offending entity to `/config/neruina/blacklist.json` (path may vary by version — check the mod's own readme for current schema). For the Goety case the entry is `goety:doppelganger`. After this Neruina stops marking the player's tick as errored when the Doppelganger throws — the throw still happens but the player stays unfrozen.

This is the cheapest mitigation and should be the default first step once a triggering mod is identified.

### Layer 2 — Upstream fix (forge mod fork)

Build a hotfix jar that adds `@OnlyIn(Dist.CLIENT)` guards or `if (FMLEnvironment.dist != Dist.DEDICATED_SERVER)` checks around the client-class reference. Follows the `forge-mod-maintenance-fork` skill workflow. Publish as `<mod>-revelation-server-fix` or under the Vonix-Network org. This is the **proper** fix — kills the trigger entirely.

### Layer 3 — Proactive detection

Add a nightly playerdata sweep (cron) that scans `/world/playerdata/*.dat` for `neruina$errored=1` and posts a Discord alert. Stuck players get caught before they have to report. Fits the `ptero-monitor` watchdog daemon pattern. Sample probe:

```python
import nbtlib, glob
for p in glob.glob('/path/to/playerdata/*.dat'):
    n = nbtlib.load(p)
    if 'neruina$errored' in n and int(n['neruina$errored']) == 1:
        print(f'STUCK: {p}')
```

## Pitfalls

- **Don't propose a rollback theory.** This is not a rollback. Confirm `uptime > (now - earliest_complaint)` to rule out rollback before pattern-matching the symptom narrative.
- **Don't restart and call it fixed.** The flag survives restart. If you restart-only and announce success, the player will rejoin and immediately re-report — that's a credibility hit.
- **Don't try Neruina console commands from the panel.** All neruina subcommands (`info`, `kill`, `resume`, `show_suspended`, `clear_tracked`) require a player context — `A player is required to run this command here`. From the Pterodactyl `/command` endpoint you cannot drive them.
- **Don't read the playerdata while server is running.** Race with vanilla autosave. Stop first.
- **Don't forget the server-side backup.** Local-only backup is fine for revert from your machine, but if the agent session ends or context is lost, the server-side `.bak.<ts>` file in `/world/playerdata/` is the only recovery path the next session has.
- **`@OnlyIn(Dist.CLIENT)` vs ModernFix.** ModernFix catches the throw — that's why the server doesn't crash — but Neruina sits at a different layer and sees the throw regardless. ModernFix being installed does NOT prevent the Neruina flag from being set.
