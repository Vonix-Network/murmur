# Commands, argument types, and permission-gated packet failures

A command that works for an operator and kicks players out of the world is a serialisation bug, not a permissions bug.

## The failure signature

```text
java.lang.IllegalArgumentException: Unrecognized argument type <pkg>.command.<XArgument>@7c0002b5
  at ArgumentTypeInfos.byClass
  at ClientboundCommandsPacket$ArgumentNodeStub.<init>
  at ClientboundCommandsPacket.createEntry
  at Commands.sendCommands
  at PlayerList.sendPlayerPermissionLevel -> placeNewPlayer
[ServerGamePacketListenerImpl]: <player> lost connection: Invalid player data
```

The server serialises the **whole command tree** to a client only when the player's permission level is above 0. The
client then reports the dropped connection as a generic `Invalid player data`, which sends you into player-NBT,
capability and attachment code that is not involved.

Consequences that make it hard to spot:

- It reproduces for **creative worlds and any world with cheats enabled**, and never for a non-op survival player,
  because that player never receives the packet. "Survival works, creative crashes" is this bug's fingerprint.
- It is invisible to compilation, to static verification, and to a dedicated-server boot. Only a client (or a
  hand-built command-packet test) hits it.

## Rules

1. **A custom `ArgumentType` needs a registered serializer.** Register its `ArgumentTypeInfo`/serializer with
   `ArgumentTypeInfos` during common setup, or do not ship the type.
2. **Prefer a vanilla type when one already parses the token.** Brigadier's
   `com.mojang.brigadier.arguments.StringArgumentType.string()` reads until whitespace and keeps `:` and `/`, so
   `namespace:id` arguments (milestones, variants, loot tables) do **not** need a hand-written argument type. A comment
   claiming vanilla string stops at the colon is wrong — verify before writing a custom type. Watch the import:
   Brigadier's class, not `net.minecraft.commands.arguments.*`.
3. **Add a boot self-test that walks the dispatcher** and calls the same lookup for every argument node, so the next
   unregistered type fails a gate instead of kicking a player:

   ```java
   var queue = new ArrayDeque<CommandNode<?>>(); queue.add(server.getCommands().getDispatcher().getRoot());
   Set<CommandNode<?>> seen = new HashSet<>();
   while (!queue.isEmpty()) {
       var node = queue.poll();
       if (!seen.add(node)) continue;
       if (node instanceof ArgumentCommandNode<?, ?> a) {
           ArgumentTypeInfos.byClass(a.getType());   // throws exactly like the packet does
       }
       queue.addAll(node.getChildren());
   }
   ```

4. **`suggests(...)` does not make a type serialisable.** Completion and serialisation are separate; a tree that
   autocompletes in single-player can still fail the packet.

## Running gates that need a system property

`./gradlew runServer -D<prop>=true` sets the property on Gradle, **not** on the forked game JVM, so a self-test guarded
by `Boolean.getBoolean("<prop>")` silently never runs and the log shows zero self-test lines. Use
`JAVA_TOOL_OPTIONS=-D<prop>=true` (picked up by every forked JVM) and assert the self-test actually logged before
reporting it as passed. Zero `selftest` lines is a failed run, not a clean one.

## Where to read the client crash

A dedicated server never shows renderer, model or command-packet failures — read the client log. On this Windows host
the GDLauncher Carbon instance tree is
`%APPDATA%/gdlauncher_carbon/data/instances/<pack>/instance/logs/latest.log` (plus `crash-reports/`); other launchers
put `latest.log` under their own instance directory. Grep the kick line first, then the nearest stack above it — the
message the player sees is usually several frames away from the cause.
