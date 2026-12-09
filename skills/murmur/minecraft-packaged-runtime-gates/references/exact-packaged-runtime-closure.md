# Exact packaged runtime closure

Use this recipe when a built Minecraft artifact must be exercised outside a development launch.

## Inputs

Pin the current primary JAR path and SHA-256, Minecraft/loader/Java versions, official server/client input hash, runtime root, loopback port, disposable level name, and evidence log path. Recompute the primary JAR hash immediately before staging; never reuse a runtime result from a predecessor build hash.

## Stage the complete pack

1. Create an isolated root under the active scratch/workspace directory with enough free space. Start with a fresh synthetic world for the first gate. For a persistence read-back, **reuse that same world deliberately** on the second boot, while separating each boot's stdout, logs, sentinels, FIFOs, and PID evidence. Never copy a live world/config into this root.
2. Resolve the loader's complete runtime dependency closure from the project, such as the exact `runtimeClasspath` for the target cell. For Fabric, the aggregate `fabric-api` marker does not contain every API module; copy every resolved module at the pinned version and record the module count and hashes.
3. Stage exactly one current production candidate JAR and exclude `-all`, `-sources`, `-slim`, `-shadow`, and `-dev` classifiers. Hash the staged copy against the frozen build; do not rebuild between the boot and read-back.
4. Set loopback-only networking, a disposable level, accepted EULA, bounded heap, and no public bind.

## Select the toolchain explicitly

Set `JAVA_HOME` and prepend `$JAVA_HOME/bin` to `PATH`, or invoke the absolute `$JAVA_HOME/bin/java` path. Verify `java -version` from the same command context before boot. This prevents a shell from running a different Java image than the one named in the evidence.

## Isolate external access when required

Loopback-only `server-ip` restricts inbound binding, not outbound update checks. In the synthetic root, disable Forge version checking in its generated `config/fml.toml` before boot, but treat that as insufficient for egress control. Where external access is prohibited, have the test worker prove an OS user+network namespace with loopback enabled: a probe JVM must fail outbound with `Network is unreachable`, succeed on loopback, and the actual Forge JVM's `/proc/<pid>/ns/net` must differ from the host namespace while matching the isolated launcher. For example, on a host that permits it, launch through `unshare --user --map-root-user --net` and bring `lo` up inside the namespace. If the isolation probe fails, mark the runtime gate blocked rather than retrying the JVM with normal network. Keep the staged world and config synthetic; never apply this setting to production.

## Boot and shutdown

Prefer a packaging-aware launcher for exact packaged acceptance. Use the project-generated Gradle/Loom `runServer` task when it is the only reliable way to resolve mappings, loader namespace, or the complete development dependency closure, but label the result as mixed/development provenance unless the exact production primary JAR is staged, discovered, and hash-matched by the launched runtime. If the development path omits a dependency carried by the production JAR through Jar-in-Jar, stage that exact nested dependency only in the disposable root or switch to a packaging-aware launcher; dependency injection alone does not prove the production JAR was loaded. Start under a PTY when possible so the literal server-console `stop` command can be submitted. Capture the runtime's own `logs/latest.log` in addition to process output.

Accept the **boot cell** only when the exact current artifact is discovered, the project's bootstrap/online marker and real `Done` readiness marker appear, no candidate-specific Mixin/linkage/bootstrap fatal appears, a post-readiness interval is clean, and console `stop` produces offline/save/shutdown evidence with exit 0. Classify missing dependency modules, wrong Java, omitted `server.jar`, and development-classpath omissions as harness or external-pack failures; fix staging and rerun before judging the candidate. Do not promote boot acceptance into save/reload or player-path acceptance.

For a chunk/block-entity persistence claim, use fresh console responses to place a chest with a distinct valid item/count NBT in a non-spawn loaded chunk, read it before stop, remove the forceload, issue `save-all flush` and match its fresh completion, then stop cleanly. Boot the **same synthetic world** a second time, reload the exact chunk and compare the block-entity item IDs/counts from a new `data get block` response; a second dimension with a different payload catches cross-dimension leakage. Keep per-boot stdout/logs separate so an old `latest.log` line or echoed command cannot satisfy read-back. State explicitly whether full unload was observed, and mark a backpack's GUI/SavedData path unrun unless a real player exercised it. A healthy save cannot prove an injected storage-failure/retry path; keep that as a separate cell.

## Evidence closure

Record the current artifact hash, official game input hash, resolved module count, Java executable/version, runtime root, port, namespace proof when required, per-boot readiness and clean-stop timestamps, fresh command responses, and log hashes in the candidate packet. Record each gate independently as `PASS`, `FAIL`, or `UNRUN`: packaged boot, chest read-back, second dimension, confirmed unload, backpack player path, and forced store failure. If the artifact or packaged inputs change, issue a successor packet and rerun the exact runtime gate; if validation alone adds evidence without changing source, preserve the source hash and give that evidence a distinct identity.