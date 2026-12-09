# VSU feature pattern: soft-dep reflection bridge to a third-party mod

When adding a Vonix Server Utilities feature that needs to read/display/operate-on data owned by a third-party mod (Sophisticated Backpacks, LuckPerms, Curios, Tom's Storage, etc.) and the goal is **a new VSU feature**, not **fixing a bug in the third-party mod**, the right shape is a soft-dep reflection bridge under VSU — NOT a Mixin coremod into `vonix-mod-hotfixes`.

Per WeedMeister 2026-06-25: "Vonix Hotfixes mod was never meant to exist." Mixin coremod hotfixes were a one-off out of pure necessity for a critical bug in SophisticatedCore. New features go in VSU. The decision tree:

| Goal                                                                   | Home                                                      |
|------------------------------------------------------------------------|-----------------------------------------------------------|
| New admin/utility command, viewer, or operator that consumes 3rd-party data | **VSU `Vonix-Server-Utilities-Architechtury` — this pattern** |
| A bug in 3rd-party mod, mod is permissively licensed                   | Source fork (`forge-mod-maintenance-fork` skill)          |
| A bug in 3rd-party mod, mod is ARR                                     | Upstream PR; if that won't land in time AND we already accepted living with the existing hotfixes mod, consider Mixin into `vonix-mod-hotfixes` (avoid creating any NEW hotfixes-mod-shaped infra) |

## The pattern (mirrors VSU's existing `LuckPermsBridge`)

A single helper class under `common/src/main/java/network/vonix/serverutilities/<domain>/<Mod>Bridge.java` that:

1. **Probes for the third-party class at first call**, caches `Boolean` availability for the run, logs an INFO line if found and nothing if absent.
2. **Returns `Optional<...>` from every accessor.** Empty if the bridge isn't available or any reflective call throws. Never propagates an `NoClassDefFoundError` to callers.
3. **WARNs once and then goes quiet** on reflective failures inside an `AtomicBoolean` gate, so a broken bridge can't spam the log.
4. **Holds no compile-time imports of the target mod.** Class name is a string FQN, methods looked up via `Class.forName` + `getMethod`. `compileOnly` is NOT used — that would be fine on a JAR build, but the whole point is making this work uniformly across every per-MC-version template without a libs/ directory per template.
5. **All work happens on the server thread.** Caller's responsibility, doc it on the class.
6. **Is consumed by a command in `UtilityCommands.java`** under the existing feature-gate pattern (`FeatureGate.requires("utility", s -> s.hasPermission(2))`).

## Worked examples in tree

- `donation_ranks/LuckPermsBridge.java` — the canonical example. Soft-dep on LuckPerms; if absent, all donation-rank automation no-ops, VSU runs fine.
- `inventory/SbpBackpackBridge.java` (added 1.3.0, 2026-06-25) — soft-dep on Sophisticated Backpacks. Reads the `contentsUuid` NBT tag from an item, then reflectively calls `BackpackStorage.get().getOrCreateBackpackContents(uuid)` to get the world-saved-data CompoundTag. Consumed by `/backsee` to open SBP backpacks in addition to vanilla NBT containers.
- `inventory/AccessoryHelper` (already platform-split via Architectury `@ExpectPlatform`) — Curios on Forge, Trinkets on Fabric. Different shape from the reflection bridge because Curios is a HARD dep on the Forge side; but the SAME soft-dep posture applies on the Fabric side.

## Architectury template port mechanics

VSU's monorepo has 4 per-MC-version templates: 1.18.2 / 1.19.2 / 1.20.1 / 1.21.1-NeoForge. Adding a feature means writing it ONCE in the 1.18.2 template's `common/` package, then porting to the other three. The bridge file itself is usually **byte-identical** across 1.18.2 / 1.19.2 / 1.20.1 because reflection + raw NBT have no MC-API drift.

Per-version adjustments to expect:

| Template | API drift you WILL hit                                                                                      |
|----------|-------------------------------------------------------------------------------------------------------------|
| 1.19.2   | `new TextComponent(...)` → `Component.literal(...)`. `player.sendMessage(X, NIL_UUID)` → `player.sendSystemMessage(X)`. |
| 1.20.1   | Same as 1.19.2, PLUS `ctx.getSource().sendSuccess(...)` takes a `Supplier<Component>` instead of `Component`. |
| 1.21.1   | Major: `ItemStack.getTag()` is gone. Read item NBT via `stack.get(DataComponents.CUSTOM_DATA)` → `CustomData.copyTag()`. `ItemStack.of(tag)` is gone — use `ItemStack.parse(registryAccess(), tag)`. `stack.save(tag)` is gone — use `stack.save(registryAccess(), tag)`. Uses Java 21, not 17. |

The bridge's BackpackStorage reflection FQN does NOT change across MC versions historically — but if the third-party mod renamed it on a new major, the bridge fails closed (logs WARN-once) and the consuming command falls through gracefully. That's the whole point of the pattern.

## Parallel-subagent fan-out (when porting to all 4 templates)

After the 1.18.2 reference compiles clean, dispatch the 1.19.2 / 1.20.1 / 1.21.1 ports as 3 parallel `delegate_task` packets with `toolsets=['terminal','file','coding']`. Stage the canonical files at `.workflow/ultracode/<run-id>/packets/` and reference them by absolute path in each subagent's brief. Each subagent gets exclusive ownership of one template directory and runs its own `:forge:compileJava` (or `:neoforge:compileJava` for 1.21.1) for verification.

This sits cleanly within the `ultracode` + `parallel-subagent-fan-out-under-compat-contract` patterns. The COMPAT contract per packet is: "produce a structurally-equivalent file to the 1.18.2 reference, with only the documented per-version API-drift hunks differing."

Parent does the independent re-compile across all 4 templates after fan-out — never trust subagent self-reports for the go/no-go on a release-track build.

## Diagnostic-tool-first when the symptom is unclear

If the user reports a player-visible bug ("backpacks disappearing", "items vanishing", "X is broken") and there's no crash report, no log signature, no smoking gun — the right first move is often **building an admin viewer to inspect live state**, not chasing diagnosis hypotheses.

Worked example, 2026-06-25: spent three rounds proposing diagnostic theories for "backpacks disappearing on Isle of Berk" (rollback / griefing / dedup-strips-UUID), all wrong. Operator pivoted with "what I wanted was a backpacksee command like invsee." Should have offered an admin viewer up front as the first concrete deliverable, then used it to harvest evidence for the actual diagnosis.

The signal that you're in this mode: the user shoots down each theory faster than you can verify it, with no new evidence to redirect you. That's "stop guessing, give me a tool."

## Standing reminders

- Memory: vonix-mod-hotfixes "was never meant to exist." Don't propose Mixin coremod patches there as a primary solution path.
- Standing project rules apply: Keep-a-Changelog `CHANGELOG.md` + strict SemVer. New backwards-compatible feature = MINOR bump. Bump `mod_version` in ALL 4 templates' `gradle.properties` in the same commit. Tag like `v1.3.0`.
- Per the `architectury-release-matrix` reference under `forge-mod-maintenance-fork`: GitHub release attaches per-template JARs from each `./gradlew build`, single release at the monorepo level, with the per-cell jar table in the release notes.
- Don't commit/push/tag/release without explicit operator sign-off, even when everything compiles clean.
