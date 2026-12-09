# Forge Mixin companion release gates

Reusable detail for standalone Forge 1.18.x Mixin companions.

## Pin

Record together:

- repository path, source commit/tree, branch, and exact target version;
- Minecraft, Forge, Java, upstream mod, and library versions;
- exact upstream dependency JAR path and hash;
- final artifact path, byte size, and SHA-256;
- runtime log path and independent verifier packet.

A source or documentation edit after review invalidates the artifact pin. Rebuild and repeat the gates.

## Build and package

Run the pinned Java 17 Gradle wrapper with `clean check build --offline --no-daemon --rerun-tasks`. Require the project-specific config fixture, exact bytecode fixture, package audit, and `BUILD SUCCESSFUL`. Inspect `META-INF/mods.toml`, the mixin JSON, archive integrity, and the embedded refmap. Reject bundled upstream implementation classes/resources, sibling-fix content, nested unexpected JARs, and `@Pseudo` on mandatory targets.

## Remapping checks

Compare source selectors and refmap entries against the exact upstream JAR's production bytecode. Use normal remapping for enclosing target methods. If an `@At` invocation points to an upstream/third-party method with no mapping, use `remap=false` on the `@At` target only; do not put `remap=false` on the whole redirect, because that also prevents the enclosing method selector from remapping. For boolean injections use `CallbackInfoReturnable<Boolean>`. Verify every `expect` count against exact bytecode and use `require=1` for mandatory injections.

## Runtime

Rerun a disposable Forge userdev server/client after the final rebuild. Treat a userdev run as source-directory evidence unless the packaged JAR is explicitly loaded. Require all common mixins to apply with no `MixinApplyError` or `InvalidInjectionException`, and require a clean server readiness marker. A dedicated server does not prove client mixins; record a client-launch gap rather than silently treating the common gate as complete. Clean or isolate the run directory to prevent stale generated config comments and stale runtime artifacts from contaminating the evidence.

## Docs and publication

Before the final commit, remove candidate/snapshot wording from README, changelog, report, and config reference files. Document the original upstream JAR as a separate required dependency, same-version client/server placement, upstream-equivalent values, optimized defaults, timing/visual tradeoffs, and deferred fork-only changes. Do not infer performance improvement from build/startup/mixin application/fixtures; matched profiling is required.

For GitHub publication, create the release only after the independent review passes. Download the exact remote asset through an independent route and compare SHA-256 and size to the frozen local artifact. Record the release URL, tag, asset URL, remote hash, and upload state.
