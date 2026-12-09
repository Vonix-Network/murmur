# Optional-Mod Performance Integration

Use when a performance companion overlaps an optional loader, variant system, renderer, or resource-selection mod.

## Core rule

Inspect the exact loaded optional JAR before adding a second optimization. A duplicate cache can be redundant, incompatible with dynamic selection, or weaker than the optional mod's own cache. Pin the optional JAR filename, version, size, SHA-256, mixin config, target classes, resolution order, cache fields, and invalidation boundaries.

Classify the overlap:

1. **Already optimized:** the optional mod already caches or otherwise removes the repeated work. Skip the duplicate patch.
2. **Owned path with a separate hot path:** add an optional, absent-safe integration Mixin only after profiling the exact helper/renderer path.
3. **Behavior or visual change:** do not call it semantics-preserving performance work. Make it a separate explicitly scoped tradeoff candidate.

Never bundle, replace, or silently fork the optional mod. Gate integration Mixins by the optional mod ID and verify both absent and present lanes.

## Exact inspection sequence

1. `sha256sum` and `stat` the loaded optional JAR.
2. Inspect `META-INF/mods.toml`, `META-INF/MANIFEST.MF`, mixin JSON, refmap, and relevant archive entries.
3. Use `javap -classpath <jar> -c -p <class>` on the optional mod's model, renderer, helper, and cache classes.
4. Map each cache read/write/reset to its trigger: variant-data change, resource reload, model/resource replacement, passenger change, or other lifecycle event.
5. Separate first-resolution cost from steady-state per-frame/per-tick cost.
6. Profile exact runtime methods before selecting a patch target. A visually identical large-scene A/B result does not prove the resource path is the bottleneck.

## Variant Loader 2.7.0 case study

The verified Forge 1.18.2 JAR used in the ClawsOfBerk 3.2.2 pack was `iobvariantloader-2.7.0-all.jar`, SHA-256 `218f652a7edbed88346c847827cfcdb967aee754bc5f19a2bc6108c32f842df5`. Revalidate this identity for later packs.

Its client `BaseDragonModelMixin` owns `getModelLocation`, `getTextureLocation`, and `getAnimationFileLocation` for the supported dragon model classes. It resolves named redirects, variant redirects, baby/adult paths, resource validity, and default fallbacks, then stores resolved `ResourceLocation` values on the individual dragon through `ADragonBaseMixin` fields:

- `modelLocationCache`
- `textureLocationCache`
- `animationLocationCache`

The cache is reset on client variant-data/variant-name changes and at resource-reload start. Therefore a static cache of the original Isle of Berk `new ResourceLocation(namespace, path)` sites is redundant when Variant Loader is present. In the Isle of Berk companion case, the 13 model-resource Mixins are correctly skipped in that lane; they remain relevant only to the no-Variant-Loader lane.

Potential separate Variant Loader paths to profile, not assume, include:

- `nordmods.iobvariantloader.util.layer.PassengerLayer.renderPassenger`, called from `BaseRendererMixin.renderRecursively` during the initial model render and performing passenger-list/bone checks;
- `nordmods.iobvariantloader.util.layer.VLGlowLayer`, which can re-render the full model for active glow resources;
- GeckoLib `AnimationProcessor.getBone` and `GeoEntityRenderer.renderRecursively`;
- first-resolution `ModelRedirectUtil` work, which should not be mistaken for steady-state frame cost.

A no-passenger early return in `PassengerLayer.renderPassenger` may be a safe optional integration candidate because the existing method has no effect with an empty passenger list, but require an exact runtime profile and absent/present integration gates before implementation. Caching passenger-bone references requires invalidation on model/resource reload and passenger order/count changes. Selective glow-bone rendering is not automatically semantics-preserving because it changes rendered output; keep it separate unless visual equivalence is proven.

## Evidence and acceptance

Keep server MSPT/CPU/allocations, client frame-time/GPU/render cost, network pressure, and deadlock/correctness evidence separate. Use matched before/after runs with identical world, entity population, camera/settings, Java, hardware, warm-up, duration, and profiler. A build, boot, Mixin-application log, or visual impression is not a measured performance result. Any optional integration source or metadata change creates a successor candidate identity and requires fresh build, packaged runtime, absent/present optional-mod, and independent verification gates.
