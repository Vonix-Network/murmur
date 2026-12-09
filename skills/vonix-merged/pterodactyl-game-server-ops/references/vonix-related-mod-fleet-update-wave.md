# Vonix-related mod fleet update wave

Use this reference when asked to update Vonix-related mods across Pterodactyl modpack servers, especially VSU/VG/Viscord cleanup. It records a proven safe rollout pattern from a live fleet update.

## Scope discipline

- Honor explicit exclusions first (for example, skip Cobblemon Journeys / `fd02e4d8` when requested).
- If the user says to ignore the IsleOfBerk fork, do not inspect or deploy fork-specific artifacts; limit work to already-installed Vonix-related mods such as VSU, VG, Viscord, LuckPerms-Vonix, DragonGuard, etc.
- Do not mutate live player accounts to test. Use file inventory, console commands, logs, and restart/boot evidence.

## Proven rollout sequence

1. Run a read-only fleet status/survey to recover current server state and target mods.
2. Resolve target artifact versions from local release/dist folders or GitHub releases/tags; stage all target jars in a temp directory.
3. Dry-run a per-server plan before upload:
   - VSU: update every server where `vonix_server_utilities` is installed.
   - VG: only upload where installed VG is behind the target or duplicated.
   - Viscord: delete stale duplicates and keep the approved current version.
4. Collect player count with console `list`.
   - `0` players: upload/delete, `save-all flush`, immediate restart, verify boot.
   - `>0` players: upload/delete first, then launch a 15-minute announced restart countdown so users get warning before the new jars load.
5. Verify each server after restart:
   - Pterodactyl state returns to `running`.
   - `/mods` contains exactly the expected current VSU/VG/Viscord jars.
   - old jars are absent.
   - latest log has no `ResolutionException`, `ModLoadingException`, `Failed to boot`, or `Failed to start the minecraft server`.
   - VSU target version is visible either from mod list or latest boot log.
   - VG logs `VonixGuardian online` when VG was updated.
6. Run a final fleet survey and report only pass/fail, updated versions, duplicate removals, restart caveats, and blockers.

## Stuck-stop watchdog

Large Forge modpacks may stay in `stopping` after a restart signal. Use the existing announced restart workflow's watchdog behavior: if `stopping` persists for about 120 seconds, send `kill`, wait for `offline`, then `start`. Treat this as a controlled recovery, not a failure, if the server returns `running` and post-boot verification passes.

## Report shape

Keep the final concise:

- `Done` / `Blocked` verdict.
- Versions now deployed/verified.
- Duplicate jars removed.
- Servers restarted and any special caveat (for example, stuck-stop recovered).
- Explicitly confirm any user-requested exclusions or ignored work (for example, no IsleOfBerk fork deployment was done).
