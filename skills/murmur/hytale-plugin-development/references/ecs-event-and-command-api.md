# Verified block-event / ECS / command signatures (Hytale server 0.7.4)

Everything below came from `javap -p -cp Server-<v>.jar <fqcn>` plus a real server boot, not from
community docs. Re-verify on a new server version before trusting it — but re-verify by `javap`,
not by guessing from a summary.

## Block and world events

- `…server.core.event.events.ecs.BreakBlockEvent extends CancellableEcsEvent`
  `getItemInHand(): ItemStack`, `getTargetBlock(): org.joml.Vector3i`,
  `setTargetBlock(Vector3i)`, `getBlockType(): BlockType`.
- `PlaceBlockEvent extends CancellableEcsEvent`
  `getTargetBlock()`, `setTargetBlock`, `getRotation(): RotationTuple`, `setRotation`,
  `isConsumeItem()`, `setConsumeItem(boolean)`.
  **No block id on the event.** The placed id is `ItemStack.getBlockKey(): String` — that is exactly
  what the game hands the block asset map, so use it as the recorded block id.
- `DamageBlockEvent extends CancellableEcsEvent`
  `getBlockType`, `getTargetBlock`, `getCurrentDamage(): float`, `getDamage()/setDamage(float)`.
  **No player, entity, or source field** — attribution is impossible from this event alone.
- `EnvironmentBreakBlockEvent extends EcsEvent` (NOT cancellable): `getTargetBlock`, `getBlockType`.
  It also does not distinguish fire / explosion / physics; if the engine needs that distinction,
  record it as an unknown environment actor rather than inventing a cause.
- Dispatch: `BlockHarvestUtils.performBlockBreak(...)` invokes `BreakBlockEvent` when an entity ref is
  present, otherwise `EnvironmentBreakBlockEvent`; block placement invokes `PlaceBlockEvent` through
  `BlockPlaceUtils` before resolving `ItemStack.getBlockKey()`.

## ECS subscription

- `EventRegistry.register(Class, Consumer)` is bounded to `IBaseEvent<Void>`; `EcsEvent` is not one.
- Systems are registered on `EntityStore.REGISTRY` (a `ComponentRegistry<EntityStore>`, the same
  registry `PluginBase.getEntityStoreRegistry()` proxies).
- `EntityEventSystem.handle(int index, ArchetypeChunk<EntityStore>, Store<EntityStore>,
  CommandBuffer<EntityStore>, Event)`; `WorldEventSystem.handle(Store, CommandBuffer, Event)`.
- `Store`/`ComponentAccessor` expose `invoke(Ref, EcsEvent)` and `invoke(EcsEvent)`.

## Commands

- Constructors: `AbstractCommand(String name, String description, boolean requiresConfirmation)`,
  `AbstractCommand(String name, String description)`, `AbstractCommand(String description)`.
  **The one-argument form leaves the name null** — always pass the name.
- `requiresConfirmation = true` auto-registers a `FlagArg` named `confirm` (`CONFIRM_ARG_TAG`).
  For destructive subcommands prefer an explicit `--confirm` flag plus a fail-closed permission check;
  a preview/apply split is not provided by the platform.
- Registration: `CommandRegistry.registerCommand(AbstractCommand)` returns a `CommandRegistration`
  and **may return null** — treat null as a rejected registration and fail loudly.
- Generated permission for a plugin-owned command: `getBasePermission() + ".command." + name.toLowerCase()`,
  with each subcommand appending its own segment; `requirePermission(String)` overrides it.
- `CommandContext`: `sendMessage(Message)`, `isPlayer()`, `senderAs(Class)`, `senderAsPlayerRef()`
  (→ `Ref<EntityStore>`, null for console), `get(Argument)`, `provided(Argument)`, `getInputString()`.
- Command tree: `addSubCommand(AbstractCommand)` builds `reload`/`status` under a root; `addAliases(String...)`
  gives a second invocation name (`/discord` for `/viscord`) without a second implementation. `execute`
  returns `CompletableFuture<Void>` — return a completed future for a synchronous body rather than
  hand-managing completion.
- Permission helpers: `requireNoPermission()` for help/status (they must answer when nothing is configured)
  and `requirePermission(String)` for reload/mutating paths. The permission group that governs `/help`
  **listing** is a separate setter from the permission *check*; verify it on the target build before
  claiming a command is discoverable, and test discoverability through `--boot-command` rather than by
  assuming registration implies listing.
- `ConsoleSender.hasPermission` returns `true` unconditionally — the generated permission chain cannot
  stop the console. Deny mutating commands from non-player senders in your own `execute`.
- Messages: `Message.raw(String)`, `.bold(boolean)`, `.color(java.awt.Color)` / `.color(String)`.
- `PlayerRef`: `getUuid()`, `getUsername()`, `getTransform()` (`getPosition(): org.joml.Vector3d`),
  `getWorldUuid()`, `getReference()`, `hasPermission(String)`.

## Manifest

Keys from `PluginManifest.CODEC` (read them with
`javap -c PluginManifest | grep -oE 'String [A-Za-z]+'`): `Group`, `Name`, `Version`, `Description`,
`Authors[{Name,Email,Url}]`, `Website`, `Main`, `ServerVersion` (SemverRange; `"*"` is wildcard),
`Dependencies`, `OptionalDependencies`, `LoadBefore`, `SubPlugins`, `DisabledByDefault`,
`IncludesAssetPack`. The plugin identifier is `Group:Name`.

## Block I/O

`World` exposes no `getBlock`/`setBlock` — only `execute(Runnable)`, `getChunkStore()`,
`getChunkLighting()`. Block read/write lives in `…core.universe.world.chunk.*` (`WorldChunk`,
`BlockChunk`, `BlockOperations`, `ChunkColumn`, `BlockComponentChunk`) with coordinate helpers in
`com.hypixel.hytale.math.util.ChunkUtil`. Everything mutating runs on that world's ticking thread;
`Universe.get().getDefaultWorld()` is the lazy default target when the engine only hands you one
`Executor`.
