# VSU cross-cell feature gates

Use this reference when a VSU change spans multiple Minecraft versions or loaders and the feature has a mapped API, persistence, command, or loader-hook boundary.

## Candidate matrix

Record one row per maintained cell before implementation:

```text
cell | loader | Java | Gradle | source root | production JAR | runtime root | artifact sha256
```

Use the checked-in wrapper where possible. Run Gradle cells serially when they share a checkout or build cache:

```bash
JAVA_HOME=/path/to/jdk PATH="$JAVA_HOME/bin:$PATH" ./gradlew build --no-daemon
sha256sum <exact-production-jar>
unzip -tq <exact-production-jar>
jar tf <exact-production-jar> | <bounded-entry-check>
```

Do not accept a nearby patch version, a development/classifier JAR, or a stale artifact merely because the filename looks right.

## Mapped API decision procedure

1. Search source and the exact mapped Minecraft artifact for the requested symbol.
2. Inspect the declaration and implementation with `javap -p` / `javap -p -c`.
3. Inspect the produced production JAR with `javap` and confirm the call is remapped to the lane's runtime name.
4. If the old property/setter is absent, replace it with the current mapped state mechanism and document the compatibility difference.

For example, a direct call such as `server.setPvpAllowed(true)` is remapped by the compiler; `getMethod("setPvpAllowed")` is not. A removed `server.properties` key must not be treated as functional merely because a text file accepts the key. For a gamerule replacement, boot with the legacy property explicitly false and read the actual persisted world/rule data back after clean shutdown.

## Older-loader hook procedure

When a platform event exists only in newer API versions:

- Use the oldest lane's native callback or a Mixin against the exact mapped method signature.
- Add the Mixin to the correct server-side config and set the injector requirement so a target mismatch fails loudly.
- Verify the refmap, target descriptor, callback return type, and packaged class. `javap` on the final JAR is required; source presence is not.
- Search all cells for the old callback and new hook to prove the feature is installed exactly once per loader.

## Evidence tiers

Report each property as one of:

- `SOURCE_PRESENT`: definition exists at a source path.
- `WIRED`: production registration/lifecycle path reaches it.
- `PACKAGED`: exact production JAR contains the class/resource and mapped call.
- `RUNTIME`: disposable exact-lane boot reaches the relevant lifecycle and reads back state.
- `ACTOR`: a real disposable player/client/tenant fixture exercises the user-visible behavior.

Do not promote `RUNTIME` to `ACTOR`. A command registration line does not prove a player-only command works, and a persisted gamerule does not prove two players can damage each other under the new gate.

## Candidate closure

After the final repair:

```bash
git diff --check
# enumerate tracked changes plus untracked feature files
sha256sum <candidate-manifest>
sha256sum <every-selected-production-jar>
```

Freeze the manifest and exact artifact hashes, then run one independent read-only verifier against those bytes. If source, packaging, runtime configuration, or the manifest changes, issue a successor and rerun affected gates. Keep commit, push, deployment, publication, and live-server mutation outside acceptance unless separately authorized.
