# Packaged-artifact and user-path gates

Use this matrix for NeoForge/ModDevGradle, plugin, and loader candidates where a defect appears only after a client or user connects.

## Gate matrix

| Gate | Evidence required | What it does not prove |
|---|---|---|
| Source-set boot | Fresh run log, exact target versions, effective `build/classes`/`build/resources` roots, readiness line | The packaged JAR is being used; the user path works |
| Packaged-artifact boot | Fresh isolated run using the exact primary JAR, artifact hash bound to the run, mod discovery/init in the target loader | Login, handshake, command-tree delivery, feature execution |
| User-path acceptance | Unchanged representative client/user completes login/relogin or the exact failing operation; fresh server and client evidence | Broad fleet stability beyond the exercised path |

## Required stop conditions

- Do not accept `Done (`, process liveness, relay/domain assignment, or mod discovery as login evidence.
- Do not infer command execution from command registration.
- Do not treat a copied JAR in `mods/` as packaged-artifact evidence if the development launcher still loads exploded source roots or skips the JAR due to loader metadata.
- If no compatible unchanged client is available, return `ESCALATE` and preserve the gate as unavailable. Do not deploy a login-triggered repair on boot evidence alone.

## Reproducible verification sequence

1. Freeze and hash the candidate, including all new/untracked files and the primary artifact.
2. Run a clean source-set boot and record the effective classloader roots.
3. Stop the disposable runtime cleanly.
4. Run an isolated disposable server with only the pinned packaged artifact and its exact dependencies; confirm the artifact is discovered by the loader.
5. Exercise the unchanged client/user path that previously failed, preferably login, relogin, and command-tree delivery.
6. Re-read fresh logs after the path exercise. Search for both the original failure signature and loader/mixin/linkage regressions.
7. Return `ACCEPT` only when every required gate passes. Otherwise return `REJECT` for a candidate defect or `ESCALATE` for unavailable external evidence.

## Minecraft-specific note

For a login-triggered NeoForge defect, `Done (` plus successful e4mc relay setup is only a boot/transport partial pass. The decisive evidence is an unchanged BMC client completing login and remaining connected through command-tree delivery; repeat relogin if the original failure occurred during first join. The patched server and client must remain pinned to the same MC/loader/modpack contract.
