# Local Hytale test server the owner can join

Use when the owner says "launch a test server I can join", or when a plugin needs a live world
(capture rows, rollback fidelity, permissions) rather than just a load gate.

## Inputs

- Server payload: `<launcher>/install/release/package/game/latest/Server/HytaleServer.jar`
  (`%APPDATA%\Hytale\…` on Windows). Use the **launcher's** jar so client and server versions match;
  the maven artifact of the same version is byte-identical, so either works for API parity.
- Assets: `<launcher>/install/release/package/game/latest/Assets.zip` (~3.9 GB, 68 844 entries) —
  licensed content, only present after the owner installs the game. Extract **once** and share the
  extracted directory between test roots; never copy the zip per server, and `--assets` wants the
  extracted *directory*, not the zip (the zip gives `Skipping pack … missing or invalid manifest.json`
  and exit 7).

## Prep a server root (keeps test state out of the repo)

```bash
SRV=$HOME/DEV/hytale-testserver          # outside the source tree
mkdir -p "$SRV/mods"
cp -r "$LAUNCHER/Server" "$SRV/"          # jar + aot config + Licenses
cp build/libs/<plugin>-<ver>.jar "$SRV/mods/"
```

First boot creates `config.json`, `universe/`, `logs/`, `telemetry/`, and the plugin data dir at
`mods/<Group>_<Name>/`. Delete that plugin data dir to force config regeneration after a schema change.

## One plugin id, several test roots — hash before claiming which build was tested

Two roots (`…/hytale-testserver` on 5520, `…/hytale-testserver-guardian` on 5521) can each hold a
**different** build of the same `mods/<plugin>-<ver>.jar`, so a boot log that names the jar *filename*
proves nothing about which build ran:

```bash
sha256sum <root1>/mods/<plugin>-<ver>.jar <root2>/mods/<plugin>-<ver>.jar <src>/build/libs/<plugin>-<ver>.jar
```

Name the build by hash, say which root loaded it, and re-run the boot gate in the root you actually intend
to test — a boot in a sibling root is not evidence for the new jar. Confirm the root is even running
(`netstat -ano | grep :5521`; Hytale binds UDP) before telling the owner to rejoin.

## Auth mode decides whether a retail client can join at all

| `--auth-mode` | Result for a retail client |
|---|---|
| `offline` | Rejected: `client.general.disconnect.offlineModeSingleplayerOnly` — "offline mode is only valid in singleplayer" |
| `insecure` | Rejected client-side: "Server requires development mode which is not supported in this build" |
| `authenticated` (default) | Works — **but** the server must hold its own session token |

So a joinable server is: `--auth-mode authenticated` (or omit the flag) **plus** a server token.
Get the token from the console, which means the server must run under a **PTY** so you can submit
commands:

1. Launch with `background=true, pty=true`, stdout to a log file.
2. Wait for `Booted! [Multiplayer]`, then submit `/auth login device` (subcommands: `login browser`,
   `login device`; bare `/auth login` only prints usage).
3. The log prints a URL and a user code
   (`https://oauth.accounts.hytale.com/oauth2/device/verify?user_code=<code>`, 600 s window). Relay the
   link and the code to the owner; they approve in their own browser. Never ask for the password and
   never move a client token onto the server.
4. Success looks like `Authentication successful! Mode: OAUTH_DEVICE` → `Token refresh scheduled in
   Ns` → `Credentials saved using: Encrypted`. The token persists in `auth.enc`, so later restarts do
   not need another device flow.
5. **After a restart, do not trust the boot warning.** A restarted server still prints
   `No server tokens configured. Use /auth login to authenticate.` early in boot even when the
   encrypted store already holds a valid token, because that line is emitted before the store is read.
   Submit `/auth status` before issuing a new device code: `Connection Auth: Authenticated (mTLS + JWT)`,
   `Token Source: OAuth Store`, `Session Token: Present`, `Identity Token: Present`, plus a remaining
   `Expiry`, means joins will work now. Re-running the device flow against a live token wastes the
   owner's click and the 10-minute window.

Until that approval lands, every join is refused while the plugin looks perfectly healthy — read the
server log (`[QUICTransport] Received connection …` immediately followed by a `Rejecting connection`
reason) before touching firewalls or addresses.

## Launch

```bash
cd "$SRV"
java -jar Server/HytaleServer.jar \
  --assets "<extracted assets dir>" \
  --bind 0.0.0.0:5520 \
  --allow-op \
  --boot-command "<plugin command>" > console.log 2>&1
```

