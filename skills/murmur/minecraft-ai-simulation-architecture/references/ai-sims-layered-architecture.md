# AI-Sims Minecraft layered architecture

## Provenance

Design guidance distilled from `@session:default/20260630_230252_268d989f` (Minecraft AI NPC City). It is a design candidate, not a built or deployed system.

## Layer cake

```text
L0 scale/LOD scheduler
L1 economy and society
L2 real Minecraft interaction
L3 perception and belief/world model
L4 behavior trees and reusable skills
L5 GOAP / planning
L6 per-NPC cognition and memory
L7 rare world-level narrative direction
```

### L0: scale and level of detail

- **Active:** nearby NPCs run perception, planning, pathing, and world interaction.
- **Abstract:** NPCs advance by bounded schedule/economy outcomes instead of per-tick behavior.
- **Dormant:** unloaded NPCs persist as state and future schedule, not live entities.

Materialization must reconcile position, inventory, job, needs, relationships, and recent events. Never replay stale actions against a different server/world/version.

### L1: society

Model currency, prices, supply/demand, employment, property, law, reputation, gossip, family/lineage, and public authority as explicit state. Use dampening and money-supply controls; naive feedback loops can bankrupt or destabilize the city.

### L2: real world interaction

The mod executes validated actions against real inventories, containers, blocks, furnaces, crafting, combat, doors, beds, food, transport, and role equipment. The sidecar proposes actions; the server decides and performs them.

### L3: perception and belief

An NPC knows only scoped observations, messages, and memories. Keep belief separate from world truth. Include source, timestamp, confidence, server/world identity, and expiry where needed.

### L4/L5: behavior and planning

Use reusable atomic skills such as `walk_to`, `open_container`, `take_item`, `place_block`, `use_furnace`, `trade`, `sleep`, and `build_from_blueprint`. GOAP converts goals into bounded plans. A plan must declare preconditions, effects, cost, timeout, cancellation, and recovery.

### L6/L7: cognition

Use models for identity-conditioned dialogue, novel goal selection, reflection, and rare director events. Models may choose only from validated goals/actions. They must not emit arbitrary commands or direct world writes.

## Action contract

```json
{
  "run_id": "unique",
  "npc_id": "unique",
  "server_id": "pinned",
  "world_id": "pinned",
  "action": "take_item",
  "args": {"container": "known-id", "item": "known-id", "count": 2},
  "preconditions": ["nearby", "authorized", "container-version=7"],
  "deadline_ms": 5000,
  "idempotency_key": "unique"
}
```

The executor rechecks identity, permissions, bounds, distance, dimension, current state, and rate limits. It returns pre-state summary, outcome, post-state/read-back, and an error class. Execute world mutations on the main server thread or through a proven safe handoff.

## Persistence

Use a dedicated database for durable multi-NPC state. Separate:

- identity: role, personality, goals, home/work;
- episodic memory: events and retrieval metadata;
- semantic memory: distilled facts with provenance;
- relationships: directed edges, sentiment, last interaction;
- simulation state: needs, schedules, economy, property, jobs;
- action journal: request, pre-state, result, post-state, retry/reconciliation.

Every record is scoped by server, world, version, and schema. Use atomic writes, migrations, retention, and corruption recovery.
