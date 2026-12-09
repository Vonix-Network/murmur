# Cross-Loader Porting And Parity For Architectury/Multiloader Mods

Use this reference when a single codebase must produce Fabric + NeoForge/Forge artifacts, or when porting a feature between loader cells while preserving behavior.

## Choose The Right Multiloader Shape

Architectury is useful when many features are genuinely shared and the loader-specific surface is small or repetitive. It is especially helpful for client/rendering/content mods where duplicate platform glue would be noisy.

For server-side utility/admin mods, a pure Java core plus thin loader glue per version can be faster and safer than forcing every platform through Architectury. Load `minecraft-mod-development` and its `perfect-1-to-1-porting-workflow.md` reference for that shape.

## Common Code Contract

`common/` may contain:

- pure domain logic and data models
- vanilla Minecraft code that compiles in the chosen shared mappings
- Architectury abstractions and registry wrappers deliberately chosen for cross-loader use
- command/config/storage abstractions that platform code wires into runtime

`common/` must not contain:

- `net.fabricmc.*` loader APIs
- `net.neoforged.*` or `net.minecraftforge.*` event bus/lifecycle APIs
- platform metadata assumptions
- client-only classes unless isolated in a client common source set that every loader handles safely

## Porting Workflow

1. **Reference cell first.** Make one loader cell compile, run, and pass a focused smoke test.
2. **Contract extraction.** Move only truly shared behavior into `common/`; leave lifecycle/registration in platform modules.
3. **Accepted-delta ledger.** List the exact differences allowed between Fabric and NeoForge/Forge: entrypoints, metadata, event API, networking registration, datagen entry, side annotations, dependency declarations, remap tasks.
4. **Sister-cell fan-out.** Give each subagent one platform tree, the accepted-delta ledger, and a `DO NOT TOUCH common/` rule unless the parent explicitly assigns common changes.
5. **Parity review.** Diff platform cells after the port. Differences outside the accepted ledger are bugs or must be justified.

## Platform Responsibilities

| Concern | Common? | Fabric cell | NeoForge/Forge cell |
|---|---|---|---|
| Domain/storage/config models | yes | no | no |
| Registry IDs/constants | yes | registration call may be platform | registration call may be platform |
| Entrypoint/lifecycle | no | `ModInitializer`/client initializer | `@Mod`, mod event bus, lifecycle events |
| Metadata | no | `fabric.mod.json` | `neoforge.mods.toml`/`mods.toml` |
| Events | maybe abstracted | Fabric API callbacks or mixins | Forge/NeoForge event bus |
| Networking | maybe payload model | Fabric networking registration/send | NeoForge/Forge networking registration/send |
| Datagen | usually platform | Fabric datagen entry/tasks | NeoForge/Forge gather data/tasks |
| Client rendering | often adapter | Fabric renderer registration | NeoForge/Forge renderer registration |

## Subagent Dispatch Template

```
TARGET CELL: fabric or neoforge/forge
REFERENCE CELL: <path + commit>
COMMON CONTRACT: <exact interfaces/classes>
ACCEPTED DELTAS: <bullet list>
FILES YOU OWN: <platform tree only>
DO NOT TOUCH: common/**, root build files, changelog, sibling platform tree
VERIFY: :<cell>:compileJava and the lightest run task/smoke available
```

## Parity Verification

- Build every platform artifact from a clean tree.
- Inspect each final jar for correct metadata and no duplicate/shaded runtime leaks.
- Boot each loader in a dedicated server/client as required.
- Run the same command/config/gameplay smoke on every platform.
- Compare generated resources and translation keys across artifacts.
- Run an adversarial review specifically for drift outside accepted deltas.

## Common Pitfalls

1. **Leaking loader APIs into common.** It compiles in one IDE/run config and fails in the sibling platform.
2. **Treating metadata as shared.** Fabric, Forge, and NeoForge manifests have different schemas; keep templates separate.
3. **Assuming `@ExpectPlatform` is magic.** Implementations must exist in the same package with matching signatures in every platform module.
4. **Shipping dev jars.** Fabric uses `remapJar`; Forge may require reobf; inspect final distributable artifacts.
5. **Skipping dedicated-server boot.** Client runs do not catch server-side classloading of client-only code.
6. **Claiming Quilt support from Fabric support.** Quilt needs explicit target metadata/deps/tests.

