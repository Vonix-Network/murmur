# Minecraft Plugin Ecosystem And Runtime Matrix

Use this reference before writing plugin code when the target server/proxy API is unclear, when supporting Paper + Folia, or when porting between Bukkit-style plugins, Sponge, and proxy plugins.

## Routing Matrix

| Target | What it is | Main metadata | Build/API notes | Key warning |
|---|---|---|---|---|
| Bukkit/CraftBukkit | Base historical server plugin API | `plugin.yml` | Compile against Bukkit/Spigot/Paper API depending on compatibility goal | Smallest common API; many modern Paper APIs unavailable. |
| Spigot | Bukkit-derived server ecosystem | `plugin.yml` | Spigot API, legacy NMS often obfuscated/versioned | Do not use Paper-only APIs if Spigot compatibility is required. |
| Paper | Modern default server plugin target | `plugin.yml` or Paper plugin metadata when needed | `paper-api` for normal plugins; `paperweight-userdev` for internals/NMS | paperweight is the supported internals route; target-version remap rules matter. |
| Purpur | Paper fork with extra config/features | `plugin.yml`/Paper metadata | Paper plugins generally work; Purpur features are opt-in via `purpur.yml` | Treat Purpur-only APIs/options as optional and guard them. |
| Folia | Region-threaded Paper fork | `plugin.yml`/`paper-plugin.yml` plus `folia-supported: true` | Use Paper/Folia schedulers: global, region, entity, async | The flag is not enough; scheduler/thread ownership must be designed. |
| Sponge | Separate plugin API/runtime | `META-INF/sponge_plugins.json` + `@Plugin` | SpongeGradle/SpongeAPI; API 8+ metadata differs from API 7 | Not Bukkit/Paper. Do not use `JavaPlugin`, `plugin.yml`, or Bukkit events. |
| Velocity | Modern proxy plugin API | `@Plugin`/generated plugin metadata | Velocity API, dependency injection, proxy events/commands | No Bukkit world/entity/inventory API; proxy lifecycle only. |
| BungeeCord/Waterfall | Legacy proxy plugin API | `bungee.yml` | Bungee API | Legacy proxy target; do not mix with Bukkit plugin metadata. |

## Paper/Purpur Defaults

Default to Paper for new server plugins unless the user explicitly requires Spigot/Bukkit compatibility. Paper docs establish:

- `plugin.yml` lives under project resources and declares `name`, `version`, `main`, `api-version`, commands, permissions, dependencies, and optional libraries.
- Missing `api-version` loads the plugin as legacy and emits a warning.
- `depend` means required load-before dependency; `softdepend` means optional integration; `loadbefore` and `provides` affect dependency resolution.
- Paper `libraries` can load Maven Central libraries at runtime, but shading/relocation is still safer for many standalone libraries and broad server compatibility.

When supporting Purpur, assume Paper compatibility first and add Purpur-specific behavior only behind config/reflection/API guards.

## Paper Internals And Mappings

For pure API plugins, depend on `paper-api` and avoid NMS. If internals are required:

- Use `paperweight-userdev`; Paper documents it as the supported way to access server internals.
- Do not redistribute patched server jars.
- For old targets, reobfuscation/remapping may be needed; for newer targets, Paper moved toward Mojang-mapped runtime and old obfuscated-plugin assumptions change.
- Reflection does not get automatically remapped; use a reflection remapper or avoid reflection into internals.

## Folia Support Checklist

Folia support requires code changes, not only metadata.

- Add `folia-supported: true` only after the code is actually safe.
- Replace Bukkit main-thread scheduler assumptions with the right scheduler:
  - global scheduler for global/non-region tasks
  - region scheduler for location-bound block/world operations
  - entity scheduler for operations on a specific entity/player
  - async scheduler for external I/O/heavy work
- Never mutate world/entities/inventories/scoreboards from arbitrary async threads.
- Test on Paper and Folia separately when claiming support.

## Sponge Plugin Notes

SpongeAPI is separate from Bukkit/Paper. Sponge API 8+ expects plugin metadata in `META-INF/sponge_plugins.json`; the main class uses `@Plugin(id = "...")`. SpongeGradle can generate metadata. API 7-era plugins used more annotation metadata, so identify target Sponge API before porting.

Route Sponge tasks as their own adapter, especially for lifecycle, events, commands, services, permissions, text/adventure, data API, and scheduler/database usage.

## Proxy Plugin Notes

Velocity/Bungee plugins run in a proxy, not a Minecraft world server. They can handle login, routing, proxy commands, messaging, permissions integrations, and server transfer logic, but cannot directly manipulate blocks/entities/inventories in backend servers without a plugin-message protocol or paired backend plugin.

## Porting Checklist

- [ ] Identify exact runtime: Paper/Spigot/Purpur/Folia/Sponge/Velocity/Bungee and Minecraft version.
- [ ] Identify metadata file and ensure it matches the runtime.
- [ ] Check whether compatibility goal is broad API-only or target-specific internals.
- [ ] Keep commands, permissions, dependency declarations, config defaults, and listener registration in sync.
- [ ] If Folia is in scope, audit every scheduler and mutable server-object access.
- [ ] If Sponge/proxy is in scope, create a separate adapter rather than copy-pasting Bukkit code.
- [ ] Build the plugin and boot it on the exact target server/proxy; grep logs for load, metadata, dependency, remap, and scheduler errors.
