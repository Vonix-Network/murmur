# Full-Stack Minecraft Gameplay Systems

Use this reference when a task goes beyond server-side utility glue and touches real gameplay/content: GUIs, menu-backed containers, block entities, custom entities/bosses, models/assets/animations, networking, particles/sounds, recipes/loot, worldgen, or client rendering.

Primary targets: NeoForge 1.21.x, Fabric 1.21.x / 26.1.x docs, and legacy Forge 1.20.1 by adaptation from the existing Forge reference.

Authoritative docs consulted:
- NeoForge entities: https://docs.neoforged.net/docs/1.21.11/entities/
- NeoForge networking: https://docs.neoforged.net/docs/1.21.11/networking/
- NeoForge block entities / BERs: https://docs.neoforged.net/docs/1.21.11/blockentities/ and `/blockentities/ber`
- NeoForge GUI menus/screens: https://docs.neoforged.net/docs/1.21.1/gui/menus and `/gui/screens`
- NeoForge models/model datagen: https://docs.neoforged.net/docs/1.21.11/resources/client/models and `/resources/client/models/datagen`
- Fabric entities, block entities, menus, networking, rendering, datagen: https://docs.fabricmc.net/develop/
- Blockbench formats: https://www.blockbench.net/wiki/blockbench/formats
- GeckoLib wiki: https://github.com/bernie-g/geckolib/wiki/Getting-Started and https://wiki.geckolib.com/

---

## 0. Universal build order for content-heavy features

For any feature with both gameplay and visuals, build in this order:

1. **State contract** — define IDs, config keys, saved fields, network packet shapes, permissions, and accepted deltas before writing code.
2. **Registries** — block/item/entity/menu/sound/particle/recipe/data component/attachment registrations. Inspect the actual registration calls and lifecycle/event-bus attachment, then inspect the loaded registry. A Javadoc reference to a registry or renderer class, or a compiled helper with that name, does not register content.
3. **Server-authoritative behavior** — simulation, inventory mutation, damage, AI, cooldowns, loot, persistence. Client only requests or renders.
4. **Sync layer** — menu `DataSlot`/slots for simple values, block-entity update packet for block data, custom packets for complex state. Validate all C2S packets server-side.
5. **Client presentation** — screen, renderer, model layer, BER, particles, sounds, HUD overlays. Keep in client source set / client event subscribers.
6. **Assets + datagen** — blockstates, models, client item definitions, recipes, loot, tags, lang, particles, sounds, equipment assets.
7. **Proof** — `runData`, build, `runClient`, dedicated `runServer`, persistence restart test, packet abuse test, and a missing-asset scan.

Never start with Blockbench or GUI textures before the server state and IDs are frozen. Assets without state contracts produce beautiful desync bugs.

### Disposable runtime procedure

Apply this before the `runServer`, `runClient` or GameTest examples below. Public/production operation still requires its own authority; these steps describe private development runs only.

1. **Resolve the run, artifact and network boundary.** Pin the scratch directory, exact JAR hashes, loader stack, owned process handle and test port. Initialize explicit loopback binding in every generated `server.properties`, including GameTest, registry-dump and retry directories. Do not assume correcting one run directory changes the template used by the next launch.
2. **Check for a port conflict before starting another runtime.** On Linux, call `terminal(command="ss -ltnpH 'sport = <port>'", workdir="<owned-run-root>", timeout=30)` after substituting the pinned integer port. Inspect an existing listener's UID, command and working directory before acting. Reuse or clean up only an owned test instance under the existing authority; never kill an unrelated listener to make a test pass.
3. **Launch one owned runtime through the verified toolchain.** Retain its exact arguments, candidate identity, log path and cleanup handle. A registry-dump retry is another runtime and must obey the same ownership, network and concurrency checks.
4. **Read back the actual listener before exercising gameplay.** Repeat the listener query and match its PID to the owned test process. A normal host-network offline test must bind the approved loopback address; wildcard addresses such as `*`, `0.0.0.0` and `[::]` do not satisfy that boundary. A config edit alone is not proof of the active bind. For an approved isolated-network runner, inspect inside and outside the namespace; an empty host listener list alone does not prove the game is ready.
5. **Check game health independently of the build wrapper.** Read the startup log for the intended mods, campaign resources and registry/data loads, not only `Done` or Gradle's final status. A game crash or content-load exception can coexist with `BUILD SUCCESSFUL`. Record that as a failed runtime check and preserve the actual cause, including a port collision. Before declaring the test lane quiescent, inspect owned child JVMs and listeners separately: stopping a launcher wrapper does not prove that a backgrounded game server exited.
6. **Exercise and clean up the owned instance.** Perform the required ordinary-player interaction, persistence and multiplayer checks, then stop only the recorded test process and verify its listener is gone. Retain logs and candidate artifacts; remove only owned expendable scratch.
7. **Contain a boundary violation rather than repeating it.** Within the existing incident authority, stop the verified offending test instance, preserve source/logs and verify the listener is gone. If a worker recreates the unsafe boundary in a fresh run directory, halt that runtime-producing execution and issue a scoped successor instead of patching successive generated configs while it keeps launching. Continue independent source/build work under a code-only contract while the launcher is repaired. Do not describe a namespace-creation probe as a proven isolated Minecraft launcher.

