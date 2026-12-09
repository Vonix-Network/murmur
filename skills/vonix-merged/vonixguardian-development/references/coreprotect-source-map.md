# CoreProtect v24.0 source surface map

CP source is checked out at `/root/staging/coreprotect-ref/CoreProtect`. Use this as the authoritative reference for VG parity work — the public docs page at `docs.coreprotect.net` is incomplete.

## Command classes (net.coreprotect.command)

Every `/co` subcommand from `CommandHandler.java`:

| CP subcommand | Handler class | Permission node | Default |
|---|---|---|---|
| `/co help` | `HelpCommand` | `coreprotect.help` | op |
| `/co inspect` (i, inspector) | `InspectCommand` | `coreprotect.inspect` | op |
| `/co lookup` (l, page) | `LookupCommand` | `coreprotect.lookup` + 12 child perms | op |
| `/co rollback` (rb, ro) | `RollbackRestoreCommand` | `coreprotect.rollback` | op |
| `/co restore` (rs, re) | `RollbackRestoreCommand` | `coreprotect.restore` | op |
| `/co purge` | `PurgeCommand` | `coreprotect.purge` | op |
| `/co reload` | `ReloadCommand` | `coreprotect.reload` | op |
| `/co status` (stats, version) | `StatusCommand` | `coreprotect.status` | op |
| `/co consumer` | `ConsumerCommand` | `coreprotect.consumer` | op |
| `/co migrate-db` | (in CommandHandler) | (console-only) | — |
| `/co near` | (delegates to Lookup) | `coreprotect.lookup.near` | op |
| `/co undo` | `UndoCommand` | (uses rollback perm) | op |
| `/co teleport` (tp) | `TeleportCommand` | `coreprotect.teleport` | op |
| `/co give` | `GiveCommand` | `coreprotect.give` | **false** |
| `/co apply` | `ApplyCommand` | (preview commit — internal) | — |
| `/co cancel` | `CancelCommand` | (preview cancel — internal) | — |

**Not in public docs but exist in source:** `teleport`, `give`, `apply`, `cancel`, plus the `stats` / `version` / `page` / `inspector` / `ro` / `re` aliases.

## Config fields (net.coreprotect.config.Config)

CP has ~55 public config fields, most as `boolean` per-event toggles. Key groups:

- **Master**: `MYSQL`, `ENABLE_SSL`, `DISABLE_WAL`, `HOVER_EVENTS`, `DATABASE_LOCK`, `NETWORK_DEBUG`, `API_ENABLED`, `VERBOSE`
- **Storage**: `MYSQL_HOST`/`DATABASE`/`USERNAME`/`PASSWORD`/`PORT`, `AUTO_PURGE`, `AUTO_PURGE_TIME`, `MAXIMUM_POOL_SIZE`
- **Event toggles**: `BLOCK_PLACE`, `BLOCK_BREAK`, `NATURAL_BREAK`, `BLOCK_MOVEMENT`, `PISTONS`, `BLOCK_BURN`, `BLOCK_IGNITE`, `FIRE_EXTINGUISH`, `EXPLOSIONS`, `ENTITY_CHANGE`, `ENTITY_KILLS`, `SIGN_TEXT`, `BUCKETS`, `LEAF_DECAY`, `TREE_GROWTH`, `MUSHROOM_GROWTH`, `VINE_GROWTH`, `SCULK_SPREAD`, `PORTALS`, `WATER_FLOW`, `LAVA_FLOW`, `LIQUID_TRACKING`, `ITEM_TRANSACTIONS`, `ITEM_DROPS`, `ITEM_PICKUPS`, `HOPPER_TRANSACTIONS`, `PLAYER_INTERACTIONS`, `PLAYER_MESSAGES`, `PLAYER_COMMANDS`, `PLAYER_SESSIONS`, `USERNAME_CHANGES`, `WORLDEDIT`
- **Behavior**: `LOG_CANCELLED_CHAT`, `HOPPER_FILTER_META`, `DUPLICATE_SUPPRESSION`, `EXCLUDE_TNT`, `SKIP_GENERIC_DATA`, `ROLLBACK_ITEMS`, `ROLLBACK_ENTITIES`, `UNKNOWN_LOGGING`
- **Query defaults**: `DEFAULT_RADIUS`, `MAX_RADIUS`
- **Meta**: `LANGUAGE`, `CHECK_UPDATES`, `ERROR_REPORTING`, `DONATION_KEY`, `PREFIX`

## Public API (net.coreprotect.CoreProtectAPI)

- `APIVersion()`, `testAPI()`, `isEnabled()`
- Lookups: `blockLookup`, `containerLookup`, `itemLookup`, `inventoryLookup`, `chatLookup`, `commandLookup`, `signLookup`, `sessionLookup`, `usernameLookup`, `queueLookup`
- Perf: `hasPlaced`, `hasRemoved`
- Logging façade: `logChat`, `logCommand`, `logInteraction`, `logContainerTransaction`, `logPlacement` (4 overloads), `logRemoval` (4 overloads)
- Mutation: `performLookup`, `performPartialLookup`, `performRollback`, `performRestore`, `performPurge`
- `parseResult(String[])`

Typed result classes under `net.coreprotect.api.result`: `BlockResult`, `ContainerResult`, `InventoryResult`, `ItemResult`, `MessageResult`, `SessionResult`, `SignResult`, `UsernameResult`, `ParseResult`, plus the abstract `CoreProtectResult`.

## Event listeners (60 classes)

`net/coreprotect/listener/**` — comprehensive Bukkit event coverage. Match VG cell-side event wiring against this list to find gaps.

- **Block** (16): BlockBreak, BlockBurn, BlockDispense, BlockExplode, BlockFade, BlockFertilize, BlockForm, BlockFromTo, BlockIgnite, BlockPiston, BlockPlace, BlockSpread, CampfireStart, TNTPrime
- **Entity** (14): CreatureSpawn, EntityBlockForm, EntityChangeBlock, EntityDamageByBlock/Entity, EntityDeath, EntityExplode, EntityInteract, EntityPickupItem, EntitySpawn, EntityTransform, HangingBreak, HangingBreakByEntity, HangingPlace
- **Player** (22): ArmorStandManipulate, CraftItem, FoodLevelChange, HopperPull/Push, InventoryChange/Click, PlayerBucketEmpty/Fill, PlayerChat, PlayerCommand, PlayerDeath, PlayerDropItem, PlayerInteract/Entity, PlayerItemBreak, PlayerJoin/Quit, PlayerPickupArrow, PlayerTakeLecternBook, ProjectileLaunch, SignChange, plus 4 inspector variants
- **World** (4): ChunkPopulate, LeavesDecay, PortalCreate, StructureGrow

## Language bundles

14 languages under `/root/staging/coreprotect-ref/CoreProtect/lang/*.yml`:
`en, de, es, fr, ja, ko, pl, ru, tr, tt, uk, vi, zh-cn, zh-tw`

Format is flat YAML `KEY: "value"` with CP's own key names (`INVALID_ACTION`, `MISSING_PARAMETERS`, `TELEPORT_PLAYERS`, etc.). When porting to VG's `Messages` key set, semantically map to VG keys — don't copy CP's key names.

## License note

CoreProtect is **LGPL-3.0-or-later**. VonixGuardian is **MIT**. Do NOT copy CP code verbatim. Read for structural/semantic reference only; write independent implementations.