- **It listens on UDP 5520**, not TCP. `netstat -ano | grep :5520` shows `UDP` rows for the pid.
- Report the LAN address as `<host-lan-ip>:5520` (from `ipconfig | grep IPv4`).
- `--allow-op` lets the owner grant themselves admin on a throwaway box; say so explicitly, because
  it is not something to leave enabled on anything reachable.
- Full asset load + worldgen boot takes **~80-90 s**; a plugin-load failure appears before that, so
  wait for the `Booted! [Multiplayer]` banner before declaring success or failure.
- Do **not** attach broad watch patterns (`auth`, `token`) to a PTY launch: they match your own typed
  echo and the notification storm costs turns. Watch `Booted!` / `Rejecting connection` only.

## Read the console log for these lines (in order)

```
[PluginManager] - <Group>:<Name> from path <jar>          # jar + manifest accepted
<Plugin> setup: data dir = mods\<Group>_<Name>           # setup() ran, real data dir
<engine> Booting … / <engine> online.                    # start() reached the engine
[PluginManager] Enabled plugin <Group>:<Name>            # enabled, not merely discovered
[CommandManager] Console executed command: <cmd>         # --boot-command reached the tree
[HytaleServer] Booted! [Multiplayer] took 1min 3xsec      # server is joinable
```

`--boot-command "<plugin command>"` is the cheapest headless proof that a command tree registered and
that the engine boots: the console sender always passes `hasPermission`, so it exercises registration
and execution without a player. It does **not** prove per-player permission enforcement.

## Console command forms you will actually need

Verified on 0.7.4 — the one-argument forms do **not** exist, and guessing costs a round trip:

| Need | Command |
|---|---|
| make the owner admin | `/op add <playerName>` (`/op self`, `/op remove` also exist; bare `/op <name>` fails with "Could not find subcommand") |
| give an item | `/give <player> <itemId> [--quantity=N]` (`--quantity`, not a positional count) |
| read one block | `/block get <x> <y> <z> [--world=<id>]` → `Block at (x, y, z) is <BlockTypeId> (<index>, support=n)` |
| write one block | `/block setstate <x> <y> <z> <state>`, also `block row`, `block bulk find|replace`, `block getstate` |
| auth state | `/auth status` |

Admin group is `hytale:Admin` (the only builtin group holding `*`); `/op add` persists it into
`permissions.json`, so read that file back to prove the grant rather than trusting the console echo.

## Test explosives: match the asset, or the test looks like a bug

Block damage from an `Explode` interaction is gated by `ItemTool.Specs` (gather types + power), not by
radius alone. Read the asset before blaming the plugin:

- `Throwable_Explosive_Barrel` ("Goblin Boom Barrel") → `Goblin_Barrel_Throw_Explosion`:
  `DamageBlocks: true`, `BlockDamageRadius: 4`, but specs cover **only** `Metals`/`GoblinMetal`.
  Thrown at soil/stone it damages entities and chains other barrels while breaking **nothing**.
- `Debug_Explosive` → place it, then **Use (secondary/right-click)**; state flips to `Exploding`,
  `BlockDamageRadius: 6`, `BlockDropChance: 0.1`, specs cover SoftBlocks/Soils/Woods/Rocks/Benches.
  This is the reliable terrain-destruction test.

## Verify an audit/rollback round-trip on three layers

1. **Rows:** read the plugin's own store (sqlite here) for the actions — actor id, world, coords, block
   id, `source_tag`, `rolled_back`. A row count change is the capture proof.
2. **Batch completeness:** a rollback/restore writes a batch row with `affected`/`completed`. `completed = 0`
   beside a healthy `affected` count is the signal that some mutations did **not** apply — that is the
   "some blocks did not come back" report stated numerically. Reading it beats re-asking the operator, so
   instrument the command to log `preview/success/mutatedWorld/affected/applied/skipped` per run: the
   operator's chat message never reaches `console.log`, so without that line the failure counts are
   invisible to you.
3. **World truth:** ask the server, not the client — `/block get <x> <y> <z>` for a handful of the
   restored coordinates.
4. **Client render:** after a rollback writes straight into a chunk section, world data is restored
   while connected clients keep drawing the old crater. The fix is an explicit notify per written
   position — `BlockOperations.updateBlockArea(chunkStore, chunkSection, blockSection, x, y, z)` with
   the `ChunkSection` fetched via `store.getComponent(sectionRef, ChunkSection.getComponentType())` —
   not a `SetBlockSettings` flag. Until that call is in, confirm the owner relogs before believing a
   visual report, and treat "re-running the same rollback fixes the blocks" as proof of a missing
   resync (the second run only re-notifies; it applies nothing new).

