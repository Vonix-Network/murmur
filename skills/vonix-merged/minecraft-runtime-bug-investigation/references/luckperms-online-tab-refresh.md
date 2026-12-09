# LuckPerms online tab refresh

Use this when a server-side tab prefix appears after relog but not for players already online, or when a group prefix/weight change does not reach the tab list.

## Separate the paths

- Join formatting runs when the server builds the player-info packet. Relog succeeding only proves that path.
- A direct user parent add can arrive through `UserLoadEvent` or `UserDataRecalculateEvent`.
- A group `meta setprefix` or `setweight` posts `GroupDataRecalculateEvent` and does not post a user recalculation event for each member.

## LuckPerms 5.4 order

Inspect the installed LuckPerms JAR, including the inner `luckperms-*.jarinjar`, before trusting a review or a passing packet.

- `GroupDataRecalculateEvent` is posted when the group cache is invalidated.
- `StorageAssistant.save(Group)` writes storage, then calls `invalidateAllUserCaches`.
- `invalidateAllUserCaches` clears loaded user cached data. It does not emit `UserDataRecalculateEvent`.
- A listener that calls `refreshTabListName()` inside the group event can therefore publish the previous prefix. The periodic sort reconcile rewrites teams only, so it will not repair that display name.

## Repair boundary

- Subscribe to user load, user recalculation, and group recalculation.
- On a group event, enqueue loaded users with a positive, unexpired, direct inheritance node for that group. Do not walk `getInheritedGroups`.
- Touch `ServerPlayer` and the scoreboard only on the server thread.
- Publish once, then republish for a few server ticks so the tick after the user-cache clear reaches observers. Bound the retries. Do not poll forever, and do not key the retry on a prefix change observed inside the refresh itself: that read can still be stale.
- Keep foreign scoreboard teams untouched.

## Proof

Require an observer packet baseline, a user-parent change, and a group-meta change, all without reconnect. Parent-owned unit tests that only record enqueued UUIDs do not prove the cache-clear timing. One passing disposable run does not retire the ordering defect if the code still refreshes only inside the group event.
