# Cross-mod resource and renderer ownership review

Use this reference when a Minecraft performance or compatibility companion overlaps another mod's model, texture, animation, renderer, or resource-selection path. It captures a reusable evidence pattern; it does not authorize edits, acceptance, publication, or deployment.

## 1. Freeze the compatibility cell

Record the exact Minecraft version, loader/version, Java major, dependency versions, candidate root/branch/HEAD/tree, candidate artifact path/size/SHA-256, collaborator JAR path/size/SHA-256, and current dirty-path policy. Keep the candidate and collaborator artifacts read-only during review.

## 2. Inspect the loaded collaborator, not the filename

From the exact collaborator JAR, inspect:

- Mixin JSON and refmap;
- target-family Mixins and shared base Mixins;
- helper interfaces/classes that hold caches or selection state;
- relevant `javap -c -p` or pinned decompiler output;
- metadata and archive entries needed to identify the loaded version.

The collaborator's source tree or a matching version string is not bytecode evidence.

## 3. Map ownership and lifecycle

For each overlapping method, record:

```text
method owner / wrapper chain
selection order
named redirect handling
variant handling
baby/adult handling
validity check
fallback behavior
cache scope: entity / model / renderer / global
variant/entity-data invalidation
resource-reload invalidation
Mixin ordering evidence
```

Distinguish a resolved-resource cache from a global redirect-definition map. A per-entity dynamic cache can be functionally broader than a static fixed-path allocation cache, but static evidence does not quantify performance.

For renderer paths, separate ordinary traversal, passengers/attachments, glow layers, animation/bone processing, GPU/draw work, and server AI/ticking. A short-circuit or empty-list branch may already make an added guard negligible. A glow or geometry rewrite is behavior-sensitive and requires visual regression evidence.

## 4. Classify the overlap precisely

Use these dispositions:

- **owner-compatible:** collaborator owns dynamic selection and the companion disables only the exact overlap;
- **redundant:** companion work is bypassed or replaced but does not necessarily crash;
- **ordering-dependent:** a constructor/instruction target may disappear depending on transformation order;
- **runtime-proven conflict:** exact transformed-class/log evidence reproduces the failure;
- **unknown:** source/bytecode does not prove the transformed runtime.

Do not generalize a runtime-proven conflict from one family to every family without exact family-level evidence. Conversely, exact family bytecode overlap can justify a conservative skip even when the final transformed-class failure is only demonstrated for one family.

## 5. Rank fixes fail-closed

Default ranking:

1. Keep the collaborator as owner and disable only the exact overlap.
2. Consider an optional companion integration only after controlled client/server profiling identifies a real hotspot and the hook can preserve all lifecycle semantics.
3. Coordinate a shared API or fork only for a proven defect or stable ownership contract whose maintenance cost is justified.
4. Never stack static fixed-path redirects onto dynamic selection without transformed-class and behavior proof.

Do not infer that unchanged visual appearance means the remaining active companion Mixins have no value. Profile the real pack with matched world, population, route, settings, hardware, warm-up, and repeated runs. Keep server MSPT and client frame-time findings separate.

## 6. Exact independent review packet

For an R3 cross-mod dispute:

1. Freeze the candidate and both JAR hashes.
2. Capture a bounded packet of relevant source slices, archive entries, Mixin JSON/refmap, bytecode excerpts, deterministic gate results, and explicit unknowns.
3. Route the packet through the exact read-only Sol procedure defined by `hermes-model-routing` / `candidate-verification-integrity`.
4. Require durable structured output with scope coverage, concrete evidence, recommendation-only vocabulary, `mutations_made:false`, and effects withheld.
5. Independently validate the transcript header's exact model/provider, output JSON, candidate/collaborator identities, and post-review candidate hash.

A Sol advisory confirms or corrects the interpretation; it does not prove FPS/MSPT benefit, authorize edits, or replace client profiling. Any candidate change creates a successor pin and invalidates the prior review.

## Reusable acceptance matrix

| Gate | Required evidence |
|---|---|
| Identity | Exact candidate and collaborator hashes/sizes, branch/HEAD/tree, dirty paths |
| Ownership | Exact target methods, shared helpers, selection/fallback order |
| Cache | Scope and all invalidation boundaries |
| Conflict | Mixin config/refmap plus transformed-class or explicit ordering boundary |
| Performance | Matched controlled profiles; no claims from appearance/source alone |
| Behavior | Variants, baby/adult, reload, named redirects, passengers, glow, animation/bones |
| Packaging | Exact JAR archive inspection and isolated packaged runtime where applicable |
| Independence | Fresh read-only exact Sol review with durable identity-bound output |
| Authority | Hermes acceptance and owner effect authority remain separate |

## Isle of Berk / Variant Loader example

Variant Loader 2.7.0's exact JAR showed shared client model logic caching model, texture, and animation locations per dragon entity, with variant-data and resource-reload reset paths. The safe disposition was to leave Variant Loader as resource owner and skip the 13 static V1.3 resource Mixins. Passenger and glow paths remained profile-before-change candidates; no measured hotspot justified a new integration candidate. This example is evidence of the workflow, not a permanent assumption for another Variant Loader version.