# Configurable Performance Candidate Closure

Use this matrix when a performance fork adds runtime cadence controls after an earlier artifact was reviewed.

## Candidate transition

1. Treat every config/code/resource change as a successor candidate; predecessor acceptance is stale.
2. Bump the candidate version when the artifact is intended for distribution.
3. Search build scripts, metadata assertions, README examples, launch manifests, and staging scripts for the old version. Update every acceptance-relevant reference before rebuilding.
4. Rebuild with a clean task invocation and force the boundary/metadata checks to execute. A stale assertion that still expects the predecessor version must fail the build rather than be ignored.

## Runtime staging

1. Create a fresh isolated runtime directory for the successor. Do not reuse a directory containing the prior candidate's JAR or generated logs.
2. Remove the predecessor JAR before copying the successor. Confirm exactly one candidate JAR is present and its hash equals the immutable pin.
3. Remove any prior generated performance config only when testing default generation; preserve it separately when testing reload/edit behavior.
4. Launch the exact packaged artifact, not build/classes or a source-injected development run. Require the log to contain the successor version, Forge/Minecraft identity, config generation, `Done`, clean shutdown, and zero fatal/error evidence.
5. Read back the generated TOML. ForgeConfigSpec may place settings under a table such as `[performance]`; validate parsed table/key/value pairs rather than grepping for root-level `key = value` lines.

## Configuration semantics

- Keep cadence values bounded with a minimum of 1 to prevent modulo/division failures.
- Preserve upstream-equivalent behavior with an interval of 1 or an explicit disable switch where possible.
- Document gameplay-affecting cadence changes separately from unconditional allocation/cache optimizations.
- Verify that damage, goal lifecycle, continuation, start/stop, and persistent state semantics remain independent of visual or scheduling controls.
- Treat egg or progress checks specially: if progress increments per check, increasing the interval changes effective gameplay duration even when the setting is named a check cadence.
- Do not expose every optimization as a switch. Only configure changes that intentionally alter cadence or user-visible behavior; unconditional equivalent allocation/cache cleanups should remain fixed.

## Independent verification

Pin the successor JAR after all source/config/build edits and runtime preparation. The independent verifier must inspect the exact new hash, the generated config wiring, the successor runtime log, and the deadlock boundary. Record performance evidence as `UNVERIFIED` unless repeated CPU/MSPT/allocation measurements support a claim. An exact Sol PASS accepts only the pinned candidate and does not authorize publication or deployment.

## Common stale-state failures

- Reusing a prior runtime directory leaves the old JAR active while the new source appears tested.
- Bumping `mod_version` without updating a custom build assertion makes a correct build fail late.
- Reporting config keys as absent because the TOML table prefix was not parsed.
- Treating a fresh config smoke test as proof of live reload, client startup, multiplayer handshake, or full existing-world compatibility.
- Treating a clean artifact hash as source provenance when the source tree is unborn/uncommitted; archive or commit the source separately.
