# Third-party Mixin ownership and interop review

Use this reference when a performance companion overlaps a third-party mod that also transforms the same Minecraft or application classes.

## Ownership-first decision

1. Pin the exact third-party JAR, candidate JAR, Minecraft/loader cell, and hashes.
2. Inspect the third-party Mixin config and exact bytecode, not only source names or documentation.
3. For every overlapping method, record whether the dependency:
   - replaces/implements the method;
   - redirects or injects into the same instruction;
   - adds a cache or selection layer;
   - defines invalidation on resource reload, entity-data changes, config changes, or lifecycle events.
4. If the dependency owns selection and already caches the result, keep the local duplicate redirect disabled. A duplicate `ResourceLocation` allocation cache can be weaker than the upstream cache and can break precedence, variant changes, baby/titan transitions, or reload behavior.
5. Treat “skipped” as an ownership decision, not as lost functionality. Document which upstream implementation supplies the behavior and which non-overlapping local Mixins remain active.

## Exact evidence pattern

For Forge 1.18.x companions, use read-only bytecode inspection such as:

```text
sha256sum <third-party.jar> <candidate.jar>
unzip -t <third-party.jar>
javap -classpath <third-party.jar> -p -c -s <target-class>
```

Also inspect the dependency Mixin JSON and `javap -v -p` annotations to map Mixin classes to their real targets. For final runtime proof, export post-Mixin classes (`mixin.debug.export=true`) and compare the transformed target against the pristine dependency/application class.

The bytecode review must distinguish:

- exact method descriptors and static/instance status;
- pre-return cache checks and cache writes;
- resource-reload and entity-data invalidation;
- empty-state branches that are genuinely side-effect free;
- calls introduced by another Mixin into the target’s hot path.

## Safe interop boundary

If a further optimization is justified after measurement, prefer a narrow call-site guard that:

- is gated by exact dependency version plus a structural fingerprint of the class/method/descriptor/access flags;
- preserves the complete original call for every non-empty or otherwise behavior-bearing state;
- uses `@Pseudo`/`remap=false` only for the deliberately unmapped third-party target;
- fails closed when metadata, bytecode, descriptor, access flags, or post-Mixin shape differ;
- is validated against exported post-Mixin bytecode and a behavior matrix.

Do not rely on Mixin priority, target a dependency’s Mixin class as if it were a stable runtime class, or assume cross-config Mixin application order. A call-site hook into a dependency-added method is valid only after the exact post-apply shape is proven.

Keep any non-empty rendering/processing path bytecode-equivalent. Do not cancel or mutate pose/state/ordering work merely because a state is common; prove the state is a pure no-op first.

## Concrete Variant Loader lesson

The exact Isle of Berk Variant Loader 2.7.0 artifact (`iobvariantloader-2.7.0-all.jar`, SHA-256 `218f652a7edbed88346c847827cfcdb967aee754bc5f19a2bc6108c32f842df5`) applies a shared `BaseDragonModelMixin` and per-species model Mixins. Its model, texture, and animation methods perform Variant Loader selection and store per-dragon `ResourceLocation` caches. Its reload tracker clears those caches, and the dragon entity mixin clears them on relevant entity-data changes. Therefore an Isle of Berk companion should not restore its 13 model/texture/animation `NEW ResourceLocation` redirects under exact Variant Loader 2.7.0; the upstream implementation is the authoritative replacement.

Variant Loader’s `BaseRendererMixin` calls `PassengerLayer.renderPassenger` while recursively rendering bones. Its exact `renderPassenger` method iterates the dragon passenger list; an empty list executes no passenger-dependent state work. A client-only HEAD cancellation for the exact empty-list case is a bounded optimization. A possible next optimization is a fingerprint-gated call-site bypass that avoids entering `PassengerLayer` for an empty list, but it must be profiled first and preserve the entire non-empty call path.

## Gate and documentation discipline

Separate the policies for:

- whether overlapping local Mixins apply;
- whether an optional third-party companion applies;
- whether a structural fingerprint passes.

Make `ABSENT`, `MISMATCHED`, `MALFORMED`, and exact-version states explicit. If any lookup or fingerprint check throws, fail closed for the optional hook and document the actual behavior. Fixtures must test both null and throwing lookup paths rather than relying on ambient loader initialization. README/changelog wording must match the code’s malformed and mismatched-version behavior.

## Performance evidence

Do not claim a benefit from a reduced method call or allocation based on source inspection. Compare matched baseline/candidate workloads with fixed hardware, JVM, world/seed, camera/entity population, render settings, and warm-up. Report frame-time percentiles and allocation/profile attribution; if the delta is within run-to-run variance, report no measurable effect.
