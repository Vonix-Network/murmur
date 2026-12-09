# Tab-list packet gates

Use this when a mod claims another online player sees a tab prefix, display name, or sort-team change without relogging.

## What counts

- The observer connection must already be in the play state before the subject joins or the mutation is issued.
- Record a baseline packet, then the post-change packet, from that same connection. A reconnect hides a missing refresh.
- A LuckPerms command success line proves storage/command application only. The observer packet is the user-visible proof.

## Protocol

Minecraft 1.18.2 `ClientboundPlayerInfoPacket` actions, in enum order:

| Ordinal | Action | Payload the harness must read |
|---|---|---|
| 0 | `ADD_PLAYER` | UUID, name, properties, game mode, latency, optional display component |
| 1 | `UPDATE_GAME_MODE` | UUID, game mode |
| 2 | `UPDATE_LATENCY` | UUID, latency |
| 3 | `UPDATE_DISPLAY_NAME` | UUID, optional display component |
| 4 | `REMOVE_PLAYER` | UUID |

A refresh of an already-listed player arrives as action `3`, not another action `0`. Scoreboard team order arrives on the team packet: create, update display/prefix, then add the player name as a member. Read both. A display-name change without a team change is an incomplete sort proof.

Compression and packet length framing must match the server log. If `network-compression-threshold` is positive, play packets after the compression set packet are length-prefixed compressed frames. A parser that treats those frames as raw packet ids will see zero display names and must be classified `HARNESS_FAIL`.

## LuckPerms identity

Offline-mode UUIDs are `UUID.nameUUIDFromBytes("OfflinePlayer:" + name)`: MD5 of that UTF-8 string, with the UUID version nibble set to 3 and the variant bits set. Compute that before issuing `lp user <uuid> ...` prior to join. Name lookup before first join is not a substitute.

Direct user-parent changes can refresh through `UserLoadEvent` / `UserDataRecalculateEvent`. Group prefix or weight changes recalculate the group. If the group command is logged as applied and the observer still has the old display and team after a long window, the candidate is missing a group-recalculation path. Do not stretch the timeout and call that a pass.

Match a log-line assertion to the sentence the current candidate actually prints. A hook check that still looks for the pre-change wording reports a missing hook after the new hook has already logged. Compare a control player's team to the team recorded for that player in the same run, not to a constant from an earlier rank setup. A wrong constant turns a stable control into a false candidate failure.

## LuckPerms 5.4 group refresh order

Do not treat one successful group-prefix packet as proof the refresh is ordered correctly. In LuckPerms 5.4, a group node change posts `GroupDataRecalculateEvent` before `StorageAssistant.save` returns and before `invalidateAllUserCaches`. That bulk clear does not post `UserDataRecalculateEvent`. A listener that reads `user.getCachedData()` on the group event, or on the first server tick drained while the save is still blocked, republishes the previous prefix.

Require the candidate to refresh direct members only, on the server thread, and to republish for a bounded number of later server ticks after the cache clear. A new group edit must restart that window; a second command must not consume the remaining retries of the first. Assert the publish count on the coordinator arithmetic, not by repeating the constant in a test that never calls it. A passing disposable run remains necessary, but it is not sufficient when the first tick can win the race.

## Report

State baseline display and team, post-change display and team, whether the observer reconnected, the exact staged JAR hash, and whether production was touched. Do not claim the prefix appeared from the server log alone.
