---
name: vonix-mod-build-workflow
description: Build Vonix Minecraft mods; use for multi-MC/loader Gradle, JarInJar, versioning, parity tests, releases, and deployment handoff.
license: MIT
author: Oro / Vonix
version: 2.1.0
category: vonix
---

<!-- provenance: hermes-oro:vonix/vonix-mod-build-workflow sha256:d9a0151dada1e9a5; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Vonix mod-build router

Use for Vonix mod source/build/release work across multiple Minecraft versions/loaders, including Gradle profiles, JarInJar/shading, Keep-a-Changelog, branch/tag/CI workflow, boot-parity testing, and deployment handoff. Use `forge-mod-maintenance-fork` for abandoned/ARR fork maintenance and `pterodactyl-game-server-ops` for live server operations.

## Proven 1.21.1 NeoForge lane (Windows host)

- **MDK source**: no MDK zip exists on `maven.neoforged.net`. Use the mirror repo
  `https://github.com/NeoForgeMDKs/MDK-1.21.1-ModDevGradle/archive/refs/heads/main.zip`.
  `neoforged/MDK` main branch holds only a README pointing at the mirror org.
- **JDK 21**: `C:/Users/Pargon/.jdks/jdk-21.0.12.1+1` (has `javac`). GDLauncher `managed_javas` are JREs — fine to run
  a server, useless for compiling.
- **gradlew under git-bash needs the split**: native `JAVA_HOME`, MSYS `PATH`.
  `export JAVA_HOME='C:/Users/Pargon/.jdks/jdk-21.0.12.1+1'` and
  `export PATH="/c/Users/Pargon/.jdks/jdk-21.0.12.1+1/bin:$PATH"`. A native path on bash's `PATH` gives
  `java: command not found` / exit 127.
- First `./gradlew build --no-daemon` costs ~5 min (decompile/patch/recompile ~5,364 MC sources); later builds fast.
  Verified: `BUILD SUCCESSFUL`, jar in `build/libs/`.
- Set `neo_version` to the exact pack pin (e.g. `21.1.259`), not the template default, so compile and runtime agree.
- **Headless Grok CLI as the mod worker**: a killed run exits `127`; a `REPORT.json` on disk does NOT mean the turn
  ended (workers write it before the final message), so treat process death as the only completion signal.

## Standing rules

