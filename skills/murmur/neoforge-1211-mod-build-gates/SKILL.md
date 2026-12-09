---
name: neoforge-1211-mod-build-gates
description: Use for NeoForge 1.21.1 mod builds and RCON gates.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: minecraft
---

<!-- provenance: hermes-oro:minecraft/neoforge-1211-mod-build-gates sha256:a4ff087ae1f0a8fd; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# NeoForge 1.21.1 builds and gates (Windows dev box)

## Toolchain that actually works

- **JDK 21 for MC 1.21.1, and always the project's own `./gradlew` — there is no `gradle` on PATH.**
  Two hosts: the Windows dev box keeps JDKs in `C:/Users/Pargon/.jdks/` (`jdk-17.0.20.1+1`,
  `jdk-21.0.12.1+1`, `jdk-25.0.4.1+1`); the Linux host uses `/usr/lib/jvm/java-21-openjdk-amd64`.
  On Linux the *default* `java` is JDK 25, and Gradle 8.x then dies at configuration with
  `BUG! exception in phase 'semantic analysis' … Unsupported class file major version 69` — pin
  `org.gradle.java.home=/usr/lib/jvm/java-21-openjdk-amd64` in `gradle.properties` rather than
  relying on the shell's `JAVA_HOME`.
- The MSYS/native split bites every time: bash `PATH` needs the **MSYS form**
  (`/c/Users/Pargon/.jdks/jdk-21.0.12.1+1/bin`) while `JAVA_HOME` must stay **native**
  (`C:/Users/Pargon/.jdks/jdk-21.0.12.1+1`) for Gradle. Mixing them prints `bash: java: command not found`
  even though the JDK is installed. Same rule for any path handed to python: native (`C:/...`) works, `/c/...` does not.
- Working template: `https://github.com/NeoForgeMDKs/MDK-1.21.1-ModDevGradle` (`main` branch zip).
  There is **no** `neoforge-<ver>-mdk.zip` on `maven.neoforged.net` (404) and the `neoforged/MDK` repo only holds a
  README pointing at the mirrors. `gradle.properties` carries `mod_id/mod_name/mod_group_id/mod_version/neo_version`.
- First build ~5 min (decompiles + patches MC, 5k+ sources); later builds are seconds with the daemon and
  configuration cache.

**A declaration is not the guard — the build that runs is.** A source-side fix is not landed until
the artifact that ships carries it: rebuild, then confirm the change is in the **deployed jar's
bytecode**, not in the source tree. A constant removed from source while the previously built jar
stayed deployed reads as "fixed" on every grep and ships the defect:

```sh
unzip -oq build/libs/<mod>.jar -d /tmp/jarcheck
javap -p -c /tmp/jarcheck/<pkg>/<Class>.class | grep -c '<0.0d or the literal>'   # 0 = actually gone
```

