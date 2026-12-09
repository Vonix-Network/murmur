# Persistent disposable runtime and GitHub read-back recovery

Use this reference when a packaged Forge gate is blocked by cleanup/space controls or when a GitHub release preserves an uploaded asset's local basename.

## Fresh persistent runtime alternative

1. Do not retry or rephrase a safety-blocked deletion of an existing disposable runtime.
2. Create a new disposable root on a persistent filesystem such as `/root/work/<project>-runtime-<candidate>`.
3. Copy only the required server distribution/libraries, launch files, config, upstream dependency JARs, and exact candidate JAR. Do not copy the old generated world, logs, FIFOs, or stale candidate artifact.
4. Use a fresh world and a wrapper that records the exact candidate pin ID/digest, commit, source artifact path/hash, staged artifact path/hash, start/end times, and runtime root.
5. Require the packaged JAR to apply the named mixins, Forge to emit its readiness marker, clean-stop markers to appear, and scoped scans to show no MixinApplyError, InvalidInjectionException, linkage errors, fatal/error lines, or watchdog signatures.
6. Hash the runtime evidence and issue a successor evidence pin when the runtime path or normalized gate evidence changes. Do not reinterpret a prior pin as covering the new runtime.

## GitHub asset-name read-back

1. Choose final asset basenames before publication; prefer a clear checksum name such as `SHA256SUMS`.
2. Remember that `gh release create` generally preserves the local basename supplied as the upload path. A local file named `project-release-vX.Y.Z-SHA256SUMS` will appear remotely with that name.
3. After publication, enumerate the release's actual assets and record their server-reported names, sizes, and digests.
4. Download each asset by its actual published name through an independent CLI/API path. Compare the JAR byte-for-byte and by SHA-256 with the frozen local artifact; validate the checksum asset against the downloaded JAR.
5. If an expected generic name differs but the actual asset is present and verifies, treat it as a read-back expectation defect, not a reason to re-upload or duplicate the release.
6. Record the exact release body, stable/prerelease state, annotated tag peeled commit, release URL, asset names, remote digests, downloaded paths, and validation results in a separate effect/read-back record.
