# Semantics-Preserving Optimization Companion Audit Notes

Use this reference for Minecraft/Forge performance-fork audits where the companion must preserve gameplay and runtime semantics.

## Fail-closed baseline rule

Resolve the exact named upstream tag/object before diffing. If the tag is absent, report the missing baseline as an external blocker and do not silently promote an arbitrary commit or inferred parent to the exact baseline. Any provisional comparison must identify the substitute object and must not support acceptance.

## Exhaustive evidence rule

Enumerate every requested tag and every changed file/hunk against one pinned baseline. Keep an evidence index containing tag, commit/object ID, path, hunk range, changed symbols, and classification. An aggregate end-state diff alone can miss behavior introduced and later rewritten across the tag sequence.

## Semantic categories

Classify each hunk, not only each file. Treat timing/cadence, RNG call count and order, state transitions, networking and packet handling, spawning, rendering, thread publication, and unloaded-chunk behavior as observable semantics. Separate `SAFE_PURE` from `REQUIRES_PROOF`; algebraic-looking changes, getter caching, mutable-position reuse, resource caches, and precomputed reciprocals are not automatically pure.

Reject or separately classify:

- cadence throttles and navigation replanning gates (`BEHAVIOR_DRIFT`),
- deadlock/chunk-loading changes (`DEADLOCK_OR_SAFETY`),
- removal of `volatile` or defensive packet exception handling (`DEADLOCK_OR_SAFETY`),
- public API/protocol/build metadata changes (`COMPATIBILITY`),
- shared mutable render scratch (`BEHAVIOR_DRIFT` or safety risk),
- broad pathfinder/projectile/explosion loop rewrites that cannot be narrowly injected (`NOT_MIXIN_FEASIBLE`).

## Companion feasibility

Assess semantic safety and Mixin feasibility independently. A semantically pure source change may still require an overwrite, local capture, new lifecycle state, mutable scratch ownership, or broad control-flow replacement and therefore be unsuitable for a maintainable standalone companion.

## Reporting

Report exact commands, object IDs, paths, hunk classifications, proof obligations, and working-tree state. Distinguish technically expressible, maintainable as a companion, and verified in the inspected lane. Never claim acceptance from source inspection, clean diffs, or compilation alone. Keep deadlock fixes and network/config hardening as separate artifacts unless the requested deliverable is explicitly a safety patch.