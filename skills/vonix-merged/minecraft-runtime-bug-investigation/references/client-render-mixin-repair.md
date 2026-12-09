# Client-render Mixin repair

Use this reference when a Minecraft client crashes in a third-party animation, model, renderer, or transition path and the proposed repair is a companion Mixin, redirect, inject, or null fallback.

## Procedure

1. **Pin the client path first.** Record Minecraft, loader, Java, exact client JARs and hashes, affected entity/model, animation or transition, renderer side, and the client crash report. Keep dedicated-server evidence separate; a server boot cannot prove a client render repair.
2. **Locate the first failing dereference.** Extract the first application-owned null/invalid read and the complete render call chain. Identify the producer of the value and the consumer that dereferences it. Do not stop at the named mod or the first library frame.
3. **Inspect the exact loaded bytecode.** Read the exact third-party JAR named in the crash, not only a source checkout or a different dependency copy. Map the relevant read, producer, map/key, lifecycle phase, and any snapshot/cache preparation. Record the inspected JAR hash and label analysis candidate-only when it differs from the crash artifact.
4. **Classify the proposed repair.** Decide whether it merely prevents the read, restores the producer invariant, or changes the fallback state. For animation transitions, distinguish an initial/default pose from the per-entity transition-start pose. A fallback that avoids `NullPointerException` can still corrupt blending or animation continuity.
5. **Check identity and lifecycle.** Verify that the fallback uses the same model/bone/animation key the consumer will read, that the selected animation has already been resolved, and that the repair runs before the transition loop consumes the value. Preserve existing valid snapshots, queue contents, animation selection, timing, and missing-bone behavior.
6. **Use predecessor failures correctly.** If an earlier candidate's Mixin appears in the crash stack and the same failure remains, classify that predecessor as wrong-site, too-late, or incomplete-state repair until bytecode and runtime evidence show otherwise. Do not reuse its acceptance or infer that a new redirect fixes the same path.
7. **Use advisory review for diagnosis, not acceptance.** When the owner asks a questions-only model for a second opinion, send a compact read-only packet containing the exact crash, candidate source, exact dependency bytecode, artifact identity, and runtime limits. Require the model to name the root cause, the state invariant, the exact repair site, semantic risks, and decisive tests. Treat its answer as advisory provenance; Hermes acceptance and effects remain separate.
8. **Close the client gate.** Run the exact candidate on a physical or faithful client harness with the original version matrix, render the affected entity through the failing transition and repeated variant/animation changes, inspect the complete client log, and compare a relevant control. Require both Mixin application and absence of the original and replacement render failures. Static source, bytecode, a successful build, Mixin configuration, or dedicated-server readiness is not client-render proof.

## Decision rules

- A correct repair must explain both why the value became invalid and why the new value is semantically correct, not merely non-null.
- If the producer cause is still unknown, report the companion repair as a bounded compatibility candidate and keep upstream/mod ownership unresolved; do not claim the root cause is proven.
- If the exact affected render path is unrun, classify the candidate as `UNVERIFIED_CLIENT_RENDER` or `BLOCKED`, even when static gates pass.
- Keep Variant Loader, model selection, animation data, GeckoLib state, and renderer failures as separate hypotheses until an A/B or trace establishes causality.

## Owner-facing report

Lead with `proper fix: yes/no`, then give:

- the immediate exception and deeper producer/invariant diagnosis;
- whether the candidate is a guard, state repair, or semantic fallback;
- the exact repair owner/site and what must remain unchanged;
- the exact client/runtime gate still missing;
- candidate/artifact identity and effects performed (`NONE` for advisory-only work).
