# Vonix maintenance announcements

## Channel

Maintenance restart embeds and completion embeds for Vonix game servers go to Discord **#server-updates**:

- Channel ID: `1517967470982463658`

Use the Venary admin Discord endpoint / existing Vonix bot path when available; do not post maintenance embeds into random server/chat channels.

## Required messages

For server maintenance/restarts, post both:

1. **Restart scheduled / countdown** embed
   - Server name
   - Time until restart
   - What is being deployed or fixed
   - Ask players to get safe/log off
2. **Server back online** embed
   - Server name
   - Versions deployed / fix applied
   - Any caveat if a non-critical component was deferred

## Pitfall from 2026-07 deploy

A wave script was patched to add embed posting **after** the Python process was already running. The live process did not reload the changed file, so only the manually posted first embed appeared; completion embeds were missing.

Rule: if you change a maintenance script after launching it, either restart the process or send the missing announcements manually. Do not assume an already-running script picked up edits on disk.

## Stuck-stop watchdog rule

For known stuck-stop servers (e.g. BMC5 and Otherworld), and generally for any stop/kill path:

- Send `stop`.
- If not offline within the timeout, send `kill`.
- **Always send `start` after stop/kill**, even if panel state checks are stale or inconsistent.
- Then verify boot via logs, not panel state alone.

Panel `current_state` can lag while Java is actively loading mods.