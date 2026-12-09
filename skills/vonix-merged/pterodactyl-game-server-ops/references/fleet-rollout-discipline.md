# Fleet-rollout discipline — destructive changes across multiple game servers

**Two rules WeedMeister will call you on hard if you skip them. Load this file before any multi-server jar swap, DB recreate, config rewrite, mod-set update, or anything else that touches more than one server in the same wave.**

## Rule 1: Prove the recipe on ONE empty server before fanning out

When the user asks for a fleet-wide change, do NOT delete/create/restart on multiple servers in parallel until you have a verified working sequence on ONE test target. "Verified" means: the destructive sequence ran end-to-end, you read the post-action log and confirmed the success line (e.g. `VonixGuardian online`), and you reported the log evidence to the user before touching server #2.

### The mistake pattern (2026-06-30, VG 1.1.1 fleet redeploy + MySQL ACL fix)

I built v1.1.1 that bundled mysql-connector-j, redeployed to all 6 servers, watched all 6 boot, and reported "fleet on v1.1.1." Then a `Booting (db=mysql, ...)` verification revealed the driver loaded but HikariCP couldn't reach the DB — `Failed to initialize pool: Could not create connection to database server`. The deployed jar was fine; the panel-side MySQL `connections_from` ACL was set to `172.%` (Docker bridge subnet only), and game containers actually dial the panel's public MySQL IP (`108.181.101.219`), so traffic egresses the wings node and arrives at MySQL from the wings public IP, not 172.x. ACL rejects.

The fix (delete DB → recreate with `remote=<wings public IP>` → rewrite `config.json` with new credentials → restart) needed to be **proven on one server first**, but I dispatched `delete_database` calls in parallel across all 6 servers. Three deletes landed before WeedMeister interrupted with:

> **test only servers with no players till you find the proper fix**

By then I'd already broken 3 servers' VG persistence (the old DB was empty so no data was lost, but VG was unable to boot on FTB Architects, Linggango, and Sunlit until I came back later and recreated the DBs).

### The right sequence

1. **Pick the test target.** Run `python3 /root/.hermes/skills/devops/pterodactyl-game-server-ops/scripts/ptero_fleet.py --skip fd02e4d8` to identify a server currently at 0 players. If no server is at 0, ASK THE USER whether to wait for one to drain or announce a 15-min countdown on the lightest-population server before proceeding.

2. **Run the full destructive recipe on that ONE server.** No parallel calls. Each step verifies the prior step's effect before continuing.

3. **Read the post-action log via signed URL** to confirm the success line. For VG: `Booting (db=mysql, ...)` → `VonixGuardian-MySQL - Start completed.` → `VonixGuardian online.`. For other ops, identify the equivalent "I'm working" log line in advance — don't claim success based on `current_state == "running"` alone (server can be running with the mod failed-to-boot).

4. **Report to the user with the log evidence** before moving to server #2.

5. **Only then apply to the next server** — and re-poll its player count first (see Rule 2).

### What does NOT count as "proven recipe"

- ✗ Local staging boot test: staging environments cannot reproduce panel-side ACL issues, shared-MySQL-host firewalls, per-server config customizations, or the specific Forge/NeoForge runtime stack each prod server actually loads. Staging tells you the JAR boots in isolation; it tells you nothing about whether it boots IN PROD.
- ✗ "I verified the upload landed": file presence ≠ runtime behavior.
- ✗ "I verified the server flipped to `running` state": Pterodactyl reports `running` as soon as the JVM accepts connections, even if your mod's `onServerStarting` event handler caught an exception and the mod is silently dead.
- ✓ Post-action log shows the specific success line for THIS deploy's intended behavior.

## Rule 2: Re-poll player counts BETWEEN destructive actions

Player counts change. A `ptero_fleet.py` snapshot you ran 30 min ago at the start of the wave is invalidated the moment a player joins or leaves any server in the fleet.

The user has flagged this directly:

> **those servers are not empty anymore**

> **You are not to assume player status**

> **keep in mind server player count changes between code changes**

A player count older than the most recent destructive action cannot drive a restart-vs-announce decision for the next destructive action.

### Mandatory before each server's destructive step

**Re-poll RIGHT BEFORE the action, not at the start of the wave.** Two options:

**Option A: fleet-wide snapshot, one shot.** Cheap when polling all panel1 servers:

```bash
python3 /root/.hermes/skills/devops/pterodactyl-game-server-ops/scripts/ptero_fleet.py --skip fd02e4d8
```

**Option B: single-server `list` + log tail.** Cheapest when polling one server:

```
mcp_pterodactyl_send_console_command(server_id=<sid>, command="list")
# wait 3-5 seconds
mcp_pterodactyl_get_file_download_url(server_id=<sid>, file="/logs/latest.log")
# fetch via signed URL, tail last ~3000 bytes, regex for the latest:
#   "There are (\d+) of a max of (\d+) players online" (vanilla / old)
#   "Players Online: (\d+)/(\d+)"                       (mod-augmented like Berk)
# the LATEST match (rfind) is current state — earlier matches are historical
```

For panel2, use `mcp_pterodactyl2_*` variants. The three regex shapes covering all observed cases live in `scripts/ptero_fleet.py`'s parser — match all three.

### Decide AT the moment of action, not in advance

- **count == 0 right now** → immediate `save-all flush` (wait ~5s) → `restart`. No countdown needed.
- **count > 0 right now** → announce_restart.py at 15-min minimum (`references/announced-restart-workflow.md`).
- **count was 0 at start-of-wave, count > 0 now** → ANNOUNCE. The wave isn't the contract; the moment-of-action is.

### Restate the per-server count in the report

When you report the result of a fleet wave to the user, include the per-server player count AT THE TIME you made the action decision, not the start-of-wave snapshot. WeedMeister can then verify your announce-vs-immediate decision was based on fresh data. Example:

```
Stone Block 4 (b2add802):
  - polled 21:38:33 → 0 players, decided immediate restart
  - DB recreated, config patched, restart sent 21:39:01
  - VG online in log at 21:42:53 (4m12s boot)
```

## How the two rules compose

- Rule 1 narrows the parallel blast radius: even if Rule 2 says "this server is empty right now," you don't get to delete its DB until you've already proven the recipe works on a DIFFERENT empty server.
- Rule 2 keeps the per-server decisions current: even after the recipe is proven, every individual application starts with a fresh player-count check.

Skipping either is the easy way to ship a maintenance-window outage to players who didn't get a warning. WeedMeister will call you on it the same turn — both rules above were corrections he made in the canonical session, not theoretical concerns.

## Quick checklist before any fleet rollout

- [ ] User asked for a change touching ≥ 2 servers? → load this file.
- [ ] I have ONE server at 0 players I can use as test target? → run recipe there ONLY.
- [ ] Recipe verified by post-action log success line? → can proceed to server #2.
- [ ] About to act on server #2? → re-polled its player count in the last 60 seconds? → made announce-vs-immediate decision off THAT poll, not start-of-wave?
- [ ] Reporting wave result? → per-server counts AT MOMENT OF ACTION are in the report?

If you can't tick all five for the action you're about to take, STOP and load whichever step is missing.
