---
name: optional-mod-render-companion-planning
description: Use for Minecraft render companion planning.
license: MIT
author: Oro / Vonix
version: 0.1.0
category: minecraft
---

<!-- provenance: hermes-oro:minecraft/optional-mod-render-companion-planning sha256:37464b11d74fb838; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Optional-mod render companion planning

Use this class-level skill when an existing Minecraft mod already owns a model, renderer, resource, or variant path and the owner wants a separate optional performance companion rather than a fork or replacement.

This skill plans and gates candidate work. It never authorizes installation, release, publication, deployment, or live-pack mutation.

## Core boundary

A standalone companion is not a complete optimized fork. It may apply only narrow transformations that:

- target the exact pinned upstream bytecode;
- preserve gameplay, AI cadence, RNG, state/lifecycle, networking, worldgen, combat, progression, and rendered output;
- do not bundle or modify the original mod, its resources, or sibling safety fixes;
- preserve the original mod's ownership of dynamic resources, caches, invalidation, and visual semantics;
- can be expressed as a narrow, version-gated client/common Mixin with a fail-closed selector.

If the optimization requires broad method replacement, upstream source changes, visual tradeoffs, cache redesign, timing changes, or uncertain state/lifecycle behavior, classify it as deferred, excluded, or a separate fork/safety/compatibility candidate.

## Required pin

Before substantive inspection or delegation, pin:

- exact Minecraft, Forge/loader, Java, mappings, library, and optional-mod versions;
- exact target dependency JAR path, size, and SHA-256;
- frozen sibling artifacts and hashes;
- source/candidate workspace and dirty-tree policy;
- allowed target classes/methods and forbidden paths/effects;
- client/server side boundary and optional-mod presence/version behavior;
- behavioral invariants and required profiling/runtime gates;
- independent reviewer route and separate owner effect authority.

Any material source, metadata, prompt, evidence path, artifact, or scope change creates a successor identity. Never silently update a frozen pin.

## Procedure

### 1. Inspect ownership before proposing a hook

Inspect the exact loaded optional JAR with `jar`, `javap`, or equivalent read-only tooling. Map:

```text
resource selection -> validation/fallback -> cache storage -> invalidation/reload
model traversal -> renderer/layer hooks -> passenger/variant/glow behavior
existing sibling Mixins -> transformed-class overlap and ordering
```

Do not add a static resource cache when the optional mod already owns dynamic model, texture, animation, glow, saddle, redirect, fallback, and reload/variant invalidation. Do not add a second bone index when an existing companion already covers the lookup path.

### 2. Prove the candidate target statically

For every proposed Mixin, record:

- target class, side, method name, exact descriptor, and mapped/remap boundary;
- injection kind and `require`/`expect` count;
- instruction fingerprint and evaluation order at the injection site;
- call frequency conditions and loop bounds;
- skipped calls, state changes, RNG, identity, ordering, null behavior, and lifecycle effects;
- exact behavior for empty, non-empty, missing, reload, variant, nested, and re-entrant cases.

Bytecode plausibility is only a hypothesis. A method that appears to perform redundant work may already have a cheap short-circuit, or a cancellable injection may add handler/CallbackInfo overhead that exceeds the saved work.

### 3. Validate the advisory packet and route

For a read-only optimization plan from an independent reviewer:

1. Validate every absolute packet path, artifact path, and evidence filename before launch. A wrong or stale path is an evidence blocker and yields no verdict.
2. Preserve the failed transcript; write a corrected successor prompt/packet rather than asking the reviewer to guess missing files.
3. Run a fresh exact-model read-only route probe.
4. Read the substantive transcript header for actual model/provider, sandbox, and approval mode.
5. Read and independently parse the durable report. Require a fixed schema, exact pin ID/digest, `mutations_made: false`, `effects: NOT_PERFORMED`, scope coverage, blockers, and explicit unknowns.
6. Treat a clean transport exit, a reviewer confidence statement, or a prose recommendation without durable structured output as no verdict.

The advisory recommends; Hermes records acceptance. Acceptance never authorizes effects.

### 4. Profile before implementation

Run matched real-client profiling before creating a performance candidate. Use at least three baseline and three candidate runs with identical:

- exact pack, mod list, artifact hashes, world snapshot, entity population, and variant distribution;
- passenger state and passenger-present control scene;
- camera route, graphics/resource/shader settings, JVM, warm-up, duration, and background load.

Separate measurement modes:

- an instrumented counting/attribution pass for call counts and self/inclusive CPU cost;
- an uninstrumented frame-time pass so instrumentation overhead cannot become the claimed improvement.

