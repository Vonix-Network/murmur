# Forge 1.18.2 client mapping-domain closure

Use this reference when an exact packaged Forge 1.18.2 client gate fails during Mixin application.

## Required identity

Record all of the following before interpreting a failure:

- launch target (`forgeclientuserdev` versus production `forgeclient`);
- naming domain (`mcp`/official versus `srg`);
- effective Minecraft and Forge JAR paths;
- `-DlibraryDirectory` and required client/extra/Forge-client inputs;
- `Got mod coordinates` and `Found valid mod file` lines;
- exact candidate JAR path, byte count, and SHA-256;
- first fatal Mixin/linkage exception.

## Known distinction

ForgeGradle `runClient` can inject `build/classes/java/main` and `build/resources/main` even when source sets are empty. A JAR copied into `run/mods` is not packaged-only proof while those coordinates remain. Preserve the source roots absent or use a disposable launch configuration that demonstrably omits them.

Official-mapped userdev classes expose names such as `reloadState`; production/SRG classes expose names such as `f_168552_`. A third-party refmap expecting SRG names can therefore fail in an official-mapped client without implicating the companion candidate.

## SRG replay contract

A real production replay requires the complete client-side bundle: production/SRG client artifact, client-extra artifact, Forge client artifact, complete Forge library directory, launch arguments, and exact dependency/mod stack. A server-only SRG JAR or copied official client archive is incomplete evidence and produces class-not-found noise rather than a candidate verdict.

## Fail-closed rule

Do not patch, bypass, downgrade, set `remap=false`, or otherwise weaken a third-party dependency mixin merely to make the harness boot. If the external dependency/runtime bundle is incomplete or mismatched, classify the client gate as `BLOCKED`, preserve the raw logs, and keep the companion candidate unchanged. A dedicated-server pass does not close a client visual/model/texture/animation gate.

The disposable harness must not mutate the source runtime. Any changed harness or evidence packet is separate from the companion candidate and must not reuse prior acceptance evidence without a fresh identity check.
