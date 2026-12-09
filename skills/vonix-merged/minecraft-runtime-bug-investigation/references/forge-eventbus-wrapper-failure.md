# Forge EventBus wrapper failures during mod construction

Use this reference when a Forge/NeoForge startup crash names one mod but the deepest cause is `ASMEventHandler`, `EventBus.register`, `DeferredRegister.register`, or a generated event-handler wrapper.

## What the signature means

A stack of the form:

```text
FMLModContainer.constructMod
  -> <named mod>.<init>
  -> ModEntityTypes/ModBlockEntities.register
  -> DeferredRegister.register
  -> EventBus.register
  -> ASMEventHandler.<init>
  -> ASMEventHandler.createWrapper(...) returned null
  -> NullPointerException at getConstructor(...)
```

means the named mod is the immediate trigger: its constructor was the first code path to register a Forge listener. It does **not**, by itself, prove that the mod contains an invalid event callback. Forge 1.18.x `DeferredRegister.register` registers an internal `EventDispatcher` whose `@SubscribeEvent` method handles `RegistryEvent.Register<?>`; the generated wrapper is created by Forge EventBus at runtime.

Classify the findings separately:

- **Immediate failure:** the Forge EventBus could not construct the wrapper while the named mod was registering content.
- **Trigger:** the named mod's constructor reached that registration path.
- **Underlying compatibility candidate:** loader/classloader/cache/concurrency or an interaction with a Mixin/performance stack. Keep this provisional unless reproduced.
- **Not implied:** world corruption, a gameplay callback, memory exhaustion, or a bad config value.

Forge EventBus 5.0.3 uses runtime-generated wrapper classes and a static wrapper cache. A null wrapper with no deeper `LinkageError`, `VerifyError`, or `ClassFormatError` in the debug log is compatible with a wrapper-generation/cache/class-loading failure, but the crash report alone cannot identify which interaction caused it.

## Required evidence sequence

1. Pin Minecraft, Forge, Java, exact mod filename/version, crash timestamp, server identity, and current player impact.
2. Read the archived `latest`/`debug` log for the failed boot around the timestamp. Search for the full cause chain and any deeper class-loading error; do not stop at the crash report's `Suspected Mods` field.
3. Fetch the exact currently installed JAR through the protected server route. Record size/hash and inspect `META-INF/mods.toml`, mixin resources, and the classes named in the stack. Use bytecode inspection (`javap` or an equivalent) to verify event-handler parameter count/type and to distinguish mod code from Forge `DeferredRegister` internals.
4. Compare a later boot using the same installed version/hash. Require `Done (` readiness, current log evidence, and at least one relevant user-path signal such as the mod channel/registry handshake. A successful retry proves recovery only; it downgrades a deterministic incompatibility from confirmed to unproven.
5. Inspect Mixin/performance/loader warnings as compatibility candidates, not causes by association. Conflicts between optimization mods, outdated embedded MixinExtras, or class-version warnings may justify staging an A/B test but do not establish ownership.
6. Keep post-`Done` loot-table, advancement, datapack, or recipe parse errors separate from a pre-world-load mod-construction failure. Report them as secondary defects.

## Read-only Pterodactyl evidence collection

Use the active signed profile's protected environment loader in-process, then call the existing Pterodactyl helper. Do not print credential values, signed download URLs, raw private logs, player data, or protected configuration. Collect sanitized metadata and bounded matching lines only.

Minimum useful set:

- exact server identity and fresh state/resources;
- crash report and archived debug/latest logs;
- current `latest.log`/`debug.log` with start time, `Done (` line, exact failure count, and relevant handshake evidence;
- `/mods` metadata for the named JAR and loader/performance candidates;
- exact JAR and gzip archive byte counts/hashes, downloaded internally through a signed URL without exposing the URL.

For text output, redact IPs, UUIDs, URLs, email addresses, bearer/token/password/API-key patterns, and unrelated player/private content. Preserve timestamps, logger names, mod IDs, class names, exception types, and paths needed to reason about the failure.

## Reproduction and mitigation boundary

Do not repeatedly restart a live production server to chase a one-off wrapper failure. Do not delete or downgrade a content-bearing mod merely because Forge listed it under `-- MOD`; removing it can affect registered IDs, worlds, and client modlists. Reproduce in a disposable copy with the exact pack/config/JAR hashes. If no test copy exists, report the single discriminating A/B test and request an approved maintenance/staging path rather than mutating live state.

If recurrence is proven, isolate the smallest candidate change: first compare the exact named mod against the optimization/Mixin cluster, then test an exact pinned upstream build or compatible Forge lane. Preserve the original tree and hashes, and require a fresh packaged-artifact boot plus intended user-path verification before accepting a change.

## Reporting template

Report, in order:

1. **Confirmed immediate cause** and the exact stack chain.
2. **Confidence-limited underlying trigger** (or explicitly `unresolved`).
3. **Why other suspected causes are excluded** by timing/state evidence.
4. **Current live state** and whether the failure recurred.
5. **Secondary findings** that did not cause the crash.
6. **No-change status**, next safe owner action, and the evidence required for any mutation.
