# Version-pinned companion guard identity

Use when a crash stack names a third-party mod and a source-controlled guard for that same mechanism already exists locally, and the owner asks whether a fix exists / needs a release.

The failure mode this prevents: answering from source presence. A guard can be authored, committed, changelog-documented, and *still* be neither deployed nor valid for the live upstream version. Three independent identities must be resolved read-only before answering.

## 1. Deployed artifact identity

- Read the live `/mods` inventory and pin the exact deployed companion filename and byte size.
- Compare the deployed minor against the local source version. A local tree at `1.1.2` with a full adapter mixin while the fleet runs `1.0.1` means the fleet has only the *earlier* guard family — typically an unrelated mechanism (e.g. a worldgen `isWaterBelow()` guard) with none of the new adapter.
- Never describe an unshipped local guard as a fleet fix. The honest phrasing is "the deployed companion predates this guard."

## 2. Upstream target-version identity

- Pin the exact live upstream dependency version and its hash (`iobvariantloader-2.7.0-all.jar`, sha256 `429ddcce…`).
- Compare against the version recorded as the guard's validation boundary. Optional-target adapters are *version-pinned contracts*: a mixin that shadows named fields and injects specific method descriptors was bytecode-validated against one tagged upstream release.
- The same class and the same method names existing in the live version is a **compatibility hypothesis, not validation**. Nothing has proven the shadowed fields still resolve or the descriptors still match.
- A changelog entry saying the guard is validated against version N *only* is the authoritative boundary. Read it before claiming compatibility.

## 3. Release-gate identity

- Read the companion's `gradle.properties` and CHANGELOG for build flags that split the artifact.
- A flag such as `includeVariantLoader=false` compiles the optional adapter into a **separate soft-required artifact** that the regular release deliberately excludes. A reader inspecting only the regular jar correctly concludes the fix is absent — because in that artifact it is.
- Report both artifacts and which one the fleet is running.

## Classification

Answer with exactly one of:

- `GUARD_DEPLOYED_AND_VERSION_VALID` — deployed artifact contains the guard and it was validated against the exact live upstream version.
- `GUARD_AUTHORED_NOT_DEPLOYED` — source has it, fleet does not.
- `GUARD_AUTHORED_NOT_VALIDATED_FOR_LIVE_VERSION` — source has it and it targets the live version's *shape*, but the validation boundary is a different tagged release.
- `NO_GUARD_EXISTS` — no source-controlled candidate for this mechanism.

For the middle two, the honest answer to "is there a fix?" is: *a fix exists in source but is neither shipped nor proven for the live version.*

## Promotion path (four steps)

1. Build with the optional artifact enabled (flip the build flag) so the adapter artifact is produced.
2. Bytecode-validate against the **live** jar hash: confirm the target class still declares the shadowed fields and the injected method names/descriptors still resolve.
3. Packaged-boot-prove on a staged copy of the exact pack; confirm no Mixin apply failure in the log.
4. Seek separate owner authority for the live swap — name the exact jar hash and the restart plan first.

## Pitfalls

- Do not let a written, committed, changelog-documented guard shortcut steps 1–2.
- Do not treat "same version installed elsewhere" or "the class still exists" as validation.
- Do not offer a reversible mitigation (e.g. disabling the optional navigation feature via a config flag) as if it were the shipped fix; label it as a temporary mitigation with its cost.
- No deployment, upload, restart, or publication happens without separate owner effect authority; the read-only diagnosis ends at the classification plus promotion path.
