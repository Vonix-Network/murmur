# Dragon-mod facts for the HTTYD pack lane

Verified specifics for the two How To Train Your Dragon cores. Kept out of SKILL.md because it is
domain depth, not an always-on rule — but it is the reference a pack decision cites.

---

## Dragons of Berk (CurseForge 968560)

- Current 1.21.1 build: `dragonsofberk-1.21.1-1.2.3.jar` (~11 MB), NeoForge `[21.1.0,21.2.0)`,
  **requires GeckoLib `[4.7,5.0)`**, optional `cloth_config` ≥15 client-side.
- The loader range is a **hard upper bound: never bump a pack holding this to NeoForge 21.2.**
- CurseForge-only. The CDN path is `https://edge.forgecdn.net/files/<fileId[:4]>/<fileId[4:]>/<name>`;
  `mediafilez.forgecdn.net` 403s on the same path, and `api.curseforge.com` may 403 even with a key
  present. `https://api.cfwidget.com/minecraft/mc-mods/<slug>` answers without a key and lists file ids.
- 15 species: night_fury, light_fury, night_light (hybrid), triple_stryke, skrill, stormcutter,
  deadly_nadder, gronckle, monstrous_nightmare, zippleback, speed_stinger, speed_stinger_leader
  (not tameable), stinger, terrible_terror, flightmare, deathgripper.
- **Breeding is the depth**: `DragonBreedGoal`, per-species `*Egg` entities, `DragonHatchTimeConfig`,
  `nightlight` hybrid via `setHybrid`, 13 `*_breed_food` item tags. `getBreedOffspring` is real.
- **Spawns are TOML, not datapack biome tags**: `config/dragonsofberk-spawns.toml`, one
  `"weight | minGroup | maxGroup | biome,biome,..."` entry per species. Retargeting is one file.
  Companion configs: `-hatch-times`, `-damages`, `-speeds`, `-skins`, `-targets`, `-oregen`.
- **Authored biome stack is BOP + Twilight Forest + BetterEnd, not Terralith.** Of 182 biome
  references: `minecraft` 82, `biomesoplenty` 65, `betterend` 19, `twilightforest` 16,
  **`terralith` 0**. All 54 BOP and 19 BetterEnd names it references exist in the 1.21.1 builds.
- **Its progression spine is the End.** `night_fury_data` gates on `minecraft:the_end` plus 19
  BetterEnd biomes — the Night Fury is an End dragon, not an Overworld one.
- BetterEnd on NeoForge exists only as the unofficial **"BetterEnd: New Dawn"** fork
  (`github.com/Reijin2312/BetterEnd_Neoforge`, MIT), which requires BCLib + WunderLib + WorldWeaver —
  all New Dawn forks. Pin them; treat a single-maintainer chain under the endgame as a named risk.
- **Reachability verified**: with the full 8-mod stack booted, all 19 BetterEnd biomes are locatable
  in the vanilla End. BetterEnd injects into `minecraft:the_end` (`WoVer - The End BiomeSource`,
  "Merged 21 additional Surface Rules for Dimension minecraft:the_end") rather than shipping a
  dimension. The method trap: `locate biome` searches the **executor's** dimension, so without
  `execute in minecraft:the_end run locate biome …` an End-biome query returns 0/N and looks broken.
- Skin system: PNGs at `config/dragonsofberk/skins/<species>/<name>.png` plus `index | weight | name`
  entries (indices ≥1000 free; weight sets rarity *and* extra feeds to tame).
- **No variant loader for 1.21.1.** `Isle of Berk Variant Loader` (CF 908401) is 1.18.2 Forge only,
  as are its descendant variant packs.
- `LivingEntity`/taming traps that bite its test fixtures: a server-side `/ride <player> mount
  <dragon>` bypasses the mod's own taming path and yields a mounted-but-inert creature. Real
  taming is `canBeTameRidden(Player)`; in creative the right-click interaction calls `tameWithName`.
  `Owner` is absent from NBT until tamed and `Sitting:1b` blocks flight, so a fixture can pre-set
  `Owner:[I;<uuid ints>]` to get a deterministic mounted state.

## Book of Dragons (Modrinth `book-of-dragons`, CF `book-of-dragons`)

- 1.21.1: `bookofdragons-1.4.2-1.21.1.jar` (~13 MB), NeoForge `[21.1,)`, requires
  **`faunaengine` `[1.3,)`** (FAUNA Engine, same author). ARR. Do **not** ship AzureLib — 1.4.1
  replaced it with a proprietary model format.
- 10 species (not 9): deadlynadder, gronckle, hideous_zippleback, hobgobbler, monstrousnightmare,
  nightfury, skrill, speed_stinger, terrible_terror, whispering_death.
- **Zero breeding.** `DragonBase.getBreedOffspring` is `aconst_null; areturn`; no `*Egg` classes, no egg
  registry entries, no egg recipes. The lang file ships `dragon_egg` / `tamed_lineage` strings for a
  feature that is not wired — do not design a questline against it.
- Progression that DOES exist: bond levels with named unlock gates (orders, whistle range, temper,
  second ability, chest, **target assist at 6**, scavenge, catch-fall, Split Fins) and 25 advancements.
  Gate capstones on **named capabilities**, never on "bond level 10" — that level is not shipped.
- Spawns are **per-species datapack JSON** (`data/bookofdragons/spawn/*.json`) with data-driven
  midpoints: `world_age min_days` 3/8/12/15/20 for speed_stinger/nightmare/whispering_death/skrill/
  nightfury; five species (nadder, gronckle, zippleback, hobgobbler, terror) have **no** day gate.
  Every species hard-gates `{"dimension": "minecraft:overworld"}` — BoD dragons do not spawn elsewhere.
