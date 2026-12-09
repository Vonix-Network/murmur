# Optional Minecraft client Mixin crash repair

Use this reference when an optional Forge client companion, render Mixin, or exact-version integration produces a startup or render-time crash.

## 1. Separate environmental notices from the causal exception

A crash report may contain compatibility notices naming an old, unrelated, or intentionally excluded mod. Treat those notices as environmental context, not as root-cause proof. Read the complete causal chain to the deepest exception and identify:

- the exact Mixin configuration and class that failed;
- the Mixin phase (`PREPARE`, `DEFAULT`, or `APPLY`);
- the validator or processor that rejected it;
- the concrete field, method, target, or descriptor named by the exception;
- whether the report is truncated before the deepest cause.

A top-level `MixinTransformerError` is only a wrapper. For example, `MixinApplyError` followed by `InvalidMixinException` naming a non-private static field is candidate evidence even when an old compatibility module also appears in the report.

If the supplied run contains excluded environmental software, do not use it as client acceptance or profiling evidence. Reproduce with the focused mod set before assigning blame to the optional candidate.

## 2. Preserve the failed candidate and create a successor

Never rebuild over the only copy of a failed exact artifact. Record its path, size, and SHA-256 in an evidence directory, then issue a successor pin for any source or metadata repair. A prior verifier result, artifact hash, runtime report, or delivery label is stale for the successor even when the repair is small.

For a client-only companion repair:

1. preserve the failed JAR unchanged;
2. repair only the confirmed Mixin defect;
3. bump the artifact version when the bytes change, so operators cannot confuse predecessor and successor;
4. regenerate the complete source manifest and canonical pin digest;
5. rerun parent build/package/archive/bytecode gates;
6. obtain a fresh independent read-only review against the successor pin;
7. keep client rendering, visual behavior, and profiling as separate gates.

## 3. Mixin field-visibility repair pattern

Mixin classes are transformed into target classes and are not ordinary utility containers. Do not expose helper constants as non-private static fields from a Mixin class. For exact string-targeted optional Mixins, use private compile-time helper fields where they are needed by injection declarations and assert their visibility in a deterministic fixture:

```java
private static final String TARGET_CLASS = "...";
private static final String TARGET_METHOD = "...";
private static final String TARGET_DESCRIPTOR = "...";
private static final String TARGET_SELECTOR = "...";
```

A private constant cannot be referenced from a type annotation outside normal class-member access rules. If the `@Mixin` annotation needs the target string, inline the exact target string in the annotation or move the constant to a separate non-Mixin holder and add that holder to the scope/manifest. For the bounded repair pattern, inline the target while keeping the injection constants private:

```java
@Mixin(targets = "exact.target.Class", remap = false)
```

Then verify with `javap -private` that no helper field is non-private. Add a fixture that checks the exact target string, `@Pseudo`, `remap=false`, selector, descriptor, `HEAD`, `cancellable=true`, and `require=1`.

## 4. Preserve the narrow behavior contract

For a passenger-render optimization, the only allowed behavior is an early return when the passenger list is non-null and empty. Every non-empty passenger list must continue through the original target method unchanged. Do not repair a Mixin validation failure by adding caches, resource redirects, glow/saddle handling, renderer changes, gameplay logic, or Variant Loader behavior.

Keep optional dependency access fail-closed: use a string target plus `@Pseudo`, exact dependency identity/version gating, and client-side registration. A server boot or source compilation does not prove client Mixin activation.

## 5. Required evidence after repair

Parent-owned evidence should include:

- Java/toolchain clean build and deterministic fixtures;
- exact JAR SHA-256, byte size, ZIP integrity, metadata, refmap, and companion-only archive inspection;
- `javap` of both the authoritative target method and repaired Mixin fields;
- exact packaged-runtime evidence separate from source-set/dev boot;
- independent read-only review of the exact successor pin;
- an explicit list of unavailable evidence, especially Windows/X Launcher rendering and matched captures.

Do not claim FPS, frame-time, RAM, MSPT, or percentage improvement without matched baseline and candidate client captures using identical world, population, camera route, settings, Java, mod set, warm-up, duration, profiler, and render-thread attribution.

A clean server runtime proves packaging/server safety only. It does not prove client visual correctness, client Mixin activation, preservation of non-empty passenger rendering, or performance.