---

## 1. Client/server split: non-negotiable rules

- Dedicated servers cannot load client classes. Rendering, `Screen`, `Minecraft`, `EntityRenderer`, model, texture, `GuiGraphics`, `HandledScreen`, and particle provider code must stay in a client source set or a client-only event subscriber.
- Logical server owns truth: health, damage, inventory, block entity contents, quest state, boss phase, cooldowns, rewards, worldgen, and permissions.
- Logical client may render, predict harmless UI, and send requests. It may not decide item rewards, damage, teleport, purchases, unlocks, or entity spawns.
- C2S packets are untrusted. Validate distance, dimension, block still exists, entity still exists, chunk loaded, player permission, cooldown, inventory ownership, and expected screen/menu id.
- If a client button mutates gameplay, the click handler sends a small packet; server validates and mutates; server then syncs back via menu data/block update/custom packet.

Dedicated-server smoke test catches split mistakes faster than reading code:

```bash
./gradlew runServer
# or boot the built jar in a real server folder
# Failure signatures: NoClassDefFoundError net/minecraft/client/..., ClassNotFoundException Screen/Renderer/Minecraft
```

---

## 2. Block entities, containers, and menu-backed GUIs

Use a **block state** for finite, small, render-relevant state: facing, lit, open, powered, waterlogged, tier, shape. Use a **block entity** for unbounded/mutable data: inventories, energy, fluids, owner UUIDs, progress timers, custom names, recipes, multiblock caches.

### NeoForge shape

- Register `BlockEntityType<?>` with `DeferredRegister` on the mod bus.
- The block must implement `EntityBlock` or extend a vanilla/NeoForge base that creates a block entity.
- Save own data through `loadAdditional` / `saveAdditional`; call super; avoid reserved keys (`id`, `x`, `y`, `z`, `NeoForgeData`, `neoforge:attachments`).
- Call `setChanged()` after server-side data mutation or the chunk may not save.
- For client-visible state, implement update tag/packet or send a custom packet, then call `Level#sendBlockUpdated` server-side.
- For other mods' objects, use **data attachments** for extra persisted data and **capabilities** for interoperable behavior such as item/fluid/energy handlers.

### Fabric shape

- Register `BlockEntityType<T>` in `Registries.BLOCK_ENTITY_TYPE`.
- Block implements `EntityBlock` / extends `BaseEntityBlock` and returns a new BE in `newBlockEntity`.
- Serialize through current mapped NBT/value APIs; always mark dirty after inventory/progress changes.
- Put BER/screen classes in the client source set when split sources are enabled.

### Containers and menus

Menus are **views**, not storage. The block entity/entity/item capability holds data; the menu exposes slots/data to a player.

Menu-backed GUI checklist:

- [ ] Data holder exists (`BlockEntity`, entity, player data, item stack component, or server service).
- [ ] `MenuType` / screen handler type registered.
- [ ] Menu has server constructor with real data and client constructor with dummy/default data.
- [ ] `stillValid` checks block/entity still exists and player is close enough.
- [ ] `quickMoveStack` / shift-click behavior is implemented; bad shift-click dupes items.
- [ ] Slots wrap the right inventory/capability/container and respect side/filter rules.
- [ ] Simple synced numbers use `DataSlot`/property delegates; complex state uses custom packets or BE updates.
- [ ] Screen is client-only and registered via `RegisterMenuScreensEvent` (NeoForge) or `MenuScreens.register` / `HandledScreens.register` (Fabric, depending mappings/API line).
- [ ] Open action runs server-side (`ServerPlayer#openMenu`, Fabric equivalent) and returns sided success.

