# NeoForge 26.x functional-port notes

## Evidence gate

A cached scaffold build can be green while the real functional source is excluded. Count pending/main source files, activate the complete source set, then run `./gradlew clean compileJava --no-daemon --stacktrace`. Do not inspect or hash a stale `build/libs` JAR as the final candidate.

## 26.1 API changes observed

- `ClickEvent` and `HoverEvent` are interfaces. Use typed implementations:
  - `new ClickEvent.OpenUrl(URI.create(url))`
  - `new ClickEvent.SuggestCommand(command)`
  - `new HoverEvent.ShowText(component)`
- Legacy `CommandSourceStack.hasPermission(int)` is unavailable. Use a Brigadier predicate around permission objects, for example:
  `source -> source.permissions().hasPermission(new Permission.HasCommandLevel(PermissionLevel.ADMINS))`.
- Architectury lifecycle callbacks should be replaced deliberately with NeoForge bus subscribers in the platform entrypoint. Relevant public event classes include `RegisterCommandsEvent`, `ServerStartedEvent`, `ServerStoppingEvent`, `ServerChatEvent`, `PlayerEvent.PlayerLoggedInEvent`, `PlayerEvent.PlayerLoggedOutEvent`, and `LivingDeathEvent`.

## Review checklist

- Confirm every moved class has the intended package and target source path.
- Confirm mixin JSON package/class names match the compiled classes; javac does not validate mixin application.
- Check config reload/shutdown against singleton and executor state.
- Inspect `META-INF/neoforge.mods.toml`, mixin JSON, all functional class paths, Jar-in-Jar metadata, and embedded runtime dependencies after the full build.
- Report exact compiler blockers when incomplete; never turn partial progress into a completion claim.
