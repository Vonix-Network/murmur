# Multiloader and Architectury

`applies_to`: Architectury/Loom projects; verify exact template and MC/loader line.
`source_fetched_utc`: 2026-08-07T02:28:44Z
`primary_sources`: https://docs.architectury.dev/loom/introduction ; https://github.com/architectury/architectury-templates

## Shape

Keep common logic free of loader APIs. Platform modules own entrypoints, metadata, mappings, lifecycle differences, networking glue, and justified mixin/access rules. Pin MC, each loader, Java, mappings, Architectury API/plugin/Loom, Gradle wrapper, dependencies, and `enabled_platforms` together.

## Matrix

Declare every advertised `(MC patch, loader, Java, side)` cell. Build and boot every cell; “common compiles” or Fabric-only green is not a multiloader release. Verify metadata (`fabric.mod.json`, Forge/NeoForge metadata), dependency presence, unique artifact names, and one shared feature on each loader.

## Divergence

Accepted loader deltas must be recorded. Missing platform implementation, common imports of loader APIs, unproven mixin parity, mapping drift, and snapshot toolchain pins fail closed. Load `architectury-multiloader-gate` for the detailed gate.