Common duplication bugs:
- Mutating inventory on both client and server.
- Forgetting `setChanged()` after slot changes.
- Returning `ItemStack.EMPTY` incorrectly from `quickMoveStack`.
- Client constructor reading a block position that was never sent in extra data.
- Not rechecking that the block entity at `pos` is still the expected type.

---

## 3. Screens, HUDs, and GUI rendering

Two GUI families:

1. **Standalone client screen** — settings, manual, client-only visual tool. Extend `Screen`; open with `Minecraft.getInstance().setScreen(...)`; no server mutation without packets.
2. **Menu/container screen** — inventory-like server-backed interaction. Extend `AbstractContainerScreen` / `HandledScreen`; backed by a registered menu/screen handler.

GUI rules:
- Relativize coordinates with current screen width/height and GUI scale. Do not hardcode absolute monitor pixels.
- Use `leftPos`/`topPos` or `x`/`y` offsets for menu screens; labels inside label-render methods are already translated in some APIs.
- Put GUI textures under `assets/<modid>/textures/gui/...` or atlas sprite paths documented by the target version.
- Colors are commonly ARGB in modern GUI APIs.
- For 1.21.6+ rendering changes, prefer higher-level GUI abstractions and render-state/extractor APIs instead of raw OpenGL or old immediate-mode habits.
- Never call legacy OpenGL directly. Fabric docs explicitly warn that 1.17+ requires Minecraft's buffer/rendering system and future Vulkan work makes raw OpenGL even less safe.

Validation:
- Resize window and change GUI scale.
- Open/close repeatedly.
- Shift-click every slot.
- Click buttons with stale state (block destroyed, entity dead, wrong dimension).
- Test dedicated server boot for client-class leaks.

---

## 4. Networking and sync packets

Use custom networking only when menu slots/data or vanilla sync are insufficient.

### NeoForge 1.21.x

- Register payloads via `RegisterPayloadHandlersEvent` on the mod bus.
- Define a `CustomPacketPayload` type, `Type`, and `StreamCodec`.
- Use `PayloadRegistrar` for `playToClient` / `playToServer`.
- Use `ctx.enqueueWork(...)` or the documented context handoff before touching world state.
- Send with `PacketDistributor` helpers.

### Fabric 1.21.x / 26.1.x

- Define a `CustomPayload` record with an ID and `PacketCodec`.
- Register receivers with `ServerPlayNetworking.registerGlobalReceiver` or `ClientPlayNetworking.registerGlobalReceiver`.
- Use `context.server().execute(...)` / `context.client().execute(...)` before mutating game/client state.
- Send C2S with `ClientPlayNetworking.send(payload)` and S2C with `ServerPlayNetworking.send(player, payload)`.

Packet design rules:
- Prefer IDs/positions over full object dumps.
- Include dimension if positions can cross dimensions.
- Do not trust client entity IDs alone; re-resolve and range-check.
- Rate-limit spammy C2S actions.
- Keep payloads versioned for long-lived mods.
- If a packet opens a screen, also verify the player is still allowed to access that screen.

Packet abuse checklist:
- Send while far away.
- Send after closing screen.
- Send after block/entity removal.
- Send in wrong dimension.
- Send with negative counts or huge counts.
- Send before login/configuration phase is ready.

---

## 5. Models, textures, Blockbench, and animations

### Vanilla/loader JSON models

Model files define cuboid elements, parent models, texture slots, item display transforms, and optional loader-specific fields. Blocks use blockstate files to select models; modern items may also use separate client item definitions depending on version.

Asset minimums:

- Block: block registration, optional block class, blockstate JSON, block model JSON, item model/client item JSON, texture(s), loot table, tags, lang.
- Item: item registration, item model/client item JSON, texture, lang, creative tab, recipe/tag if relevant.
- Armor: item registrations, armor material/equipment asset key, item models, equipment asset JSON, `textures/entity/equipment/humanoid/...` and `humanoid_leggings/...` in modern Fabric/vanilla layout.
- Particle: particle type, client provider/factory, `assets/<modid>/particles/<id>.json`, `textures/particle/*.png`.
- Sound: `SoundEvent`, `sounds.json`, `.ogg` under `sounds/`, logical-server playback.

NeoForge model facts:
- Optional `render_type` should be the strictest valid group; solid is faster than cutout, cutout faster than translucent.
- Use model datagen for repetitive block/item models; use Blockbench for complex geometry.
- Standalone models for BER/special rendering can be registered via model events when not directly tied to a block/item.

