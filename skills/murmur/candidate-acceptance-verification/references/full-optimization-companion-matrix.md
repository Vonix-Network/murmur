# Full optimization companion matrix

Use when converting a broad optimized-fork history into a standalone Forge Mixin companion while preserving gameplay.

## Required classification

For every changed hunk or file in the frozen history, assign exactly one disposition:

- `SAFE_PURE` — redundant read/call elimination, allocation reduction, lookup reuse, constant arithmetic, or equivalent renderer argument reuse whose observable behavior is proven unchanged.
- `REQUIRES_PROOF` — plausibly pure but depends on evaluation order, side effects, null behavior, identity, RNG, mutable state, thread interaction, or bytecode details not yet demonstrated.
- `BEHAVIOR_DRIFT` — changes cadence, timing, RNG consumption, state lifecycle, target selection, spawning, combat, progression, taming, network behavior, UX, or rendered output.
- `DEADLOCK_OR_SAFETY` — deadlock prevention, non-blocking chunk access, executor/lifecycle hardening, or other safety behavior; keep in a separate companion.
- `COMPATIBILITY` — loader/version adapters, registry/wiring changes, packet wrappers, or alternate-mod support; exclude from the pure performance companion.
- `NOT_MIXIN_FEASIBLE` — cannot be expressed safely as narrow Mixins without bundling upstream code or broad method replacement.

## Owner definition of no gameplay change

Preserve, and test separately from performance:

- AI activation and continuation timing;
- RNG call order and consumption;
- entity fields, references, flags, and lifecycle transitions;
- target/partner selection and ordering;
- spawning and world-generation outcomes;
- combat, taming, breeding, progression, and navigation outcomes;
- network packet IDs, payloads, ordering, and protocol behavior;
- texture selection, render layer, particle behavior, and visible output.

A setting that defaults to upstream behavior but permits changed cadence is still behavior drift for this requirement. Do not include it in the full no-gameplay-change artifact.

## Companion implementation rules

1. Pin exact Minecraft, Forge, Java, upstream-mod, and library versions.
2. Compare each target method against the exact upstream bytecode before selecting selectors.
3. Prefer `@Redirect`, `@ModifyArg`, `@ModifyVariable`, and narrow `@Inject` with exact descriptors and `require=1`/`expect=1` where supported.
4. Never copy upstream implementation classes or resources into the companion.
5. Never use a broad overwrite merely to reproduce a fork diff. If no narrow transformation is safe, classify the hunk `NOT_MIXIN_FEASIBLE` or `REQUIRES_PROOF`.
6. Keep common/server and client-only mixins separate.
7. Keep deadlock/safety and compatibility fixes in separate artifacts.
8. A partial release must be labeled partial; it cannot satisfy a full-history deliverable claim.

## Gate matrix

| Gate | Evidence required |
|---|---|
| History coverage | Every changed file/hunk has one disposition and rationale |
| Candidate identity | Source tree, new-file manifest, artifact path/size/SHA-256, dependency hashes |
| Package boundary | No upstream implementation/deadlock-fix classes/resources; bidirectional mixin audit |
| Bytecode equivalence | Exact descriptors plus instruction/evaluation-order comparison for each included family |
| Behavioral compatibility | Lifecycle, null, identity, ordering, RNG, state, spawn/network/render regression checks |
| Runtime | Exact packaged JAR with original upstream mod and separate optional companions; common server and client paths isolated |
| Performance | Repeated matched workloads with CPU/allocation attribution and MSPT/frame-time distributions |
| Independent review | Fresh read-only verifier against the final unchanged pin |

Build success, startup, mixin application, source similarity, and reviewer confidence are not substitutes for behavioral or performance evidence.

## Reporting shape

Report in this order:

1. full-history disposition coverage;
2. implemented companion scope;
3. excluded/deferred scope and why;
4. package/runtime correctness;
5. behavioral-equivalence evidence;
6. measured performance evidence;
7. remaining blockers and owner authority.
