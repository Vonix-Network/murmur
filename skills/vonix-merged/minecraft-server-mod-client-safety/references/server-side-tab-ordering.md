# Server-only tab/rank ordering

Use this procedure when a server-only Minecraft mod must render LuckPerms prefixes and/or order tab entries without requiring a client mod.

## Procedure

1. **Pin the exact runtime lane.** Record Minecraft, loader, Java, LuckPerms version, and the mapped client artifact used for inspection. Inspect the target version's actual tab comparator before choosing an ordering mechanism:

   ```sh
   javap -classpath "$MAPPED_CLIENT_JAR" -v -c -p 'net.minecraft.client.gui.components.PlayerTabOverlay$PlayerInfoComparator'
   ```

   Read both bytecode and bootstrap methods so the profile-name comparator is not guessed. Packet arrival order is not necessarily display order. For the 1.18.2 Forge lane, the comparator orders non-spectators before spectators, then scoreboard-team name ascending, then profile name case-insensitively. Other versions must be checked independently.

2. **Define which LuckPerms rank means “highest.”** If the requirement means the highest-weight group directly assigned to the user, use LuckPerms API nodes and group metadata; do not substitute the configurable primary-group calculation, and do not count indirectly inherited groups. Resolve node expiry, value, and active contexts. Combine static server context with the online player's context when needed. If context evaluation fails, return the deterministic unknown-weight result rather than guessing or letting the failure escape a tick/event handler. Keep LuckPerms as a runtime API dependency and never inspect its storage files.

3. **Encode order into a client-visible sort key.** When the exact vanilla comparator uses scoreboard-team name before profile name, place players of equal weight in one team so the client's name comparator supplies the alphabetical tie-break. A signed-int descending key can be formed as `~(weight ^ Integer.MIN_VALUE)`, formatted as fixed-width uppercase eight-digit hex and placed after a reserved namespace/tier prefix. Give unknown weight a separate lexically later tier, not an integer sentinel: `Integer.MIN_VALUE` is a valid group weight. Unit-test the full signed-int range, equal-weight shared keys, unknown-last, and key-length limits.

4. **Prove team ownership before mutating or cleaning.** Never treat a team as mod-owned from its name prefix alone. Require both the expected key shape and an exact internal ownership marker persisted on the team. If a player is already in a foreign team, leave it unchanged. If the generated target name exists but lacks the marker, do not reuse, overwrite, or delete it; fail closed for that player's rank sort and emit a bounded warning. Remove only marker-owned teams on logout/reconciliation and server stop. Keep the ownership marker out of team prefix/suffix fields so it does not render as player text.

5. **Run a fresh disposable-server behavior matrix.** Install the exact candidate alongside the target LuckPerms build, reset only disposable world/user data, and connect an observer after the test players. Include:
   - descending weighted ranks and a user with multiple direct weighted groups while `primary-group-calculation` is `stored`;
   - a low direct rank that indirectly inherits a much higher-weight group, proving indirect weight is excluded;
   - two equal-weight players joining in the reverse of alphabetical order;
   - missing/unweighted users and `Integer.MIN_VALUE` boundary coverage;
   - a foreign team whose name collides with a generated sort key, checking both an existing member and an unassigned player;
   - shutdown persistence: mod-marked teams disappear, while the foreign colliding team remains intact.

   Derive observer-visible order from the exact target comparator or inspect a real client; do not call packet order a visual sort test. Keep game mode constant in the weight/tie matrix, then separately account for the comparator's game-mode precedence. Recheck that prefix rendering still works.

6. **Inspect and report the exact artifact.** Verify Forge metadata and server-only registration, absence of Bukkit `plugin.yml`, absence of bundled LuckPerms classes and client-only classes, and exact artifact hash/size. Report runtime-tested properties separately from untested contextual paths, foreign-team skips, or spectator-category behavior. A technical pass is not production deployment authority.

## Failure boundaries

- If an unrelated scoreboard team owns a generated key, preserve the team and disclose that affected players cannot be forcibly rank-sorted through vanilla's single-team comparator.
- A server-only team key cannot override spectator/game-mode precedence imposed earlier by the client comparator; describe rank ordering as applying within those categories.
- Do not claim world/context-sensitive ranking from a global-context runtime test. Keep the fail-closed fallback and name the missing coverage.