Fabric datagen facts:
- Enable datagen through the Fabric API Gradle DSL / template.
- Datagen outputs to `src/main/generated`.
- Use `FabricModelProvider` with `generateBlockStateModels` and `generateItemModels`.
- Add providers in the `DataGeneratorEntrypoint`.

### Blockbench format selection

- **Java Block/Item**: normal block/item JSON. Great for static block/item models within vanilla constraints.
- **Modded Entity**: Java entity model export for custom mobs/entities.
- **GeckoLib Model**: animated entities, block entities, items, armor. Requires GeckoLib dependency/runtime and generated geo/animation/controller code.
- **Generic Model / OBJ / glTF**: useful as an intermediate, but Minecraft runtime support depends on loader/model loader.

Blockbench limits/hazards:
- Vanilla Java block models are cuboid JSON and can hit lighting/culling issues if elements exceed normal bounds.
- Keep texture sizes power-of-two and atlas-friendly unless the target renderer explicitly supports more.
- Validate exported pivot/rotation names; invalid bone names break animation/controller code.
- Commit `.bbmodel` source files when possible; exported JSON alone is painful to edit later.

### GeckoLib usage rule

Use GeckoLib when you need runtime animation for entities, armor, items, or block entities that vanilla keyframe/model systems do not handle cleanly. GeckoLib docs use Mojmap/Parchment names; convert names if working in Yarn.

---

## 6. Custom entities, bosses, AI, and gameplay mobs

Entity work checklist:

- [ ] Choose the correct superclass: `Monster`/hostile, `PathfinderMob`, `Animal`, `TamableAnimal`, `Projectile`, vehicle, display/interaction/marker, or plain `Entity` only when no vanilla base fits.
- [ ] Register `EntityType` with category, size, tracking range, update interval, fire immunity/summon/save behavior as needed.
- [ ] Register attributes for living mobs.
- [ ] Add AI goals in priority order; separate target goals from behavior goals.
- [ ] Implement persistence for custom phase/cooldown/state.
- [ ] Register renderer/model/layer client-side only.
- [ ] Add spawn egg if useful.
- [ ] Add spawn placements/biome modifiers/worldgen if naturally spawning.
- [ ] Add loot table, sounds, particles, lang, tags if relevant.

Boss design:
- Use a server-side boss bar (`ServerBossEvent` / `ServerBossBar` depending mappings/version; verify target names in sources).
- Add players to the boss bar when tracking/near/engaged; remove on stop tracking, death, dimension change, logout.
- Store phase server-side; sync only visual data needed by the client.
- Drive phases from deterministic health thresholds/timers/events, not client animation state.
- Validate despawn/persistence rules: bosses often need `removeWhenFarAway=false`, custom save fields, and chunk/structure ownership policy.

Boss validation:
- `/summon` entity, relog near it, restart server, change dimension, die/respawn, unload/reload chunk.
- Fight with two players; ensure bossbar adds/removes correctly.
- Kill with command and normal combat; loot/advancement/quest progress fire once.
- Test on dedicated server to catch renderer imports in common code.

---

## 7. Gameplay systems beyond entities

### Items, tools, armor, and data components

- Modern item custom data should use data components rather than raw ad-hoc NBT where the target version supports it.
- Keep stack state immutable or copy-on-write where APIs expect it; never mutate shared singleton item instances for per-stack data.
- Armor in modern versions needs both item model/client item data and worn equipment texture/model data.
- Custom tools should define tier/material, repair tags, durability, enchantment value, attributes, and mining tags.

### Recipes, loot, advancements, tags

- Prefer datagen for all repeatable JSON.
- Register custom recipe serializers/types when adding new crafting machines or mechanics.
- Use codecs/map codecs for data-driven custom recipe/config formats.
- Tags are API surface. Stable tags make compatibility easier than hardcoded item lists.
- Loot tables differ for blocks, entities, and generated chests; test all three if touched.

### Worldgen, dimensions, structures

- Worldgen should be data-driven where possible: features, configured/placed features, biome modifiers, tags.
- Avoid generating chunks from hot tick code.
- Keep structure/chunk ownership data in saved data or chunk attachments, not static maps.
- Pregenerate-heavy logic belongs in explicit commands/tasks with progress, cancellation, and throttling.

### Particles and sounds

