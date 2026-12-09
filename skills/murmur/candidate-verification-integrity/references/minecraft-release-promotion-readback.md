# Minecraft release promotion read-back

Use this reference for exact Minecraft companion JAR publication after candidate verification.

## Proven sequence

1. Inspect the repository release list before deciding what “latest” means. Record the newest stable tag separately from prereleases and drafts. Compare compatibility lanes: a higher-version prerelease validated against an older upstream dependency is not automatically the current validated lane for a newer dependency.
2. Freeze a final candidate only after the last source and documentation correction. Record source commit, base commit, candidate-pin SHA-256, final artifact path/size/SHA-256, and exact runtime dependency hashes.
3. Rebuild from the frozen root. Gradle/JAR output can change bytes across rebuilds even when source is unchanged, so hash the post-build JAR and copy that exact byte stream into the disposable runtime. Verify source artifact and runtime copy match before boot.
4. Inspect the JAR independently: ZIP integrity, embedded version, `mods.toml` ranges, required/optional dependencies, manifest continuation fields, mixin configs/classes/refmap, and absence of bundled upstream/dependency classes. Reconcile README and changelog compatibility claims against packaged metadata.
5. Launch the exact packaged JAR in an isolated runtime with only the pinned dependencies. Require dependency/version discovery, constructor load, intended mixin application, dedicated-server `Done`, clean stop, world save, and zero candidate-specific injection/linkage failures. Preserve unrelated Forge/upstream warnings as residuals, not as candidate success.
6. Dispatch a fresh independent read-only verifier after every successor pin. A documentation correction is material: it invalidates the predecessor verdict even if the JAR bytes are unchanged.
7. After Hermes acceptance and explicit owner publication authority, push the exact tag target, create the GitHub release with the pinned JAR and notes, then read back the release API and download the asset. Verify tag target commit, draft/prerelease flags, asset name/size/digest, release-note body, and downloaded JAR SHA-256. Record publication separately from acceptance.
8. Before owner delivery, re-read the current candidate pin and Hermes acceptance record and reconcile the required verifier route with the actual verifier banner/transcript. A stale, superseded, or route-mismatched acceptance blocks attachment even when the JAR bytes and hash are unchanged; issue a metadata-only successor and obtain a fresh named-route verdict. Report non-effects explicitly: CurseForge upload, server deployment/restart, production activation, client/multiplayer/soak/performance validation remain separate unless separately authorized and evidenced.

## Read-back matrix

| Boundary | Required evidence |
|---|---|
| Candidate | pin digest, source/base commits, clean or classified status |
| Artifact | final JAR size/hash, ZIP/metadata/content checks |
| Runtime | exact runtime-copy hash, dependency versions, mixin lines, `Done`, clean save/stop |
| Verifier | fresh structured verdict, exact model/provider, candidate match, effects withheld |
| Git tag | remote tag object and peeled commit target |
| Release | API state, release notes, asset digest/size/name |
| Owner delivery | current pin/acceptance read-back, verifier-route match, downloaded/read-back JAR hash, and explicit CurseForge non-effect |

A CLI success sentence, release URL, or stable-looking semver is not sufficient without the corresponding read-back evidence.
