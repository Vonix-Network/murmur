# VonixGuardian clean-checkout and artifact gate lessons

Use this reference when accepting multi-loader Gradle candidates whose loader modules consume a built core JAR or produce remapped artifacts.

## Clean-checkout prerequisite gate

A loader task can compile successfully in a dirty workspace only because an earlier task left `core/build/libs/core-<version>.jar` behind. Fabric Loom may read that JAR during **configuration**, before task dependencies can execute. Therefore:

1. Reproduce each documented CI/release command in a fresh copy excluding `build/`, `.gradle/`, run directories, and logs.
2. Test the exact loader command, not only `compileJava` after a separate `:core:jar`.
3. If a module dependency is consumed by Loom as a file during configuration, a normal task dependency may be too late. Prefer a configuration-safe project dependency/layout or make CI build the prerequisite in the same invocation before configuration-sensitive loader setup; prove the chosen fix in a clean copy. For the proven Fabric fallback when Loom eagerly reads a missing core JAR, remove the eager `include modImplementation(project(':core'))`, add an explicit `embedCoreJarInJar` task depending on `:core:jar` and `remapJar`, and inject the resulting core JAR into the remapped production artifact only after `remapJar` completes.
4. A physical nested JAR is not sufficient for Fabric runtime loading: the built `fabric.mod.json` must declare the same `META-INF/jars/<core>.jar` entry under `jars`. Make the packaging verifier inspect the final artifact's metadata, not only the source template or ZIP entry.
5. Wire the embedding task into every production artifact path (`build` and the dedicated packaging gate at minimum); inspect the task graph for a later overwrite. Keep the clean-checkout test as a required acceptance gate for every loader profile.

Observed failure shape:

```text
Failed to read metadata from <root>/core/build/libs/core-1.3.10.jar
Caused by: java.nio.file.NoSuchFileException: <root>/core/build/libs/core-1.3.10.jar
```

This is a candidate defect when CI/release uses independent clean checkouts and does not transfer the core artifact. Do not waive it because local sequential builds pass.

## Forge canonical artifact gate

For ForgeGradle cells, `reobf { shadowJar {} }` alone is insufficient if `build` depends only on `shadowJar`. The canonical release artifact can remain pre-reobfuscation while `build/reobfShadowJar/output.jar` is SRG-mapped. Require a production task chain that:

- runs `reobfShadowJar`;
- copies that exact output to the canonical `build/libs/<artifact>.jar`;
- verifies the canonical artifact’s loader-specific class bytecode contains expected SRG mappings;
- has `build` depend on the verification task;
- proves no later task overwrites the canonical file.

Compare canonical bytes directly to `build/reobfShadowJar/output.jar`, and inspect the correct versioned mutator class rather than accepting a token found in unrelated bytecode.

## Candidate pin hygiene

The embedded `pin_id`, pin filename, `supersedes` field, live candidate, and digest must agree. When a successor is `remediation4q-final`, do not leave the current pin under a stale `remediation4k` filename. Canonical digest verification parses JSON, removes only top-level `pin_digest`, sorts object keys recursively, preserves list order, serializes compact UTF-8, and hashes that representation; the raw pretty-printed file SHA is expected to differ.

## Fabric Jar-in-Jar metadata gate

For Fabric candidates that embed a shared core after remapping, verify the final production JAR as a runtime contract:

- the core JAR is physically present under `META-INF/jars/`;
- the final `fabric.mod.json` declares that exact nested path in its `jars` array;
- the archive has no duplicate ZIP entry names;
- forbidden JDBC implementation classes and `META-INF/services/java.sql.Driver` entries are absent from the outer artifact;
- the gate reads the built artifact, not merely the source template.

A candidate with the nested payload but no `fabric.mod.json` declaration is a runtime packaging defect and must be rejected.

## Evidence rule

A worker or reviewer that reaches an iteration ceiling after partial checks is blocked. Send a same-pin continuation with the unfinished scope and a concise direct-read contract. Accept only a final structured clean verdict. Provider 5xx, empty output, and missing verdicts remain blocked evidence.