## Known port defects this server surfaces (check them in any new port)

- **DB file lands in the process CWD.** A relative jdbc url such as `jdbc:sqlite:vonixguardian.db`
  resolves against the server working directory, not `getDataDirectory()`, so the store appears in the
  server root instead of `mods/<Group>_<Name>/`. Resolve the path against the plugin data dir.
- **Detonations logged as player edits.** A thrown explosive barrel fires `BreakBlockEvent` for the
  barrel itself, so capture records a "player break" of a block that was never placed; rollback then
  materialises a barrel mid-air. Skip capture when
  `BlockType#getExplosionReactionState()` is non-blank or `getExplosionConfig()` is non-null.
- **No client resync after direct writes.** The palette write is server-only; without an explicit
  `BlockOperations.updateBlockArea(...)` call per position the client renders the old world. See layer 4.

## Restart onto a newly built jar

1. Find the pid **by command line**, not by port — the port lookup misses a server still loading assets:
   ```bash
   PID=$(powershell -NoProfile -Command "(Get-CimInstance Win32_Process -Filter \"name like '%java%'\" |
     Where-Object { \$_.CommandLine -like '*Server/HytaleServer.jar*' } |
     Select-Object -First 1 -ExpandProperty ProcessId)" | tr -d '\r')
   ```
   The same query detects other plugin servers on the box, so keep the `HytaleServer.jar` filter.
2. Kill it **as a native call, not through the MSYS shell**: `taskkill /F` gets its leading slashes
   rewritten by bash path conversion, and `cmd //c "taskkill /F /PID n"` opens a shell banner instead.
   `powershell -NoProfile -Command "Stop-Process -Id <pid> -Force"` is the shortest reliable form; confirm
   the pid is gone before copying files.
3. **Delete the old jar, then copy the new one.** Two versions of the same plugin id in `mods/` both load
   and the live behaviour becomes unattributable.
4. Relaunch with the same flags. Two launch shapes, pick deliberately:
   - **Hidden window** (`Start-Process … -WindowStyle Hidden -RedirectStandardOutput console-<ver>.log
     -RedirectStandardError console-<ver>.err.log -PassThru`) keeps the owner's desktop clean, but its
     **stdin is not writable**: no `/op`, no `/auth/login`, no console commands afterwards. Use it only
     when the plugin needs no console interaction; anything command-driven needs the next item.
     It also **stops receiving output early**: once the server opens its own sink it writes
     `<serverroot>/console.log` and the redirected handle goes quiet — typically right after
     `Telemetry service initialized`, while the box is still doing asset load and worldgen. A healthy
     3–4 minute boot therefore looks *hung* if you poll the redirected file, and its stale tail reads
     like the current boot because the file is appended, not truncated. Diagnose from the server's own
     `console.log`: check its mtime is advancing, confirm the pid holds UDP 5520/5521
     (`netstat -ano | grep :5520`), and only then consider a real stall — `jcmd <pid> Thread.print`
     settles it, and a thread dump showing Javacord/OkHttp threads proves `setup()`/`start()` already ran
     even when no new log line has appeared.
   - **PTY/background** when you will need console input (device auth, `/op add`, live plugin commands).
5. **Poll the boot banner instead of sleeping a fixed time**: the same build takes ~1.5–2.5 min from
   launch to `Booted! [Multiplayer]` depending on box load, so a 120 s sleep reports half-booted servers
   as failures. Re-grep the log until the banner appears.
6. Prove the swap and the lifecycle in one pass, in this order: the **new jar filename** in
   `[PluginManager] - <Group>:<Name> from path <jar>`, `setup complete (...)`, any `connected as …` line,
   `Enabled plugin <Group>:<Name>`, then `Booted! [Multiplayer]`. Then grep the log for
   `ERROR|Exception` and report the count — an empty grep is the evidence, a missing check is a claim.
7. Re-read the plugin's generated config after the swap: new keys are appended adjacent to their
   comments, and an old key left behind by a rename is visible right there.

## What this unlocks and what it still does not

Unlocks: plugin lifecycle, config/DB creation, command registration and execution, engine boot, and —
with the owner playing — capture rows plus rollback/restore round-trips read back from the DB.

Still not proven by a boot alone: per-player permission enforcement (console bypasses it), block-write
round-trip fidelity until an actual rollback runs, client-visible results until the chunk is resent,
and behaviour under a second player or a class-loader reload.
