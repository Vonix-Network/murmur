# Mod-update candidate audit checklist

Use for candidate-only Minecraft/NeoForge mod updates and compatibility repairs.

## Provenance pinning

1. Record the exact upstream project/version IDs, loader and game-version claims, publish timestamp, filename, remote size, and upstream SHA-1/SHA-512 when available.
2. Download into a disjoint candidate root and compute a local SHA-256 (plus any upstream digest comparison possible).
3. Preserve the original artifact and record its hash before considering removal or replacement.
4. If external metadata lookup is unavailable, mark provenance unresolved rather than inventing a source.

## Archive/manifest inspection

Inspect the JAR directly with `zipinfo`/`unzip -l` or an equivalent script. Check:

- `META-INF/neoforge.mods.toml` mod ID, declared version, Minecraft range, NeoForge range, side, dependencies;
- all referenced mixin configs and their package namespaces;
- every declared access-transformer path against actual archive entries;
- `META-INF/MANIFEST.MF` for stale or invalid loader metadata;
- jar-in-jar dependencies and embedded version metadata.

A manifest that references a missing `META-INF/neoforge.accesstransformer.cfg` is a real artifact defect even when a generic `META-INF/accesstransformer.cfg` is present. Record it as blocked until an upstream fix or separately authorized candidate repair is tested.

## Mixin/package repair

Treat an actual crash report as authoritative over candidate prose or a prior success note. For `IllegalClassLoadError` naming a mod entry point inside a Mixin-owned package:

- keep the mixin classes under the configured Mixin package;
- move the `@Mod` entry point to a distinct package outside that namespace;
- ensure the source path matches the new package declaration;
- rebuild and inspect the packaged class list and mixin JSON;
- rerun a disposable server gate before discussing acceptance.

Do not conclude that a successful source-directory `runServer` proves the packaged artifact. ModDev can inject `InDevFolderLocator` entries for build classes/resources. Run a separate packaged-JAR gate with the rebuilt artifact in `mods/`, and verify logs show `jar(mods/<exact-artifact>)` rather than only a composite source folder.

## Gate separation

Record separately:

- build success and artifact hash;
- JAR metadata/resource/class checks;
- source-directory disposable boot;
- packaged-JAR disposable boot;
- server `Done` readiness and clean shutdown;
- e4mc relay/handshake initialization;
- unchanged client login, relogin, command tree, and permission-path behavior;
- independent read-only verification.

A timeout after the server reaches `Done` can be recorded as server-ready evidence, but not as a clean-shutdown pass. Missing client or packaged gates remain `blocked`.

## Removal versus patch

Evaluate removal and patch as separate candidates. Removal may eliminate a compatibility surface but also removes user-visible functionality and still requires backup, staged boot, fresh boot, client-path, and independent-verifier gates. Prefer a patch candidate only when preserving the feature matters and its artifact/runtime/client gates are explicit; never treat a successful build or partial boot as acceptance. No candidate report authorizes deployment, restart, publication, or owner-facing announcement.
