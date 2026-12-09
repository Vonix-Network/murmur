# Forge declared range vs compile pin

Use when FML rejects a companion with:

```text
Mod <id> requires forge X or above, and below Y
```

That message is the packaged `META-INF/mods.toml` `versionRange`, not the Gradle compile pin.

| File | Role |
|---|---|
| `gradle.properties` `forgeVersion=` / `build.gradle` `minecraft "net.minecraftforge:forge:MC-${forgeVersion}"` | Compile/MDK pin only |
| Packaged `META-INF/mods.toml` `[[dependencies.*]] modId="forge" versionRange=` | Runtime accept range FML enforces |

IF the owner says the pin is “in Gradle,” THEN still unzip-read the packaged `mods.toml` first. Changing `forgeVersion` does not let a newer live Forge load the jar.

## Fast metadata unblock

1. Read live loader identity from crash/`latest.log` (`--fml.forgeVersion`) or `run.sh` (`@libraries/.../MC-40.x.y/unix_args.txt`).
2. Confirm the reject is an FML dependency range, not `MixinApplyError` / missing class.
3. Widen only the declared Forge `versionRange` to the intended patch band. Example that accepts live `40.3.12` while keeping compile pin `40.3.0`:

```toml
versionRange="[40.3.0,40.4.0)"
```

4. Cut a new candidate version. Do not overwrite an already-published jar identity.
5. Rebuild, then unzip-read the packaged `mods.toml` and assert the new range and version.
6. Deploy that exact hash. `MATCH_VERSION` companions need the same jar on every joining client.

MUST NOT retarget the compile pin just to “support more versions” unless bytecode actually needs a newer Forge API.

MUST NOT treat a metadata-range rebuild as mixin/runtime acceptance or a performance claim.

Closed 2026-08-14 on Isle of Berk (`a0b7f085`): live Forge `40.3.12` rejected `0.3.1-rc.1` (`[40.3.0,40.3.1)`). `0.3.1-rc.2` declared `[40.3.0,40.4.0)`, compile pin stayed `40.3.0`, boot reached `Done (3.079s)`.