Two consequences that keep biting: a **proof run made on an older jar does not cover the newer
one**, so rebuilding re-opens every proof leg that touched the changed code (re-run them and cite
the new hash as the record's artifact identity); and any hardcoded value a data file later
overwrites is *dead*, so it must be deleted rather than left as a misleading knob.

**Do not state a data-derived value's range from two samples.** A stat computed at spawn from a
data file (weight class, plan row) varies with the derivation, so the second and third summons can
land outside anything the first two suggested — readings of 132 and 138 do not license
"132–138", and the next spawn can read 168. Record the **knob** (which file, which field, no
rebuild needed) and describe the spread as "at least *low*–*high*, observed", or take a real
sample before quoting a band. A confidently wrong range gets carried into a tuning decision.

**A version range written against the mod's own version number is unsatisfiable when the loader
reports an MC-prefixed version.** Declaring `versionRange = "[3.16,)"` for a mod that publishes
`1.21.1-3.16.4` rejects every file it has: the reported version string sorts below `3.16`, so the
dependency is judged missing and the boot dies at pre-load with
`Mod <x> requires <lib> <range> or above / Currently, <lib> is not installed` — while the jar sits
right there in `mods/`. Declare the range against the **full reported string**, keeping the MC
prefix (`[1.21.1-3.0,)`), and confirm after any dependency bump by booting: a wrong range is a
FATAL pre-load failure that no compile catches.

## 1.21.1 API traps (each cost a compile or a gate run)

- `TamableAnimal` has **no `Tame` NBT key**. `readAdditionalSaveData` derives tame state from the `Owner`
  reference and calls `setTame(false, true)` when it is absent. So `summon … {Tame:1b}` produces an *untamed*
  creature. Test fixtures must use `Owner:[I;a,b,c,d]` (UUID int array).
- Ownership is on `TamableAnimal` (`getOwner()`, `getOwnerUUID()`), not on `LivingEntity`.
- `isFood(ItemStack)` is declared on `Animal`, not `LivingEntity`.
- `EntityArgument.ENTITY_NOT_FOUND` does not exist — use a `SimpleCommandExceptionType` with a translatable message.
- Data attachments: `AttachmentType.builder(Supplier).serialize(Codec<T>).copyOnDeath().build()`, registered through
  `DeferredRegister.create(NeoForgeRegistries.ATTACHMENT_TYPES, MODID)`. Read with `getExistingDataOrNull(type)` when a
  miss must not create a default attachment on every entity; write with `setData(type, value)`.
- **`copyOnDeath()` does not survive the creature's death.** NeoForge applies it on player death-clones and
  `LivingConversionEvent`; a removed mount loses its attachment. Never document it as death-proof.
- **Attribute modifiers: use `addOrReplacePermanentModifier`, not `addOrUpdateTransientModifier`, for any stat the
  entity's own base value depends on.** `LivingEntity.readAdditionalSaveData` clamps `Health` against max health
  *before* an entity-join hook runs, so a transient max-health bonus lets current health above the unbuffed maximum
  be silently truncated on every chunk reload, restart and dimension change. Permanent modifiers are written into the
  entity's attribute data, so the buffed maximum exists at clamp time. The stable modifier id makes re-applying
  idempotent; `removeModifier(id)` first, then replace.
- Tick events are split: `PlayerTickEvent.Pre` / `.Post`.
- **`FinalizeSpawnEvent` never fires for an entity that overrides `finalizeSpawn` without calling `super`.** Dragon
  mods do this (Dragons of Berk's `NightFury` is one), so a variant/trait assignment hung only on that event silently
  skips exactly the creatures you care about. Pair it with an `EntityJoinLevelEvent` fallback and a persistent
  `considered` flag on the attachment so nothing is re-rolled on chunk load — and prove both paths in the gate by
  summoning a creature whose class overrides `finalizeSpawn`.
- Ownable/rideable creatures are **two families**: `TamableAnimal` (wolves, cats, most modded tames) and
  `AbstractHorse` (all vanilla mounts). No vanilla `TamableAnimal` is a player vehicle, so ride-based logic written
  against `TamableAnimal` alone never fires in vanilla. Wrap both behind one helper (`isOwnedBy`, `ownerUUID`).
  In 1.21.1 the horse class is `net.minecraft.world.entity.animal.horse.AbstractHorse`; the `…animal.equine`
  package is 26.x.
- **Never take a package path from a decompile cache.** `~/.gradle/caches/neoformruntime/intermediate_results/`
  holds decompiled sources from every MC version this box has built, so a class found there may belong to 26.x.
  Confirm the package against the version you actually compile (one failed compile is the cheap check), or read the
  1.21.1 sources jar.

## Runtime gate: two boots over RCON (the only proof that counts)

A green `gradlew build` proves compilation, nothing else. Boot a real dedicated server and drive commands over RCON:

1. Install NeoForge server: `java -jar neoforge-<ver>-installer.jar --installServer .`, then run
   `java -Xmx2G @user_jvm_args.txt @libraries/net/neoforged/neoforge/<ver>/win_args.txt nogui`.
2. `server.properties`: `online-mode=false`, `level-type=minecraft:flat`, `enable-rcon=true`, `rcon.port`, `rcon.password`.
3. Assert behaviour, then `save-all flush` + `stop`, **reboot**, and assert state persisted.

Gate-script pitfalls that each produced a false FAIL:

- **Stale log readiness.** Scanning `logs/latest.log` can match the *previous* boot's `Done (…)!` line. Delete
  `latest.log` at boot and scan a per-run captured stdout file instead; then connect RCON with a retry loop
  (the listener comes up after `Done`).
- **Timeout too short.** First-ever world creation took ~240 s. Use 900 s and kill the JVM on timeout so it
  does not leak and hold the port.
- **Fixture pollution.** Entities tagged by a previous run survive the restart and poison baselines (a level-4
  creature read as the level-0 baseline). `kill @e[tag=<fixture>]` before summoning.
- **Assertion strings.** RCON returns only the value (`Value of attribute Max Health … is 8.0`), never the key you
  queried. Assert on the value, and prefer `attribute <target> minecraft:generic.max_health get` for live totals —
  transient modifiers do not appear in `data get entity`.
- Idempotent, server-authoritative fixtures: give fixtures a tag and address them with `@e[tag=…,limit=1]`.
- **Test the load-path regressions, not just the live values.** A bonus proven by `attribute … get` can still be
  destroyed on reload. Set a value only the correct implementation can keep — e.g. `data merge entity @e[tag=f]
  {Health:13.0f}` while max health is 16.0 — then save, restart, and assert `Health` is still `13.0f`. A transient
  modifier clamps it to the unbuffed maximum and the run fails where it should.
- A per-tick XP/credit hook must be proven idempotent: assert the delta between two reads equals one interval's
  worth, not merely that the value increased.
- **A playerless dedicated server does not tick entities.** Spawned mobs stay frozen (a cow summoned at y=-40 never
  fell; `InLove` stayed at its initial value for 60 s), so AI-driven behaviour — breeding, pathing, attacking — cannot
  be exercised headlessly no matter how long the gate waits. Do not fake it with a direct API call: report the wiring
  as `UNPROVEN` next to the evidence that explains why (`evidence/*_probe.txt`), and keep the code path reviewed
  statically until a client or player session exists.
- **An RCON reply can arrive one command late.** Reading one response per send desynchronises as soon as a
  multi-packet or empty reply occurs, and every later assertion then reports the *previous* command's answer — a
  real registration reads as `Can't find element`, an attribute read returns the last dump. Set a short socket
  timeout and **drain until timeout** after each send, taking the last non-empty frame; then re-read one known-value
  command as a control before trusting any assertion built on the stream. The same desync hides behind truncation:
  a long `data get entity … attributes` reply cut by a buffer limit looks like a missing field.
- **`pgrep -f <pattern>` matches the grep that is looking for it.** A self-match on a launcher/process pattern reads
  as "the client is running" when nothing is running, which then makes a player-less gate look like a player
  session. Enumerate real PIDs and match their `/proc/<pid>/cmdline` instead of grepping the process table.
- **Verify *which build* the gate is running, not merely that the port answers.** A port listener proves a process,
  never a jar: compare the staged jar's mtime against the server process start time, and confirm a
  run-specific marker string exists inside the deployed jar. A stale server from an earlier attempt keeps the
  port and happily serves the old build, and the "fix" reads as unproven for a reason unrelated to the change.
  Kill leftover boots — several can coexist while only one holds the port.
- **A protocol bot IS that player session — reach for it before declaring `UNPROVEN`.** `online-mode=false` plus a
  headless client library (mineflayer: `createBot({host, port, username, version, auth:'offline'})`) spawns a real
  player: entities tick, `PlayerEvent`s fire, and the connection delivers genuine clientbound packets you can count.
  This upgrades three whole categories from unprovable to gated — AI behaviour, per-player state, and any effect
  whose proof is "did it reach the client". Keep the bot alive (`difficulty peaceful`, `gamerule doMobSpawning false`) or
  a mob kills it mid-window and the truncated reading looks like a `0`. Note the bot spawns as an **unprivileged
  survival player**, so a permission-gated command needs `op <botname>` over RCON first — and that also means it
  receives the command tree packet an op gets, which is when a bad custom `ArgumentType` finally throws.
- **Counting a clientbound packet is the only proof an effect is emitted.** Boot success, command replies and state
  persistence all pass on a mod that renders nothing, because effect APIs have client-only variants that are empty
  stubs on a dedicated server. When a measured packet count is `0`, fire the equivalent **vanilla** command at the same
  player (`execute at <bot> run particle minecraft:flame ~ ~1 ~ 1 1 1 0.1 50`) as a positive control: if the control
  arrives, the defect is in the mod; if it also fails to arrive, the harness is wrong. Full recipe, the
  `Level.addParticle` no-op trap, and the client/server effect split: `skill_view(name='minecraft-modding',
  file_path='references/server-side-effects.md')`. Working probe: `scripts/player_probe.js`.

Ready-made harness: `templates/rcon_gate.py` (protocol-3 RCON client, per-run log capture, fixture hygiene,
two-boot persistence and reload assertions). Copy it into the mod's `tools/` and edit the assertion block. RCON drives
commands but never becomes a player — pair it with a protocol bot whenever the assertion needs an actor, and count
packets rather than reading chat replies.

A **real rendered client** is the heavier player session, needed only when the proof requires the client to be a
client (a GUI element, a screen the server cannot observe, a client-object-shaped effect). Building the instance,
suppressing first-run onboarding so `--quickPlayMultiplayer` fires, matching the pack's mod set to avoid the channel
handshake rejection, one-client-at-a-time discipline, and the marker-baseline bug that turns a PASS into a FAIL:
`references/headless-client-gates.md`.

Registration and worldgen proofs (position-free registry checks, the bogus-id control, offline
region-file parsing, biome correlation): `references/worldgen-and-registry-proof.md`.

## Credit interactions synchronously, never by inference

Awarding XP/progress for "the player fed the creature" has to be observed **inside the interaction call**. Every
inference fails, and each failure looks reasonable until it is attacked:

- Counting a per-tick XP hook over a window credits a stack that a chest split, a hotbar swap, a drop, or a second
  mob's eat moved — the creature never ate.
- Using "the creature changed state" as a second signal fails twice over: `getAge()` drifts every tick on an adult,
  so the predicate is true regardless, and a modded tameable that spends food on a stat vanilla does not expose gets
  wrongly *rejected*.
- A 1-tick deferred check still races: the player's tick event is not guaranteed to run between the interaction and
  the next packet from that player.

NeoForge 21.1 has **no post-interaction event** (`PlayerInteractEvent` ships only `EntityInteract`,
`EntityInteractSpecific`, `RightClickBlock`, `RightClickItem`, `LeftClickBlock`, `LeftClickEmpty` — all pre). Resolve
at `Entity#interact` RETURN with a mixin, comparing the **snapshot `ItemStack` instance** by identity and own count
(a count of 0 is a real feed of the last item; do not compare item ids, an emptied stack reads `minecraft:air`):

```java
@Mixin(Entity.class)
public abstract class EntityInteractMixin {
    @Inject(method = "interact", at = @At("RETURN"))
    private void mod$afterInteract(Player player, InteractionHand hand,
                                   CallbackInfoReturnable<InteractionResult> cir) {
        FeedHooks.resolveNow(player);   // reads + clears the pending attempt recorded in the pre-event
    }
}
```

Shipping a mixin also means: `[[mixins]] config="<mod_id>.mixins.json"` in `neoforge.mods.toml`, the config at
`src/main/resources/<mod_id>.mixins.json` with `"required": true`, and **no `refmap` key** under official mappings.
Because the config is required, a failed apply crashes the boot — so "server reached `Done` with zero mixin errors"
is the proof the hook is live. Keep item-toss and disconnect handlers as defence in depth, and still mark live
consumption UNPROVEN until a real player click is observed.

## Player state and packet capability traps

- **Player data is not copied on death or End return by default.** Subscribe `PlayerEvent.Clone` and copy your
  stored state explicitly. Its constructor is `(newPlayer, original, wasDeath)` — passing the args the other way
  compiles and silently tests nothing; settle the order with `javap` before trusting a test.
- **Capability-check custom payloads.** `NetworkRegistry.hasChannel` throws an NPE on a connection that has no
  channel at all; guard it and skip the send instead of letting it kill the caller mid-tick.
- **Teleports must respect protection on both ends.** A summon/recall item that only validates the source lets an
  owner pull a creature out of a claim, and one that only validates the destination drops it into someone else's.
  Refuse with a translated reason naming the boundary (`…whistle.protected`) rather than failing silently.
- **Never ship an unregistered custom `ArgumentType`.** Any bespoke argument type in a command tree must be resolvable
  by `ArgumentTypeInfos.byClass`; if it is not, the failure only appears when the server **serialises the command tree
  to a player with permission level > 0** — `ClientboundCommandsPacket.createEntry` throws
  `IllegalArgumentException: Unrecognized argument type`, `placeNewPlayer` aborts, and the client shows the useless
  message **"Invalid player data"**. A non-op survival player never receives that packet, so the bug hides in survival
  and fires in creative or as soon as cheats are enabled. Prefer a vanilla/Brigadier argument (`StringArgumentType.string()`
  keeps the colon in `namespace:path`, which is what a custom id argument is usually reaching for) over registering one;
  if you must register, do it in common setup. Add a boot self-test that walks
  `server.getCommands().getDispatcher().getRoot()`, and for every `ArgumentCommandNode` calls
  `ArgumentTypeInfos.byClass(type)` — the exact call that throws — so the regression fails the gate instead of a player.

## Prove behaviour headlessly with a boot-time self-test harness

Features that need a player (whistles, HUD text, camera) still need *some* proof. Ship a self-test that only runs
when a JVM property is set (`-D<mod_id>.selftest=true`), executes against fixtures it spawns itself, logs one
`selftest <id> PASS|FAIL` line per assertion plus a final `selftest summary PASS n/n`, restores every block it wrote
and releases every chunk ticket it forced. A dedicated-server boot then becomes a real gate for behaviour, not just
for loading — and each review blocker you fix can gain a permanent test instead of a one-off check.

Two harness traps:

- **`-D` passed to Gradle does not reach the forked game JVM.** `./gradlew runServer -D<mod_id>.selftest=true`
  starts a clean server and runs zero tests; the log contains no `selftest` line at all, which reads like a silent
  skip. Export the property where every child JVM inherits it —
  `export JAVA_TOOL_OPTIONS='-D<mod_id>.selftest=true'` — and confirm the run logs `Picked up JAVA_TOOL_OPTIONS`
  before asserting anything about the results.
- **A mod booted alone fails its cross-mod tests, and that is not a regression.** Tag-driven fixtures (a wolf not in
  `#mod:callable`), claim-dependent protections (reporting `kind NONE` with no claim mod) and datapack-dependent
  checks legitimately FAIL in an isolated `runServer`. Name each such failure as isolated-harness context in the report,
  keep the full-pack gate as the authoritative number, and never present the isolated tally as a product verdict.

## Director's Camera (pack-side contract, verified on two packs)

- Its scene loader is a `SimpleJsonResourceReloadListener` bound to the mod-id directory: files must live at
  `data/<namespace>/directorscamera/cutscenes/<name>.json`. Scenes shipped at `data/<ns>/cutscenes/` load **0** and
  every `directorscamera play <id>` then fails against an unregistered id — a silent zero, not an error.
- `screenEffects.color` must be a `#RRGGBB` **string**; an RGB array fails that single scene only, so a partially
  broken set still reports a non-zero count. Validate every scene, not the total.
- The proof line is the boot log: `Loaded N cutscene definitions`. Assert `N` equals the number of authored scenes;
  this is the only evidence that the loader accepted them, and it survives across packs.
- Camera *look* cannot be verified headlessly — authoring positions blind is expected; say so instead of claiming
  the cinematics look right.

## Dragon-mod facts (BoD + DoB + FAUNA)

Species lists, spawn-config shapes, biome stacks, roost internals, part-damage primitives, boss-bar
gaps, and the cross-core rule that keeps the two dragon mods in separate packs:
`references/dragon-mod-facts.md`. Read it before any pack decision that names a species, a spawn
system, or a worldgen choice.

## Companion mods: prove the gap AND the access before writing code

An add-on for a mod you do not own needs two proofs, not one: that the feature is genuinely
missing, and that you can reach the state you must change. Both are answered by reading the jar.

- **Gap already filled → do not build it**, even when the name sounds absent. A "care/feeding"
  companion dies when the target already has a food taxonomy, grooming as a taming act, and hunger
  states. Check the *capability*, not the absence of a keyword.
- **Gap real → build only the missing half**, and never re-register an item the target defines;
  reference it (`"item": "<target>:<item>"`) so the target stays sole owner.
- **A published interface is not a usable extension point.** `public interface X` plus
  `protected final void addModule(X)` compiles cleanly and yields a class nothing instantiates.
  `javap` the container and confirm the attach path is reachable before designing around a seam.
- **Count the write API, not the read API.** A subsystem can expose `occupants()`, `slots()`,
  `freeSlots()` and no public setter for the state you need to gate. Rich reads make integration
  look easy while every real behaviour change is out of reach.
- **No equipment slot means the item is not buildable.** A fixed `SimpleContainer` with a
  hardcoded slot count and no armour slot (under a licence forbidding extension) rules out
  creature gear — reframe to something the *player* wears (Curios attaches slots to players only).
  Do not mixin into the target's menu class to force a slot.
- **An abstract override demanding a value from the target's `final enum` blocks the subclass.**
  A base class with `public abstract SpeciesType getSpeciesType()` over an enum you cannot extend
  leaves only three options: edit the target (forbidden), return a wrong constant (corrupts every
  species lookup and the field guide), or return null (NPEs). Subclass the grandparent chassis
  instead and accept that you lose the target's model path — its models are proprietary assets you
  may not ship, so a custom model becomes a separate art task. Check the abstract surface before
  planning the subclass.

Full procedure, the licence posture for implementing-but-not-modifying, and the retire-or-mixin
decision shape: `references/companion-mod-integration.md`.

**Before scoping a subclass, enumerate the inherited abstract surface from bytecode** —
`scripts/enumerate-surface.py` (a `javap | grep abstract` count undercounts by every inherited
contract and costs a compile round per miss). **Build its attribute supplier from the target's own
public baseline** and override only what differs; a hand-built list crashes one attribute at a
time and never reveals the ones a later phase or a third-party mixin reads. **Register a renderer
for any entity you add** — a registered `EntityType` with no `EntityRenderer` hard-crashes the
client on sight (`EntityRenderer.shouldRender … because "entityrenderer" is null`), and a
placeholder renderer is a separate deliverable from the model. And do not assume `tick()` is
your per-tick hook: a chassis with its own component loop may never dispatch through it, so
re-assert any marker on a **freshly summoned** entity rather than trusting a pass from an earlier
instance. All five procedures, with the crash signatures:
`references/subclassing-a-modded-chassis.md`.

## Multi-mod workspaces and the shell trap

Several companions at once: one Gradle root, `settings.gradle` with `include` +
`project(':m').projectDir = file('mods/m')`, and one `build.gradle` per module that is the same
ModDevGradle block with a different `archivesName` and modId.

A scaffold that generates only `neoforge.mods.toml` builds **green** while producing
metadata-only jars:

```
> Task :hidden-world:compileJava NO-SOURCE
BUILD SUCCESSFUL
```

`compileJava NO-SOURCE` plus a ~4KB jar means the module has no source at all. **A green
multi-mod build says nothing about any individual module** — gate each jar for real classes
(`scripts/verify-jars.py`). Two build-config failures also stop a scaffolded module from
loading even once it has code:

- **`version = "${file.jarVersion}"` expands to nothing** unless the manifest declares it, and
  FML then refuses the mod. Every module needs:

```groovy
tasks.named('jar') {
    manifest {
        attributes('Implementation-Title': archivesName,
                   'Implementation-Version': project.version,
                   'Specification-Title': archivesName)
    }
}
```

  Assert it with `unzip -p <jar> META-INF/MANIFEST.MF | grep Implementation-Version`.
## Prove a registration without needing a world position

`setblock` and `/data get block` need a *loaded chunk*, so a registry check written that way
fails on an ungenerated position and reads exactly like a missing registration. Two
position-free instruments:

- **An id either parses or it does not.** `give @a <ns>:<id> 1` answers `No player was found`
  for a valid id and `Unknown item '<ns>:<id>'` for an invalid one — parsing happens before the
target lookup, so "No player" is a *positive* result. **Always run a deliberately bogus id
alongside**: without that control, "No player was found" is ambiguous between parsed and
not-yet-checked.
- **`setblock <x> <y> <z> <ns>:<id>`** discriminates the same way with `Unknown block type`,
  and additionally proves the block is placeable wherever the chunk is loaded.

`/place feature <ns>:<feature> x y z` proves a feature's config parses but needs both a loaded
chunk and replaceable material — `fill` a solid stone pocket first, and remember `in_square`
scatters the result up to 8 blocks, so a small scan box reports zero on a feature that worked.
`forceload` **marks** chunks without generating them; only a player visit, pregen or spawn-area
generation actually creates terrain.

For natural-generation claims, do not trust `/place` (a command made that ore) and do not scan
block-by-block over RCON (a 3D sample is tens of thousands of round-trips). Parse the region
files offline instead — exact counts, zero commands, and biome correlation in the same pass:
`references/worldgen-and-registry-proof.md`.

## Build it without mixins when you can

For an add-on to an All-Rights-Reserved dragon mod, prefer NeoForge events + attachments + vanilla attributes over
mixins: `FinalizeSpawnEvent` (variant assignment), `Attributes.SCALE`, child-spawn event (breeding inheritance),
biome modifiers (spawns), `TamableAnimal` interop. The jar then stays standalone, publishable, and survives upstream
updates. Publishable-only art is a standing owner rule: never ship palette-shifted or traced third-party textures.
