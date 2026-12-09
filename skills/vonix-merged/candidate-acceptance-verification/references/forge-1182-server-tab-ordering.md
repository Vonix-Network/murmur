# Forge 1.18.2 server-only tab-ordering acceptance

Use this reference when a Forge 1.18.2 server-only candidate changes the Minecraft tab-list order using LuckPerms rank data.

## Acceptance sequence

1. Pin the exact Minecraft/Forge/LuckPerms versions, artifact digest, source-manifest digest, and client mapped JAR used to inspect ordering.
2. Read the target client's tab comparator. For 1.18.2, prove whether scoreboard team name participates before player-name comparison; do not infer behavior from the order of `ClientboundPlayerInfoPacket` entries.
3. Verify the source's ordering primitive. A valid implementation must encode higher weights into lexicographically earlier fixed-width team names, place equal weights in the same team, and define unknown weights explicitly (normally last). Check the team-name length limit and any namespace collision policy.
4. Verify the LuckPerms lookup semantics. If the implementation uses primary group weight, confirm that this matches the product's rank semantics. Do not accept a context-dependent inherited-group query in a login/tick path without a real runtime proof; Forge capability failures can silently demote one player to the unknown bucket.
5. Use a fresh disposable LuckPerms database. Connect all test users before assigning groups, because offline command-created users may not be available through the live user manager used by the mod.
6. Include at least one high-weight user, two equal-weight users with join order different from alphabetical order, one lower-weight user, and one unknown-weight user. Keep every client connected while the observer joins. If the harness uses protocol compression, encode serverbound keepalive responses with the negotiated compression framing.
7. Assert the final observer-visible sequence. Record received team assignments, expected order, actual order, exact artifact hash, target versions, and fresh runtime log markers. A server-side team listing or prefix-only packet is supporting evidence, not the final user-path proof.
8. Reject the candidate on any stale/partial observer snapshot, client disconnect, unknown-weight drift, missing equal-weight alphabetical tie, unresolved external scoreboard-team conflict, or verifier output that does not bind to the exact pin.

## Minimal expected matrix

```text
high(100): ZedHigh
mid(50):   AliceMid, ZoeMid
low(1):    BobLow
unknown:   NoWeight, Observer
expected:  ZedHigh, AliceMid, ZoeMid, BobLow, NoWeight, Observer
```

Use names and weights that make an incorrect alphabetical-only or join-order implementation visibly fail.

## Prefix-refresh gate

When the feature adds LuckPerms prefixes, validate refresh behavior separately from ordering:

1. Use a fresh disposable runtime and record the test player's tab entry before assigning/loading LuckPerms prefix data; assert that the baseline is genuinely unprefixed.
2. Keep that same UUID online while its LuckPerms user data becomes available and while its prefix or rank changes. Assert, from a separate connected observer's actual tab-list state, that the entry updates without disconnect/reconnect and that a rank/weight change also converges to the expected order.
3. Include an unchanged control and a bounded wait. Record before/after display names, observer-visible result, exact artifact hash, and runtime versions. A callback log, server-side cache value, or packet arrival order alone does not prove the user-visible refresh.
4. Replay the regression against the predecessor implementation in a separate disposable copy/runtime and require it to fail for the stale/missing-entry behavior. Never run a mutation-based negative control against a candidate a verifier is reading.

A test that starts with LuckPerms metadata already ready before the player joins, or whose initial tab packet already contains the prefix despite prefix assignment occurring afterward, does not prove no-relog refresh; such evidence lacks a clean baseline and must be rerun.
