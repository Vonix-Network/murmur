# Version Pin Templates

`applies_to`: Java Edition Minecraft version/loader/modpack matrices.
`source_fetched_utc`: 2026-08-07T02:28:44Z
`primary_sources`: `source-index.md`; exact target loader and platform metadata.

Use as a compact matrix template. Values are placeholders, never defaults.

```yaml
minecraft: <exact patch>
loader: <forge|neoforge|fabric|vanilla>
loader_version: <exact version>
java: <major>
gradle: <wrapper version>
side: <server|client|both>
environment: <staging|production>
mods:
  - id: <id>
    version: <exact version>
    source: <Modrinth|CurseForge|owned repo|other allowlisted source>
    file_id: <exact platform file/version id or none>
    sha512: <record outside chat; never invent>
```

## Rules

- Do not resolve `latest`, ranges, or unpinned transitive versions for a release candidate.
- Verify Java from the target loader/Minecraft documentation; host Java is not evidence.
- A mod filename is not a compatibility proof. Check metadata, side, dependencies, and exact file identity.
- For Architectury, declare every advertised `(Minecraft, loader, Java)` cell and build/boot each one.
- Keep client-only jars out of the dedicated-server set unless the loader explicitly documents safe server presence.
- Record source-fetched time for volatile matrices. Unknown cells remain `UNKNOWN`, not supported.
