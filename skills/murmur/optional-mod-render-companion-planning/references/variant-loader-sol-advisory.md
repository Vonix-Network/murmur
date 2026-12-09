# Variant Loader SOL advisory pattern

This reference records a reusable read-only planning pattern for Minecraft render companions when Variant Loader already owns dynamic resources.

## Evidence boundary

The advisory is not acceptance and does not authorize installation, release, publication, deployment, or pack mutation. A complete advisory can still return `scope_verdict: BLOCKED` when profiling or runtime evidence is absent.

## Packet and route gates

Before launching the substantive review:

1. Validate every absolute packet path, artifact path, and evidence filename.
2. Preserve any failed transcript caused by a wrong/stale path; create a corrected successor prompt rather than asking the reviewer to infer missing files.
3. Run a fresh exact-model read-only route probe.
4. Read the substantive transcript header for actual model/provider, sandbox, and approval mode.
5. Require durable structured output with exact pin ID/digest, fixed schema, `mutations_made: false`, and `effects: NOT_PERFORMED`.
6. Independently parse the report. A clean exit, route probe, or prose-only recommendation is no verdict.

## Variant Loader 2.7.0 matrix

| Target | Disposition before client evidence | Reason |
|---|---|---|
| `PassengerLayer.renderPassenger` empty-list head guard | `BLOCKED` | Existing empty path is already cheap; a cancellable injection may add CallbackInfo/handler overhead. |
| Non-empty passenger-loop restructuring | `DEFER` | Passenger ordering, missing-bone cleanup, UUID state, pose/buffer restoration, and nested rendering require equivalence proof. |
| `BaseRenderer` / `GeoEntityRenderer` hooks | `DEFER` | Suppression, INITIAL-cycle gating, recursion, and UUID semantics are observable. |
| GeckoLib `getBone` cache | `EXCLUDE` when r4 already covers it | A second index duplicates ownership and invalidation. |
| Variant Loader resource/cache lifecycle | `EXCLUDE` | Variant Loader owns dynamic selection, validation, fallback, caching, and reload/variant invalidation. |
| `VLGlowLayer` selective/merged/full-pass rewrite | `EXCLUDE` for a pure companion | Glow geometry, texture selection, blending, lighting, draw order, and visible output can change. |
| Generic recursive traversal skipping | `EXCLUDE` | No semantics-preserving redundant traversal is established by source inspection alone. |

## Profiling requirement

Use three matched baseline and three candidate client runs with identical pack, artifacts, world, entity/variant population, passenger state, camera route, settings, JVM, warm-up, duration, and background load. Run separate:

- instrumented counting/attribution captures for invocation counts and self/inclusive target cost;
- uninstrumented frame-time captures so instrumentation overhead cannot become the claimed benefit.

Require empty-passenger and passenger-present controls, frame-time median/p95/p99/max and run variance, target CPU attribution, allocation/JIT information where relevant, and reload/variant/visual checks. Do not report FPS or performance percentages without matched evidence.

## Candidate gate if profiling proves material cost

Only then consider a standalone client-only Mixin with:

- exact third-party string target and full method descriptor;
- `require=1` and an instruction fingerprint;
- exact Variant Loader mod/version gate, fail closed when absent or mismatched;
- zero integration Mixins in absent, mismatched, and dedicated-server lanes;
- original behavior unchanged for non-target cases, especially non-empty passengers;
- archive proof that no original-mod, library, sibling-fix, or target-resource classes/resources are bundled;
- packaged transformed-runtime proof and a fresh independent review of the final hash.

## Decision vocabulary

- `PROCEED`: material attribution and bounded overhead proven, with controls equivalent.
- `DEFER`: plausible target but immaterial/inconclusive or missing lifecycle/visual proof.
- `EXCLUDE`: duplicates an existing owner or changes pure-companion semantics.
- `BLOCKED`: exact client/runtime/profiling evidence is unavailable.
- `REJECT`: a visual, behavioral, compatibility, or transformed-class regression is observed.