Capture frame-time median, p95, p99, maximum, run variance, render-thread/GPU separation where available, allocations/GC when relevant, and exact target attribution. Do not claim FPS, MSPT, allocation, or percentage improvement from source inspection, build success, Mixin application, startup, or visual impression.

Decision rules:

- `PROCEED`: target is materially attributed, candidate overhead is bounded, distributions beat run variance, and controls remain equivalent;
- `DEFER`: target exists but is immaterial, profiling is inconclusive, or lifecycle/visual proof is missing;
- `EXCLUDE`: target duplicates an existing owner/cache/index or changes resources, rendered output, gameplay, safety, or protocol;
- `BLOCKED`: exact client/runtime/profiling evidence is unavailable;
- `REJECT`: a visual, behavioral, compatibility, or transformed-class regression is observed.

### 5. Design the smallest candidate

If profiling justifies implementation:

- use a standalone mod ID and artifact;
- keep client-only targets in a client mixin list;
- use exact string targets for optional third-party classes where appropriate;
- use exact descriptors, `require=1`, and fail closed on instruction/selector drift;
- gate optional-mod presence and exact approved version; absent or mismatched versions must apply zero integration Mixins;
- keep dedicated-server loading free of client renderer/model classes;
- bundle no target-mod, library, sibling-fix, or target-resource implementation;
- preserve the original method exactly for all non-target cases.

Test optional-mod absent, present at the exact version, present at mismatched versions, and dedicated-server environments.

### 6. Parent gates and independent review

Before independent review, run parent-owned deterministic gates against the exact candidate:

- Java/toolchain and focused tests;
- exact descriptor/instruction fixtures;
- archive allowlist and bidirectional Mixin/config audit;
- refmap/remap inspection;
- transformed bytecode inspection;
- packaged client and dedicated-server gates where applicable;
- passenger-present, variant, reload, glow, visual, nested-render, and state controls;
- matched profiling records and raw evidence hashes.

Freeze the final candidate packet only after all writers stop. Any later source, documentation, metadata, artifact, or evidence change invalidates prior gates and verifier output.

The independent verifier must start from the exact final candidate, be read-only and separate from the implementer, prepare its check plan before reading worker conclusions, rerun fresh gates, and return a complete recommendation with effects withheld. Missing client evidence remains blocked; parent-owned green results do not become independent acceptance.

## Known Variant Loader pattern

For Variant Loader 2.7.0 on Forge 1.18.2:

- Variant Loader owns dynamic model/texture/animation/glow/saddle selection, validation, fallback, caching, and reload/variant invalidation.
- `PassengerLayer.renderPassenger(...)` is reached during initial recursive model rendering for each visited bone. Its empty path already performs a passenger-list lookup, size/branch check, and return; an extra cancellable head guard is not justified without transformed-code profiling.
- An existing r4 GeckoLib bone index covers the passenger `getBone` lookup path; do not add a competing cache.
- `BaseRenderer`/`GeoEntityRenderer` passenger hooks preserve suppression, ordering, UUID state, and recursion semantics; defer broad call-site changes without exact attribution and equivalence proof.
- `VLGlowLayer` intentionally rerenders the full dynamic model with selected glow resources. Selective geometry, merged passes, cached vertices, or suppressed traversal can change visible output and remains outside a pure companion.

See `references/variant-loader-sol-advisory.md` for the reusable evidence pattern and the exact safe/defer/exclude matrix.

## Pitfalls

- Treating an optimization hypothesis as a measured performance result.
- Launching a reviewer with a stale, wrong, or inaccessible evidence path.
- Trusting a model/provider string in the prompt instead of the actual transcript header.
- Accepting a clean exit or prose report without reading the durable structured output.
- Measuring only instrumented runs and mistaking instrumentation overhead for baseline cost.
- Adding duplicate resource caches, cache invalidation, or bone indexes owned by another mod/companion.
- Using a broad overwrite when a narrow Mixin is not provably equivalent.
- Changing glow, render order, geometry, visual output, AI cadence, RNG, state, networking, or safety behavior in a pure performance companion.
- Treating server boot as client-render acceptance.
- Continuing from a predecessor pin after any artifact, documentation, prompt, or evidence change.

## Verification checklist

Before reporting a plan complete:

- [ ] exact packet paths and hashes validate;
- [ ] exact model/provider/sandbox appear in the verifier transcript header;
- [ ] durable report parses and matches the pin;
- [ ] `mutations_made: false` and `effects: NOT_PERFORMED` are present;
- [ ] target ownership and existing sibling coverage are reconciled;
- [ ] profiling requirements distinguish instrumentation from uninstrumented frame time;
- [ ] no implementation is recommended without material measured attribution;
- [ ] acceptance and owner effects remain separate.