- Spawn particles client-side for purely local visuals; send S2C packet or use server spawn APIs for multiplayer-visible effects.
- Play gameplay sounds on the logical server so nearby players hear them; local UI sounds may be client-only.
- Fabric docs note sound volume > 1.0 increases audible distance rather than actual loudness beyond max; roughly volume * 16 blocks.

---

## 8. Data storage choices

- **BlockEntity fields**: best for a custom block's own persistent data.
- **SavedData / persistent state**: global or per-level systems (quests, boss arenas, region registry, claimed chunks index).
- **Data attachments**: extra data on existing entities/chunks/block entities, especially NeoForge.
- **Data components**: item stack data in modern versions.
- **External DB**: large audit logs, rollback history, economy at scale, cross-server data.
- **Config**: rules and defaults, not live mutable player/world data unless intentionally simple.

Data design checklist:
- Version every saved schema.
- Make migrations idempotent.
- Never keep `Player` object refs in long-term storage; store UUIDs.
- For chunk/block positions, store dimension + pos.
- Batch disk/DB writes; never write synchronously from hot tick/entity events.

---

## 9. Validation matrix for full-stack features

Minimum checks before claiming a gameplay feature works:

```bash
./gradlew runData      # generated JSON appears and no provider crash
./gradlew build        # compile/package
./gradlew runClient    # model/screen/renderer/assets visible
./gradlew runServer    # dedicated server no client-class load
```

Manual game checks:
- `/give` every item; no missing purple/black textures unless expected.
- Place/break every block; loot/tags/tool requirements correct.
- Open every menu; shift-click and close/reopen.
- Restart world; block entity/entity/player data persists.
- `/summon` entity; renderer/model/animations/attributes/AI work.
- Multiplayer: second player sees entity, particles, sounds, block updates, bossbar.
- Abuse packets/buttons from stale context; server rejects.
- Remove optional dependencies; metadata/dependency errors are clean.

If any check requires a specific mod loader version, record it in the task output and in the accepted-delta ledger for ports.

---

## 10. Story-driven packs: content contracts before parallel creation

This section is a design and handoff procedure, not evidence that a particular story engine, script hook or campaign has been implemented.

1. **Define the player loop.** Specify a complete opening interaction: a character's problem, discoverable lead, learned tool, puzzle, encounter and visible consequence. Describe new mechanics through concrete player actions rather than technical module names.
2. **Freeze shared narrative/content contracts.** Pin stable namespaced IDs, chapter and entry schemas, milestone dependencies, dialogue nodes/choices, encounter references, restoration rules and reward ownership. Separate gameplay quests from reference entries when declaring totals. Validate every edge and the dependency graph; repeated boilerplate is not authored content merely because the count matches.
3. **Assign one owner per responsibility.** Native code owns authoritative progression, persistent decisions, reward receipts, recovery, complex AI and packet validation. Scripts compose recipes, loot, trades and supported integrations. Version-controlled data owns dialogue, objectives, templates and configuration. The quest book observes or adapts authoritative state rather than secretly becoming a second campaign database.
4. **Partition parallel work by paths and interfaces.** Narrative/quest authoring, native runtime/tooling, and pack/world/assets are useful lanes only after the shared schema is pinned. Give each lane disjoint writable paths, an integration surface and a report contract; prohibit workers from changing another lane to conceal a mismatch. Reuse existing mechanics unless an actual capability gap justifies another implementation.
5. **Build one complete playable arc first.** Map each authored objective to its loaded item/entity/device ID, handler, permitted state transition and observable result. Missing adapters remain explicit integration gaps; never replace them with manual checkboxes or operator-only completion commands. Demonstrate a normal player's conversation, tool acquisition/use, puzzle, guardian, reward and world consequence before scaling the content. Structure hulls and marker mounts are draft geometry until registered devices and encounters make them functional. Preserve the full campaign backlog: a vertical slice is a milestone, not permission to replace the requested product with a demo.
6. **Test story-specific failure paths.** Cover lost essential tools, full inventories, death, disconnect, restart between victory and reward, simultaneous claims, late joiners and party changes. Keep world restoration limited to authored public structures so player builds are not rewritten. Prove solo solutions for every mandatory co-op-style puzzle.
7. **Report each evidence level separately.** Authored dialogue JSON does not prove registration/loading; valid structure JSON does not prove a usable temple; server readiness does not prove client conversations or a playable campaign. Record the actual client interaction and consequence, and leave unavailable gameplay/visual gates explicit. Follow `curseforge-publishing` for platform-only dependencies and final App export rather than labeling a local development bundle a public pack.
