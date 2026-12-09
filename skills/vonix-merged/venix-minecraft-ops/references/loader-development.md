# Loader Development and Runtime

`applies_to`: Forge, NeoForge, and Fabric Java Edition development; exact APIs are versioned.
`source_fetched_utc`: 2026-08-07T02:28:44Z
`primary_sources`: https://docs.minecraftforge.net/en/latest/gettingstarted/ ; https://docs.neoforged.net/docs/gettingstarted/ ; https://docs.fabricmc.net/develop/

## Intake

Pin MC patch, loader/version, Java, mappings, side, MDK/template, Gradle wrapper, mod ID, dependencies, and advertised runtime cells. Current docs are authoritative for plugin coordinates, metadata schema, Java, and task names; snippets here are routing guidance only.

## Forge

Expect Forge-specific MDK/ForgeGradle, `mods.toml`, lifecycle/events/registries, sides, resources, networking, datagen, and dedicated-server testing. Do not transplant NeoForge or Fabric metadata/API assumptions.

## NeoForge

Expect NeoForge-specific MDK/mod tooling, `neoforge.mods.toml` or current documented equivalent, current lifecycle/events/registries, and the documented Java line. Forge 1.20.1 artifacts are not binary-compatible drop-ins for NeoForge 1.21.x.

## Fabric

Use Fabric Loader/API/Loom documentation for `fabric.mod.json`, entrypoints, environment separation, mixins, mappings, datagen, networking, and tests. A Fabric build does not prove a NeoForge/Forge build.

## Proof

Compile is build evidence only. A server candidate needs clean dedicated-server boot proof; client code/networking needs client/server parity. Delegate detailed implementation gates to `developer-mdk-scaffold-checklist`, `developer-build-delivery-baseline`, and `minecraft-version-compatibility`.
