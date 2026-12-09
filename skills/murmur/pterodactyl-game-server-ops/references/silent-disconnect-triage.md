# Silent player disconnect — triage decision tree

Player authenticates, then `lost connection: Disconnected` (no descriptive reason, no `joined the game`). Use this when the log shows the auth line but nothing past it before the timeout.

## Signature

```
[Server thread/INFO] [ServerLoginPacketListenerImpl/]: UUID of player X is <uuid>
... (silence, anywhere from 10s to 60s) ...
... [Server thread/INFO] [MinecraftServer/]: Players Online: N/MAX     # someone ran `list`
<obfuscated long base64 prefix>] lost connection: Disconnected
```

The "obfuscated long base64 prefix" is the connection's encrypted session token in the address field — that's why the line looks garbled. The disconnect side is the **client**, not the server, hitting its configuration-phase timeout.

## Decision tree

1. **Is there an exception between auth and disconnect?**
   - YES → log scan completed. Diagnose the exception, not the disconnect itself. Common: `Capability has not been initialised` (LP race — see LuckPerms section in main SKILL.md), `ResolutionException` (JPMS/slf4j conflict), `NoClassDefFoundError` (dep missing).
   - NO → continue.

2. **Does the log show FTB Teams Bases / FTB Chunks activity right after the UUID line?**
   - `ThreadedAnvilChunkStorage (private_for_<playername>_<timestamp>): All chunks are saved` — FTB Teams **private dimension** loading. This is by far the most common cause of silent-disconnect on big modpacks (Stone Block 4 2026-06-24).
   - Loading a never-touched-this-session private dim from cold storage takes 30–90s on disk + chunk regen. Client default config-phase timeout is 60s. Race.
   - **Fix on the operator side:** wait for first player to time out once; the dim is now warm in OS cache and the second join attempt succeeds.
   - **Fix on the modpack side:** edit `neoforge-server.toml` → `[server] loginTimeout = 1200` (or whatever NeoForge calls the configuration-phase timeout) — but be aware most clients have their own timeout too.

3. **Does the disconnect line carry a `: Incompatible client! Please use NeoForge 21.1.XXX`?**
   - Client is on a different NeoForge build than the server. Tell the player which version the server is running (check via `unzip -p neoforge-*.jar META-INF/neoforge.mods.toml | grep version` or read `unix_args.txt`).
   - Not a server-side fix.

4. **Was the disconnect at almost exactly 60s after auth?**
   - Strong vanilla configuration-phase timeout signal. Likely cause: brigadier command tree is too large (218 mods registering thousands of subcommands all need to ship to the client) or registry sync is slow.
   - **Mitigation:** `ModernFix` already truncates duplicates. Beyond that, you have to remove mods.

5. **Were there earlier ModernFix warnings about a slow tick or "stuck thread"?**
   - The Stuck Thread Watcher firing during configuration phase strongly suggests the server is overloaded handling the join itself. Often combined with FTB private dim load.

## What to NOT do

- Do not assume LP is the cause if there's no `Capability` exception in the log. The LP 5.4.140 → 5.4.139 swap fixes ONE specific stack trace; if the trace isn't there, the swap won't help.
- Do not run more `list` commands while waiting — each one adds a `Players Online` line to the log and obscures the actual disconnect events. One `list` is enough to confirm count.
- Do not blame Viscord. The Discord init is async and lazy — it doesn't gate player login.

## Verifying

After applying a fix, run a fresh `list` to confirm join succeeded (player appears in the response), and grep `latest.log` for the player's name appearing in a `joined the game` line. If `joined the game` is present, the disconnect is resolved.

## Related

- Main SKILL.md → "Pre-flight: validate LuckPerms class-file version" — for the LP-related disconnect pattern that DOES have an exception.
