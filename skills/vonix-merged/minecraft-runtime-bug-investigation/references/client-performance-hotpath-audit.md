# Client-side performance hot-path audit

Use this reference when a Minecraft mod or companion is suspected of client FPS, render-thread, animation, camera, particle, or client-GC cost.

## 1. Pin the evidence

Record the exact loaded JAR path, filename, byte size, SHA-256, Minecraft/loader/JDK lane, dependency versions, and client-side runtime. If a source tree or fork may differ from the loaded artifact, inspect the exact JAR with `jar`/`zipinfo` and `javap`; source-present is not bytecode proof.

Keep these cost domains separate:

- render-thread/GPU work;
- client tick and animation work;
- camera/world collision queries;
- particle allocation and submission;
- network packet rate and client packet handling;
- server MSPT and entity AI.

Do not claim an FPS or frame-time improvement from build success, a smaller JAR, or source inspection alone. Require matched before/after profiling or a deterministic call-count reduction plus a bounded runtime comparison.

## 2. Inventory the client hot paths

### Camera collision

Inspect camera setup hooks for loops containing `Level.clip`, `ClipContext`, `Vec3`, or equivalent collision queries. Record the loop bound and the event frequency. A loop of eight raycasts inside a per-frame camera event is eight world queries per rendered frame, not eight per game tick.

A safe optimization candidate is a short-lived cache keyed by camera mode, vehicle, dimension, position/look-vector thresholds, and cache expiry. Do not simply reduce samples unless the visual collision contract is intentionally changing. Invalidate on dismount, movement, look changes, dimension changes, and relevant world changes.

### GeckoLib animation/model setup

Search `setLivingAnimations`, `getGeoBone`, `AnimationProcessor.getBone`, `getTextureLocation`, `getModelLocation`, and `getAnimationFileLocation`. Count repeated calls in the exact bytecode and distinguish per-animation calls from class initialization.

Bone caches must be keyed to the active `GeoModel`/animation processor or equivalent model generation. Invalidate on variant, Titan/baby/adult model changes, resource reload, and loader-provided replacement resources. Never turn dynamic variant lookups into unconditional static constants.

### Render layers and overdraw

Search layer render methods for `getEntityModel().getModel(...)` followed by another renderer `render(...)`. A narrow overlay layer that submits the complete model again can dominate GPU/vertex cost even when the overlay texture only contains wings, membranes, glow, equipment, or armor.

Prefer rendering only the required bones when the geometry contract is known. Otherwise make the layer conditional or configurable only when the visual tradeoff is explicit. Validate transparent textures, emissive layers, variants, lighting, and animation parity.

### Particles

Inspect particle constructors for fresh `Random`/RNG objects and particle `render` methods for per-render `Quaternion`, `Vec3`, or vector allocations. Reuse the inherited particle RNG where semantics permit. Do not introduce shared mutable corner/vector buffers without checking render-thread ownership and reentrancy. When applying particle rotation, do not mutate a shared camera quaternion; copy before multiplication.

### Resource and texture pressure

Count texture, geometry, and animation resources and inspect dimensions. Large variant collections affect reload time and VRAM, but asset resizing/removal is a separate visual-quality and compatibility candidate; do not present it as a frame-time fix without measurement.

## 3. Rank candidates

Rank each finding by:

1. hot-path frequency and population dependence;
2. CPU/GPU/allocation cost per invocation;
3. correctness and visual compatibility risk;
4. invalidation complexity;
5. availability of a matched runtime measurement.

A useful order is usually: eliminate clearly wasteful allocations; cache camera collision with explicit invalidation; reduce known full-model overlay passes; then attempt GeckoLib bone/resource caching with model-generation and loader-remap gates.

Keep Variant Loader and other resource remappers as a hard boundary. A static resource constant may be faster but is not an acceptable replacement for a dynamic lookup until remapping, resource reload, and all variants are tested.

## 4. Verification matrix

For each candidate:

- inspect exact target bytecode and confirm the intended call/loop is present;
- add a focused bytecode or source fixture for the reduction and the preserved branch behavior;
- build the exact companion with the pinned wrapper/JDK;
- inspect the packaged JAR and mixin configuration;
- run a disposable client A/B test with identical mods, world, camera mode, entity population, and settings;
- compare frame time/FPS, allocation pressure, rendered layer output, camera-wall behavior, variants, and resource reload;
- treat missing profiling or an unexercised variant as `CANDIDATE`/`BLOCKED`, not accepted.

## Isle of Berk 1.2.0 audit example

The exact original artifact exposed these reusable patterns:

- dragon third-person camera collision used an eight-sample `Level.clip` loop per camera setup;
- eleven dragon texture methods contained a combined 113 `ResourceLocation` constructions in their variant branches;
- specialized GeckoLib model animation methods contained repeated bone lookups, with the busiest model containing nine;
- the Deadly Nadder membrane layer submitted the complete model again even though the geometry contained identifiable wing/membrane bones;
- seven particle classes allocated a fresh `java.util.Random` during particle construction.

These are candidate findings, not automatic fixes. Preserve the original behavior and the loader/variant compatibility contract while testing each one independently.