## Two Failure Classes A Server Boot Never Catches

Both of these passed a dedicated-server boot and then crashed a real client. Treat them as required checks
for any multiloader candidate.

### 1. Resolving a `DeferredRegister` entry during mod construction

Client-only registration wired through `DistExecutor.safeRunWhenOn(Dist.CLIENT, () -> X::init)` **from the
`@Mod` constructor** runs before the loader's registry phase. Any `DeferredRegister` entry touched there
(e.g. `MyMenu.MENU_TYPE.get()`) throws `NullPointerException: Registry Object not present: <id>` and the
mod is marked `ERROR`, after which Forge refuses further lifecycle events
("Cowardly refusing to send event ... to a broken mod state").

**Rule:** client screen/menu factories belong in `FMLClientSetupEvent` —
`@Mod.EventBusSubscriber(modid = MOD_ID, bus = Mod.EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)` plus
`@SubscribeEvent` and `event.enqueueWork(...)`. Never resolve a deferred entry in the constructor.

### 2. Exception handling in `CommandDispatcher` handlers

Brigadier command handlers that let a domain exception escape produce Forge's opaque
*"An unexpected error occurred when trying to execute the command"* with no detail. A validation failure
(insufficient funds, below-minimum bid, bad id) then looks like a broken command to the operator.

**Rule:** every command body must convert expected failures into `source.sendFailure(new TextComponent(msg))`.
Compare sibling command classes — if one file wraps handlers in try/catch and another does not, the unwrapped
one is the bug site.

## Bundled Catalogs Must Be Seeded, Not Just Shipped

Catalogs loaded from disk (`config/veco/shops/*.json`, `auctions.json`) are invisible on a fresh install even
when present inside the jar: the loader reads the filesystem and correctly reports "nothing loaded", which
looks like a mod bug to an operator who never created the files. Add an idempotent seeder that copies bundled
resources into `config/` on first server start (never overwriting existing files) and call it before any config
read. A `ShopCatalogLoader` that returns an empty catalog for a missing directory is behaving correctly —
the defect is the missing seed step.

## Gui Must Be Optional: Never Require The Client Mod

A modded `MenuType` cannot be constructed by a vanilla client. `player.openMenu(...)` or
`MenuRegistry.openExtendedMenu(...)` with a custom menu sends a container id the client cannot resolve, so the
feature is simply broken for anyone without the jar. A screen must therefore never be the **only** path to a
feature.

**Design rules:**

1. **Default to vanilla.** Track client capability server-side and assume "no client mod" until a handshake
   proves otherwise. Unknown clients must get the fallback, never a broken screen.
2. **Handshake explicitly.** Add a client -> server `hello` packet sent from the client entrypoint; on receipt
   mark that player as screen-capable. Clear the registry on server stop so a world switch cannot inherit
   stale identities.
3. **Every screen needs a command equivalent** that reaches the same server-side trade/action method. Refactor
   the trade method to take domain identifiers (`shopId`, `slot`) instead of the menu object, so the GUI and
   the command path share one implementation and cannot drift.
4. **Prefer text/chat over a vanilla chest menu as the fallback.** A chest menu cannot show prices or a
   right-click-sell action without a client mod, and container slots let a player *withdraw* items, which is a
   duplication risk. Commands are unambiguous and stay server-authoritative.
5. **Console must not crash.** `getPlayerOrException()` throws for console/command blocks; catch it and print
   the text view so admins can inspect catalogs.

## Do Not Render An Item Twice In A Container Screen

An `AbstractContainerScreen` already draws every stack added via `addSlot(...)`. Drawing the same stack again
in `renderBg` via `itemRenderer.renderGuiItem(...)` renders each item a second time at a different coordinate,
which reads as duplicated listings. Keep slot geometry as the single source of truth and position buttons
relative to the slot origin rather than drawing the item separately.


