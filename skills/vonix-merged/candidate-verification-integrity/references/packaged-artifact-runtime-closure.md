# Packaged-artifact runtime closure

Use this reference when a candidate has both development/source-set outputs and packaged artifacts.

## Required evidence split

1. Hash the exact candidate JARs before runtime setup.
2. Inspect each packaged archive with `unzip -t` and read packaged metadata (`META-INF/neoforge.mods.toml`, manifest, or platform equivalent).
3. Inspect the generated launcher and JVM arguments. If they inject source-set paths (`fml.modFolders`, `InDevFolderLocator`, `build/classes`, `build/resources`, composite folders), classify the run as **source-set boot**, even if the same JAR exists in a mods directory.
4. Independently rebuild the candidate where feasible and re-hash the resulting artifact. This proves reproducibility only; it does not prove activation of the packaged artifact.
5. For packaged boot, use a disposable isolated runtime with the exact hashed candidate JARs in the runtime mods directory and no source-set injection. Do not reuse a live/prod runtime or candidate state that could be mutated.
6. Exercise at least one real user-visible path (not only startup logs or registration messages), capture the response, then issue a normal stop and require all relevant shutdown markers.

## Fail-closed rules

- Source-set boot cannot satisfy packaged-JAR boot.
- Mod registration cannot satisfy user-path execution.
- A successful build cannot satisfy runtime activation.
- `test` with `NO-SOURCE` is not regression coverage.
- If packaged boot, user-path execution, or clean shutdown is not independently observed, verdict is `BLOCKED`, not `ACCEPTED`.
- If candidate Git/tree identity cannot be reconstructed, record that as a separate identity blocker; do not infer it from artifact hashes.

## Evidence format

Record: candidate root, exact artifact paths and hashes, archive metadata, launcher source-set flags, runtime mode (`source_set` or `packaged_only`), user-path command and response, shutdown markers, command exit codes, and effect authority (`withheld`). Never print credential-bearing configuration values while collecting runtime evidence.
