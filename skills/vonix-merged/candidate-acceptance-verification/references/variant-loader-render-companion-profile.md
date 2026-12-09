# Variant Loader render-companion profiling gate

Use this reference when an optional Minecraft variant/resource mod already owns model-resource selection and a separate performance companion is being considered.

## Ownership boundary

Inspect the exact loaded optional JAR first. If it already resolves and caches model, texture, animation, glow, saddle, redirects, fallbacks, and reload/variant invalidation, do not add a duplicate static resource cache or cancel the owned lookup path. Keep the optional mod as the resource owner.

Inventory the existing performance companion before selecting a new hook. Existing GeckoLib bone indexing or renderer argument reuse is already-covered work, not a reason to add a second integration.

## Exact target procedure

For Variant Loader 2.7.0 on Forge 1.18.2, the useful first render candidate is:

```text
nordmods.iobvariantloader.util.layer.PassengerLayer.renderPassenger(
  Lcom/GACMD/isleofberk/entity/base/dragon/ADragonBase;
  Lsoftware/bernie/geckolib3/model/AnimatedGeoModel;
  Lsoftware/bernie/geckolib3/geo/render/built/GeoBone;
  Lcom/mojang/blaze3d/vertex/PoseStack;
  Lcom/mojang/blaze3d/vertex/VertexConsumer;
  Lsoftware/bernie/geckolib3/renderers/geo/GeoEntityRenderer;
  I
)V
```

The inspected bytecode first obtains `ADragonBase.getPassengers()` and then enters the indexed loop. A narrow head return for an empty list is therefore a plausible candidate because the original method performs no passenger-rendering effect in that case; the original method must remain unchanged when passengers are present.

If implemented, require all of the following:

- string target for the optional Variant Loader class;
- exact descriptor and `require=1`;
- client-only mixin declaration;
- exact optional mod ID/version gate, fail closed when absent or mismatched;
- absent/present optional-mod runtime lanes;
- no Variant Loader, Isle of Berk, GeckoLib, or sibling-fix classes bundled into the companion;
- passenger-present, variant-selection, reload, and visual smoke checks.

## Profile before implementation

Do not create or describe the empty-passenger guard as an optimization from bytecode plausibility alone. Run three baseline and three candidate client captures with the same world, population, passenger state, camera route, settings, JVM, warm-up, duration, and profiler. Capture frame-time distributions and targeted attribution or invocation cost for `PassengerLayer.renderPassenger`.

Decision rules:

- `PROCEED`: the target is materially attributed and the candidate changes only the empty-list path without a passenger-present regression;
- `DEFER`: the target is present but immaterial, or distributions overlap within run variance;
- `BLOCKED`: the exact client capture or targeted attribution is unavailable;
- `REJECT`: any visual, variant, reload, passenger, or mixin compatibility regression.

Do not infer client FPS/frame-time benefit from server boot, Mixin application, source inspection, build success, or a large-scene visual impression. Keep glow full-model rerender/selective-bone work separate because changing it can change rendered output.
