# Drive-packaged JAR disposable runtime probe

Use this reference when an owner supplies a Google Drive server-pack archive for local Minecraft runtime testing. This is a runtime probe procedure, not deployment or acceptance authority.

## Source resolution and identity

1. Use only the latest owner-confirmed URL. If the owner corrects the URL, invalidate the earlier archive and do not stage or inspect it further.
2. Resolve the Drive file before extraction. The public file page can expose the filename in its HTML title; for a public file ID, the direct download form that worked for this class of probe is:

```text
https://drive.usercontent.google.com/download?id=<FILE_ID>&export=download&confirm=t
```

Read back the final response content type, `Content-Disposition` filename, byte count, and SHA-256. Do not treat the Drive viewer HTML or a virus-warning HTML response as the archive.
3. Inspect the ZIP without executing bundled scripts. Reject absolute or `..` traversal names, test ZIP integrity, read `manifest.json`/`variables.txt`/launcher documentation, and record the exact Minecraft, loader, loader version, Java recommendation, mod count, and top-level layout.

## Candidate/runtime compatibility boundary

Compare the pack's exact loader cell to the candidate's pinned cell before launch. A Forge patch mismatch such as candidate Forge 40.3.11 versus pack Forge 40.3.12 is an explicit compatibility-probe boundary. It may be tested when owner-authorized, but it cannot extend or replace acceptance for the pinned cell and must be reported separately.

## Disposable staging

1. Extract into a unique local temporary root outside the candidate workspace. Preserve the source archive and evidence outside that root.
2. Copy the exact accepted candidate JAR byte-for-byte into `mods/`; record and recheck its hash. Keep the pack's other mods unchanged unless an explicit test matrix names a removal.
3. Use an explicit Java path for the pinned lane. For Forge 1.18.2 use Java 17. Set local-only properties such as a unique loopback port, a disposable level name, `online-mode=false`, `enforce-secure-profile=false`, bounded view/simulation distance, and `RESTART=false`; never carry these settings to production.
4. Prefer the pack's documented installer/launcher only after inspecting it. Keep automatic Java installation and automatic restart disabled. If using the pack's Forge installer, record the exact installer/runtime Forge version and generated argument file.
5. Capture the complete launcher/server log outside the staging root. Require all of: exact candidate discovery, mixin registration/application, no fatal/linkage/mixin errors, `Done (` readiness, and any intended console/user-path probe. A clean launcher exit code without readiness is not a pass.

## Failure and cleanup

- Classify a startup `MixinApplyError`, `InvalidInjection`, `InjectionError`, linkage error, or crash before `Done (` as `FAILED_BEFORE_READINESS`; do not call it a clean boot or runtime acceptance.
- Preserve the exact log, bounded failure summary, source/archive identity, candidate hash, loader cell, and cleanup result outside the disposable root.
- After the test, stop only the disposable runtime, remove the entire staging root and generated installer/libraries, verify the staging path is absent, verify the test port is free, and inspect for leftover processes. A self-matching shell command is not a leftover server process; distinguish it from a Java/Forge process or a process whose working directory remains under the deleted root.
- Recompute the candidate JAR hash after cleanup. If it changed, invalidate the runtime evidence and issue a successor candidate pin. Production, external Pterodactyl, retained worlds, deployment, and publication remain separate effects.

## Evidence shape

Keep a small JSON evidence record outside the staging root containing: source URL/archive filename/size/SHA-256, pack Minecraft/loader/version, Java path, staging root/port, candidate artifact/hash/size, readiness result, exact first actionable failure, log paths/hashes, staging deletion result, port/process cleanup result, candidate post-test hash, and whether the runtime result is inside or outside the accepted candidate cell.
