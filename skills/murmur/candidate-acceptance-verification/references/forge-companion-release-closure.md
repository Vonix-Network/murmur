# Stable Forge companion release closure

Use this reference when a Minecraft Forge companion moves from a candidate to a stable GitHub release, especially after an owner changes the independent-review route.

## 1. Route substitution and candidate freeze

- An explicit owner correction such as “use Terra instead” supersedes the prior verifier route. Stop treating the prior route’s result as acceptance evidence; preserve it only as historical evidence.
- Use the exact configured model/provider, not a prompt label: for Terra, run `codex exec -m openai/gpt-5.6-terra -c model_provider=routera`.
- Before substantive review, run a bounded fixed-marker route probe and read back the transcript header, durable output, model, provider, sandbox, and exit status.
- Freeze the exact source `HEAD`, tree, manifest, report, artifact path/size/hash, runtime log path/size/hash, and build-log path/size/hash. A reviewer must inspect the exact frozen tuple.

## 2. Durable Java/build evidence

A terminal transcript that is not persisted is insufficient for an independent reviewer. Capture the exact build command and toolchain into a durable evidence log, then run the build into the same file:

```bash
log=evidence/release-build-<commit-short>.log
: > "$log"
printf '%s\n' 'BUILD_COMMAND: JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64 ./gradlew clean check build --offline --no-daemon --rerun-tasks' >> "$log"
printf '%s\n' 'JAVA_VERSION_COMMAND: /usr/lib/jvm/java-17-openjdk-amd64/bin/java -version' >> "$log"
/usr/lib/jvm/java-17-openjdk-amd64/bin/java -version >> "$log" 2>&1
JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64 ./gradlew clean check build --offline --no-daemon --rerun-tasks >> "$log" 2>&1
sha256sum "$log"
```

Use the explicit `$JAVA_HOME/bin/java` path for the version record. `JAVA_HOME=... java -version` still resolves `java` through `PATH` and can record a different JDK than Gradle uses. Require the durable log to contain the exact Java version, release/documentation gate PASS, identity/provenance gate PASS, `BUILD SUCCESSFUL`, and the task count.

## 3. Minimal packaged Forge runtime

Do not use a noisy full modpack log as the only runtime proof: unrelated optional-mod errors can obscure the candidate’s actual status. On a persistent filesystem, create a fresh disposable runtime with no source-set injection, a fresh world, and only the exact required mod JARs plus the candidate. For a companion, record each staged dependency’s filename/size/hash and place a preflight marker in the launch log before starting the server:

```text
HARNESS_CANDIDATE: <exact-file-name> size=<bytes> sha256=<artifact-hash>
```

Then require stable companion discovery, `Done`, clean stop, harness exit 0, and zero candidate-relevant Mixin/injection/linkage/exception/error/fatal markers. Keep full-pack errors as separate inherited runtime residuals; do not silently call a noisy runtime clean. A dedicated-server packaged boot remains distinct from client visual and unchanged-user-path evidence.

## Generated-callback guards in Mixin 0.8.5

When a third-party Mixin adds a generated callback to a target class, do not target the generated handler name with a second annotation injection: Mixin prepares annotation selectors before the first mixin's generated callback is available, so the companion can fail with a missing-target or `require=1` injection error even when priority ordering looks correct.

Use this replacement pattern:

1. Register a no-op marker mixin against the real target class in a config whose priority runs after the host mixin.
2. Attach an `IMixinConfigPlugin` to that config and do the bytecode edit in `postApply`, after the host callback has been copied into the `ClassNode`.
3. Find the generated method by a bounded stable shape (for example, a `handler$...` prefix plus a pinned callback suffix), then match the exact third-party invocation owner, name, and descriptor.
4. Insert one static helper call immediately after the invocation to normalize only the unsafe value; preserve every non-null value unchanged.
5. Fail closed if the callback or exact invocation is absent, and make repeated application idempotent by detecting an existing helper call before inserting another.
6. Keep the ASM plugin outside the configured mixin package and keep Minecraft-side helpers outside it as well; this avoids Mixin class-load restrictions and keeps runtime helper linkage explicit.

A successful packaged client boot that logs the host mixin before the marker proves that the ordered transformation bound and did not abort startup. It does not prove the affected in-world render path; report client boot, resource reload, and actual gameplay/render evidence as separate gates.

## 4. Performance/RAM claim boundary

For before/after memory observations, use code—not mental arithmetic—to aggregate repeated runs. Bind the same JVM flags, Forge/Minecraft cell, dependency stack, fresh-world/workload setup, warm-up, sample window, and stop protocol. Record each run’s artifact hash and raw samples. Boot RSS is only boot RSS; it does not prove gameplay RAM, MSPT, FPS, allocation rate, or user-workload behavior. If repeated smoke measurements do not reproduce the requested percentage, publish the measured bounded result and explicitly decline the unsupported general claim.

## 5. GitHub publication and remote read-back

After the exact independent verdict and owner effect authority:

1. Verify the target tag/release does not already exist.
2. Create an annotated tag on the frozen commit and push it.
3. Create the GitHub release with the exact local artifact and notes.
4. Download the remote asset through an independent CLI/API route.
5. Compare local/remote bytes, size, SHA-256, and GitHub API asset digest.
6. Verify the peeled tag commit, remote `main`, release draft/prerelease flags, asset name, and final release URL.

A successful `gh release create` response is not sufficient evidence of remote asset identity.

## Freshness rule

Any source, documentation, build-gate, report, manifest, artifact, or runtime-evidence change after review creates a successor evidence packet. Rebuild when the candidate or release inputs change, regenerate manifest hashes, rerun packaged runtime when the artifact/runtime identity could be stale, and dispatch a fresh independent review. Acceptance evidence does not itself authorize publication, deployment, or messaging.
