# Variant Loader layered optimization

## Reusable rule

A compatibility companion may temporarily Mixin into a target mod's owned path while the equivalent source-level change is prepared for upstream. Treat this as a candidate-pinned bridge, not final architecture: inspect the exact target tag/JAR, use exact class/method/descriptor gates, fail closed on drift, preserve target ownership, and keep the bridge separate from the upstream PR. Remove the bridge after an upstream release incorporates the fix.

Legacy Mixins overlapping target-owned resource/model selection must be gated by target-mod presence, not merely the one version tested. A future version can be audited separately, but an unrecognized installed target must not receive competing redirects by default. New Mixins targeting target internals have their own exact compatibility gate.

## IoB Variant Loader 2.7.0 audit

IoBVL owns dynamic model, texture, animation, saddle, and glow selection, validation, fallback, caches, and resource/variant invalidation. Do not duplicate those caches or restore competing legacy redirects. The 13 overlapping Isle of Berk model-resource Mixins should therefore be disabled whenever `iobvariantloader` is present.

A plausible layered research target is passenger traversal, but source inspection alone does not prove material cost. Profile empty and non-empty passenger controls first. Any candidate must preserve passenger ordering, missing-bone cleanup, UUID bookkeeping, pose/scale, buffer selection, first-person suppression, recursion, and resource/variant reload behavior.

## Workflow

1. Inspect the exact target tag/JAR and ownership boundaries.
2. Profile the exact path with matched uninstrumented client runs; keep instrumentation separate.
3. Prototype the smallest compatibility Mixin with exact target gates and fail-closed drift handling.
4. Verify packaged transformed-client behavior, visual equivalence, and measured attribution.
5. Prepare the equivalent upstream source patch with tests and measured evidence.
6. Remove the bridge after the upstream release contains the fix.

A compatibility bridge is not itself an upstream PR, and build success or source plausibility is not performance evidence.