- **Biome tags are Terralith-first**: 156 of 205 entries across all 20 tags are `terralith:` ids, all
  marked `required: false`. Two are stale against Terralith 2.6.2 (`cave/crystal_caves` in
  `rocky_caves`; `mountain_steppe` in `has_roost_cave` + `mountains`) — harmless, they drop silently.
- Rarity of those structures is `random_spread` with `spacing` 20–32; `roost_cave` pins
  `start_height: {"absolute": -6}`.
- **The Dragon Whistle is Overworld-only** (`…dragon_whistle.not_outside = "The whistle only works
  outside in the Overworld"`, plus `…other_world`). Dragon transport does not cross dimensions, and
  vanilla entities do not follow portals — so any chapter about taking a dragon into another
  dimension is not implementable with shipped mechanics. Reframe rather than promise it.
- **Dragon survivability is complete**: `bookofdragons.config.incapacitation` (collapse instead of
  death, default on), the `PartWounds` / `PartWounds$Wound` part-wound system with `injury.down` /
  `injury.stat` / `injury.weaker` strings, `need.collapsed` / `need.wounded` states, and armour
  modelled as a **stat** (`stat.con.tip = "Health, armor and healing"`) rather than an item.
- **Dragon inventory is 17 slots, no armour slot**: `DragonInventoryMenu.getDragonInventorySize()`
  returns 17; slot 0 is saddle-only (`mayPlace` compares `Items.SADDLE`), slots 1–16 are storage.
  `InventoryComponent.inventory` is a fixed `SimpleContainer`, ARR. No Curio/Trinket/Equipment class
  anywhere in the jar.
- **Roosts**: `bookofdragons:roost_controller` (5 structure sets, 20 `has_roost_*`/biome tags, 5 roost
  map items, rattle-staff roost binding). The logic underneath is FAUNA's `RoostBlockEntity`.
- Read-only facts worth citing: `ModEntities` registers exactly the 10 species + `hooligan_drifter`;
  `Book of Dragons` is sold by the Hooligan Drifter who arrives on the `Acquire Hardware`
  advancement.

## FAUNA Engine (Modrinth `fauna-engine`) — the library under BoD

- 1.21.1: `faunaengine-1.3` (~3.6 MB), NeoForge `[21.1,)`, ARR. 1,718 classes; it mixins
  `Level`, `Player`, `Camera`, `MouseHandler`, held-entity rendering and recipe locking.
- **`RoostBlockEntity` ships the whole claiming system** — `claim`/`assign`/`forfeit`/`release`,
  multi-block `members`, `slots()`/`freeSlots()`, `RoostLedger` persistence, `placedBy`, `conqueror`,
  `use()`, `serverTick`/`heartbeat`. **Zero upkeep** (no upkeep/feed/maintain/cost/decay/hunger hit
  anywhere in `net.magister.liberanimalium.roost`).
- **`RoostModule` is decorative**: `public interface`, but `RoostBlockEntity.addModule(...)` is
  `protected final` and called only from the owner's own constructor. `FaunaBase` has no public
  roost accessor, and `RoostTenancyComponent` exposes only `explain()` / `searchNow()` / `save` /
  `load` — no setter, no invalidate. Rich reads, no writes: roost *upkeep* is not buildable from a
  companion without a mixin into an ARR tick path.
- A claimed roost grants: a **home anchor** (`keep()` → `setRoostPosition(pos)`), tenancy state,
  species `roosts: true` gating, spawn affinity (`SpawnCondition$NearRoost(empty, kind)`), and slot
  capacity. It grants **no** regen, buff, resistance or heal.
- **`FaunaWeightClass` has a `TITANIC` value** that no BoD species uses (max in use is `HEAVY`) — and
  BoD already ships `weight.titanic` and `stage.titan_wing` translations with no user. An apex
  creature activates dormant scaffolding rather than inventing a tier.
- Per-part damage primitive: `FaunaBase.hurtThrough(FaunaPartEntity, DamageSource, float)`. BoD routes
  it through `PartWounds`, a datapack `SimpleJsonResourceReloadListener` whose `Wound` record is
  `(part, limit, mendPerTick, groundedTicks, line)` — break a named part past `limit` and the creature
  is grounded for `groundedTicks`. That is a ready-made phase primitive for a boss fight.
- **No boss bar anywhere** in FAUNA or BoD — zero `ServerBossEvent`/`BossEvent` references. A boss
  encounter owns its own bar.

## Cross-core decision rules

- **Keep the two cores in separate packs.** They overlap on 8 of 15 species, both define an item
  named `Book of Dragons` and one named `Gronckle Iron`, and both bind a Grab key. Decisively, their
  worldgen stances are opposite (BoD 76% Terralith, DoB 0%), so no single worldgen choice is correct
  for both.
- **Per-core findings do not transfer.** Camera, taming, flight and spawn facts were each measured on
  one core; restate them per pack instead of assuming the sibling behaves the same.
- **Camera never rolls with the dragon on either core.** Two instruments agreed, with a positive
  control (write 45.0 into `FaunaCameraState.currentBodyRoll`, read it back, watch the mod recompute
  it to 0). `currentBodyRoll` is only written on the non-`ClimbEngine` branch, so it sits at 0 during
  ordinary flight — which is the camera behaving correctly, not a dead probe.
- **`barrelRollEnabled = false` is the shipping pin** for a broad audience: A/D steers with natural
  banking instead of barrel-rolling on every turn. Verified *not* inert (`RideSettings.isBarrelRollEnabled()`
  read 0 at runtime; A/D stopped rolling the dragon). Residual ±90° excursions are climb/dive
  attitude from the flight model, not steering — so flight-training prose must say "A/D steers; the
  dragon's body rolls with climb and dive", never "banks into turns".
