# NeoForge port verifier probes

Use this session-specific checklist with `candidate-acceptance-verification` for Minecraft/NeoForge port candidates.

## Read-only probe sequence

1. Record the exact candidate root and claimed primary-artifact size/hash.
2. Read the active Gradle build and identify the source sets actually compiled. Inventory excluded or stale trees (`common/`, `neoforge/`, `src/ported`, `src/port-pending`) separately; do not count them as active functionality.
3. Enumerate active Java implementations. Map each non-`package-info.java` source to a top-level `.class` in the primary jar. Report inner classes separately and check unexpected classes.
4. Inspect `META-INF/neoforge.mods.toml`, manifest, every mixin JSON, entrypoint annotations/classes, and the primary artifact only. Validate mixin declarations against packaged classes in both directions.
5. Scan active sources and artifact bytecode for residual Architectury references, minimal/bootstrap entrypoints, placeholder scaffolding, and forbidden excluded-source behavior. Distinguish legitimate comments/config placeholders from executable stubs.
6. For every runtime dependency referenced by application code, inspect the outer jar and nested JarInJar archives. Validate `META-INF/jarjar/metadata.json` paths and inspect nested contents; a Gradle declaration alone is not packaging proof.
7. Rerun the named gate independently with `clean` and preferably `--rerun-tasks`. If the wrapper is incomplete, use the documented pinned Gradle executable and explicitly record the deviation. Compare fresh artifact hash/size with the claimed candidate.
8. Report build/artifact evidence separately from unavailable dedicated-server startup, event-bus, database, optional-mod, and external-service evidence.

## Lessons from the 26.1.2.93 lane

- A source-to-artifact count can be correct while a runtime dependency is absent. VSU compiled `org.sqlite.JDBC` references but its primary jar had no SQLite classes, nested jar, or JarInJar metadata.
- A valid JarInJar set proves dependency packaging, not mod functionality. Viscord's 11 nested jars and exact 33/33 functional class mapping were separate gates.
- A clean rebuild can expose candidate identity drift. VSU rebuilt successfully but produced 247,665 bytes and a different SHA-256 than the claimed 247,810-byte artifact; this is a blocker until explained.
- `package-info.java` should not be treated as an implementation-class mapping failure.
- An ordinary adapter class whose name ends in `Mixin` is not necessarily a registered Mixin; verify its annotation and JSON declaration before calling it a missing or active mixin.
- Empty mixin configs are not automatically defects, but they cannot be used as evidence of a functional port.

## Verdict boundary

Use exactly one disposition per candidate: `ACCEPT`, `REJECT`, or `ESCALATE`. A green compile does not establish runtime startup. Do not edit, deploy, publish, push, or use credentials during this verifier route.
