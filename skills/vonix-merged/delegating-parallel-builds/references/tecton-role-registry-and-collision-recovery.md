# Tecton Parallel Wave: Ownership, Collision, and Recovery

Use this reference for multi-agent Tecton builds that span control-plane, runtime, docs, dashboard, and Showcase surfaces.

## Pre-dispatch ownership

Before dispatch, create a file ownership matrix:

- parent-owned: shared role registry, migrations, route registration, shared types, billing/auth/RLS contracts, final integration, verifier packet;
- lane-owned: disjoint source modules, specific docs pages, additive skills/references, isolated UI route/components;
- forbidden: deployment, credentials, production data, public publishing, billing activation, destructive operations.

Never let two lanes write the same file in one wave. A smaller copy/doc task can silently clobber a larger implementation even when both report success and tests stay green. Parent must re-read collision-prone files after the wave.

Pre-assign migration ordinals. Do not let workers independently choose the next migration number.

## Wave sequence

1. Inspect live source and local instructions.
2. Freeze a shared contract and candidate packet schema on the parent thread.
3. Dispatch disjoint lanes with explicit `FILES YOU OWN` and `DO NOT TOUCH` lists.
4. Finish all build lanes before launching adversarial review.
5. Parent integrates shared registry/migrations/routes.
6. Run compiler/tests and inspect actual diffs.
7. Build a complete verifier packet from the final integrated tree.
8. Run independent read-only verification.
9. Fix code findings, separate honest external blockers, regenerate the packet, and re-verify.

## Concurrent sibling writes

If a write tool warns that a sibling modified a file after the parent’s last read:

1. stop editing that file;
2. re-read the current full file or the exact owned region;
3. compare the sibling candidate to the parent intent;
4. use a scoped patch or a full rewrite from the current readback;
5. rerun the file’s tests and diff check.

Never blindly overwrite a sibling candidate. If the sibling’s exact content is unrecoverable, preserve the current semantic contract and record the reconciliation explicitly.

## Delegation stalls and verification timeouts

A worker’s self-report is never acceptance. If a worker stalls after a hard steer, terminate/recover under the stall rule and implement the bounded slice inline when parent auth/tooling is healthy. Do not repeatedly redispatch an unproductive slice.

For long read-only verification, write a durable packet/report outside the repo early. A verifier that times out or receives an incomplete packet has not produced a valid verdict. Regenerate the packet with every changed file (including UI/Showcase files) and rerun the verifier.

## Acceptance

Green local tests prove only the local candidate contract. Keep live migration/read-back, two-tenant isolation, real Hermes user-path, provider/billing hard-stop, panel/Discord effector, Researcher transaction/purge, deployment, and visual browser interaction as separate acceptance gates. Acceptance never grants deployment or publication authority.
