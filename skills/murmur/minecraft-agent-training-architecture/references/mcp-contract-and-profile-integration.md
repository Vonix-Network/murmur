# MCP Contract and Profile Integration

Reusable detail for adapting Minecraft-agent architecture into a tenant-scoped MCP/control-plane product.

## Canonical result contract

Use one transport-neutral result shape for world-agent/domain actions:

```json
{
  "ok": true,
  "request_id": "opaque-request-id",
  "action": "place_block",
  "pre_state": {},
  "outcome": {},
  "post_state": {},
  "error_class": null,
  "error": null,
  "replayed": false
}
```

Successful and failed results are both machine-readable. Human-facing compaction is a separate renderer and must not replace the canonical payload consumed by tests or downstream agents. Keep panel actions (power/console) distinct from world actions (movement/mining/placement).

## Simulator minimum

An offline simulator should prove only explicit contract invariants:

- world/mode/session pin validation;
- coordinate bounds and occupied-target conflicts;
- permission and inventory preconditions;
- state mutation and post-state read-back;
- request-identity idempotency, including no duplicate inventory consumption;
- stable typed error classifications.

It is not proof of Mineflayer physics, collision, combat, server permissions, Minecraft-version compatibility, or retained-world behavior. Those need separate runtime gates.

## Profile propagation

When a generalized lesson is added to a separate Hermes profile:

1. Verify the target profile and ownership boundary first.
2. Keep the lesson tenant-agnostic; exclude credentials, player data, tenant IDs, server IPs, raw logs, and private paths.
3. Update the class-level skill, not a one-off task note.
4. Add the skill to the profile's shared-learning/router skill's related list and load order when that router governs the lane.
5. Read back both the skill and the router linkage.
6. Treat cross-profile write protection as a safety boundary; use the explicit cross-profile override only when the owner has directed the update.

## Validation ladder

For a local candidate, run:

1. full package compile and deterministic test suite;
2. focused new contract/policy/stdio tests;
3. whitespace/diff checks;
4. read-back of the changed skill and profile router;
5. explicit report of what was not exercised: live MCP handshake, live panel operation, live Minecraft bridge, deployment, or publication.

A passing simulator/test suite is candidate evidence, not acceptance or effect authority.

## Pitfalls

- Returning human-readable strings from the canonical MCP tool path.
- Enforcing creative/survival or target policy only in the planner while leaving a direct bridge path unchecked.
- Treating simulator success as live-world proof.
- Updating the default profile while assuming the isolated Venix profile changed.
- Copying a tenant-specific lesson into shared learning.
- Treating a worker's claimed tests or exit status as independent acceptance evidence.