- Pin repo/HEAD, target cells, MC/loader/Java, version, artifact names, and dirty-tree policy. Build from verified Git source, not stale release directories.
- **A companion/patch mod that declares a narrow `versionRange` on the host mod it patches must be validated against the LIVE pack's actual version before building, not against the range in the committed source.** Read the target server's `mods/` listing (or its boot log's resolved-mod block) first and confirm the host mod's real version falls inside the declared range. A build that compiles green and passes unit tests can still hard-fail FML at startup on a version-range reject, and the range in the repo is a claim about history, not the deployed state.
- **An optional client dependency is not proof that removal is safe.** Before designing a companion that removes one, audit the exact host JAR's metadata, class/constant references, mixin configs, nested jars, resources, and lazy client paths; classify every touchpoint as safe when absent, requiring a patch, or independently required. A known-disabled feature gate does not cover a second render path or a class that loads lazily. The acceptance gate is the exact client stack with the dependency absent plus the companion installed; a dedicated/server boot or a false feature gate is not a substitute. If the exact client runtime is unavailable, mark client boot `BLOCKED` and preserve that evidence gap rather than inferring success.
- Vendor required runtime libraries with the correct JarInJar/shading strategy; verify service-loader/reflection packaging and jar contents.
- Branch per fix, test the candidate, update Keep-a-Changelog, version bump, tag only after acceptance, push, and let CI produce release artifacts. Release workflow alone may not run tests.
- **Validate Forge/NeoForge metadata semantically, not with an occurrence grep.** For a server-only companion, `displayTest` belongs inside the relevant `[[mods]]` table and must use the server-only value `IGNORE_SERVER_VERSION`; a top-level key or `IGNORE_ALL_VERSION` can satisfy a naive CI grep while Forge ignores it and advertises the mod as a required client extra. Inspect the processed `META-INF/mods.toml`/`neoforge.mods.toml` from the built JAR and make the release gate assert the correct table/value.
- For tag-triggered CI releases, select the primary artifact by exact filename and reject classifier jars (`-all`, `-sources`, `-slim`, `-shadow`, `-dev`) before upload. Rebuild after the final candidate commit with a fresh task execution (`./gradlew clean build --no-daemon --rerun-tasks`) before recording byte size and SHA-256: incremental Gradle/Mixin annotation-processor caches can omit generated files such as a refmap locally while a clean CI runner includes them, producing a same-source but byte-different JAR. Compare the fresh local JAR byte-for-byte with the CI/release download, then bind the release asset and checksum file to that exact build; a cached or same-named artifact from an earlier build is stale evidence.
- Boot-test with the exact companion mod stack and relevant world/config; compile green is not runtime parity.
- **A dev `runServer` failure caused by a co-mod's runtime plugin/config is not evidence that the patch is wrong.** Do not rewrite or repackage a dependency JAR to make the dev server pass; install a disposable server with the exact loader and live dependency artifacts, pin the supported Java version explicitly, and rerun against that production-shaped stack.
- **A boot that reaches `Done` may still not load a lazy target class.** Force the target class/effect path in a disposable server and record the resulting behavior; a clean boot alone does not prove that the transformed member was exercised.
- **A mixin patch mod is not gated by `BUILD SUCCESSFUL`.** For remapped Minecraft targets, verify the refmap is packaged inside the jar and maps the target member to its SRG name. For deliberate `remap = false` mixins targeting a third-party class with stable named descriptors, do not fail the candidate solely because no refmap is generated; instead verify the final Mixin config, exact target descriptor, and required injection, then boot a real dedicated server and confirm either `Mixing <Mixin> from <config> into <target>` or an equivalent debug/exported transformed target after forcing the target to load. An annotation-processor-only build can still produce a dead or mis-targeted mixin, so the artifact and runtime gates remain mandatory. Recipe and commands: `references/forge-mixin-companion-patch-build.md`.
- **Make a patch prove its own effect, not just its application.** Log the concrete outcome once at install ("repository replaced with soft-value cache") so the live boot log is evidence rather than an inference from the mixin-apply line. For a log **filter**, an install line is not enough — emit a probe line that matches the pattern and require its absence in the boot log; `LoggerContext.addFilter` filters configuration events, not log events, so it silently does nothing.
- **Make runtime probes fail closed at the semantic boundary.** Validate every command response and require a positive effect response plus a readback of the affected state; reject `No entity was found`, missing selectors, and generic log markers. Do not grep the command text or a requested field name as evidence that the command succeeded, because a failed probe can echo the same strings. For multiple repaired branches, drive each branch with a separate fixture and report any unexercised branch as `UNPROVEN`; a Mixin-application line and clean boot are not behavior proof.
- **Force-load disposable test coordinates before spawning entities.** Add the target chunk to the server's forced-load set or place the fixture in a known loaded spawn area, then read back its position before applying the effect; an entity summoned into an unloaded chunk can disappear and turn a harness defect into a false code result.
- Config/schema changes require migration/reload/read-back gates. Database ACLs, secrets, player data, deployment, publication, and production effects require separate authority.
- Mock/stub data must be explicit and absent from production builds. Never claim an artifact/build/gate that did not run.
- **A Gradle too old for the JDK fails at *configuration*, not compilation, and the wrapper must not be bumped to fix it.** Modern loader plugins ship classes compiled for a newer JVM, so an old Gradle dies in `semantic analysis` with `Unsupported class file major version N` before any project code is read. Running the old wrapper *under* the newer JDK does not help — the Gradle itself is what cannot parse the class file. Install the required Gradle outside the repo and invoke it directly (`/opt/gradle-<v>/bin/gradle -PbuildProfile=<cell> …`), leaving `gradle/wrapper/gradle-wrapper.properties` pinned for the lanes that ship on it. Bumping the shared wrapper to satisfy one modern cell silently changes the toolchain under every legacy cell for no benefit to them. Record the minimum Gradle and JDK per cell in a build doc; a first run of a modern cell spends several minutes decompiling and patching Minecraft, which is expected and not a hang.
- **`--no-daemon -q` hides the reason a build failed.** Quiet mode suppresses the phase and cause, leaving only a nonzero exit and a stray warning. Re-run without `-q` (or grep the log for `What went wrong` / `Caused by:`) before classifying a failure as source-level; a build that "just fails" in quiet mode is often an environment or toolchain problem with a precise message one flag away.
- **Per-cell Gradle/JDK pins come from the repo's release workflow matrix, not from one repo-wide pin.** Read `.github/workflows/release.yml` and build each cell with its own `(module, profile, jdk, gradle)` tuple; legacy Loom 1.7.x cells and Loom 1.17 (26.x fabric) cannot share one Gradle invocation. The retired build host (`ssh webserver`) has JDK 17/21/25 and unpacked Gradle distributions cached under `~/.gradle/wrapper/dists/gradle-<v>/<hash>/gradle-<v>/bin/gradle` (plus standalone `/opt/gradle-<v>`) but no `gradle` on PATH — run those binaries directly or the repo wrapper, and serialize cells in one detached script because they share `build/` and the Loom cache.
- **A cell-count claim is only real if the release job's assertion matches it.** Tag-triggered CI that asserts an exact jar count turns "add a new MC/loader cell" into a change of the release contract; check the workflow's trigger and count assertion before tagging, and expect hyphenated prerelease tags to skip publication entirely.

## Correct-layer re-entrancy and hot-path fixes

Use this gate for event-driven runtime defects, especially recursive target-change or callback paths:

1. **Pin and verify the mechanism before editing.** Record the exact loader/JVM, host-mod versions, candidate base, and server-side evidence. Reproduce or independently confirm the call cycle, the first failing listener, repetition count, and any logger/tick stall; a client symptom or clean reboot is not a diagnosis.
2. **Repair the re-entry boundary, not the symptom.** Trace the host override, event dispatch, and listener path to identify which layer fires again or throws into the loop. Prefer a narrow host-method or handler correction that preserves ordinary event behavior; do not blanket-cancel a hot event merely because it stops the visible spam.
3. **Design the idle path first.** The no-loop path must be a near-zero-cost fast path. Scope any recursion state to the proven entity/operation and the proven thread/tick boundary; make entry/exit exception-safe with guaranteed cleanup, and avoid global locks or mutable global suppression state unless the evidence requires them.
4. **Fail closed at the guard boundary.** Guard bookkeeping, diagnostics, and fallback behavior must not allow an exception to escape into the event bus. On an unexpected guard failure, choose the safe no-op/recovery behavior, bound or rate-limit diagnostics, and preserve server liveness without silently suppressing unrelated target changes.
5. **Prove behavior, not patch application.** Run the exact before/after reproduction: the baseline must show the loop and its cost; the candidate must remove the loop, preserve normal target acquisition/retention, and pass a negative control for unrelated target events. Exercise the lazy target path on a dedicated server, not only compilation or a clean boot.
6. **Ship it as a production fix.** Include clean source, a justified config only when required, changelog entry, version bump, reproducible release artifact, and evidence bound to the exact artifact. Keep deployment, restart, publication, and live mod replacement outside the candidate until separately authorized and reviewed.

The reusable decision table and reproduction recipe are in `references/reentrant-event-hotpath-fixes.md`.

## Route by need

| Need | Load |
|---|---|
| standard release flow | `references/release-cut-and-jar-fix-verification.md` |
| tag-triggered CI release (multi-lane, CI publishes the release) | `references/tag-triggered-multilane-release-publication.md` |
| multi-MC/loader Gradle profiles | `references/multi-branch-integration-merge.md` |
| JarInJar/shading/dependency packaging | `references/forgegradle-6-jij-shadow-integration.md` |
| boot parity and co-mod tests | `references/vonixguardian-vs-coreprotect-parity-matrix.md` |
| Forge 1.20.1 companion mixin patch (refmap, runServer boot gate) | `references/forge-mixin-companion-patch-build.md` |
| companion patch mod pinned to a host-mod version | `references/version-pinned-companion-patch-gates.md` |
| config/schema/DB ACL changes | `references/java-record-schema-migration.md` |
| deployment handoff | `references/release-cut-and-jar-fix-verification.md` + `pterodactyl-game-server-ops` |
| LuckPerms fork specifics | `references/multi-branch-integration-merge.md` |

For R3/R4, releases, production, credentials, or delegated work load `evidence-gated-agent-orchestration`. Keep detailed historical pitfalls in existing references and open only the needed branch.
