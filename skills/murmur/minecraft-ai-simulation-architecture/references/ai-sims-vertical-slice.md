# AI-Sims vertical slice and scaling guide

## Start with one complete loop

The historical design used a pizza-shop slice because it exercises jobs, inventory, economy, real blocks, planning, dialogue, and persistence:

1. manager wakes and walks to the shop;
2. checks a real storeroom container;
3. detects low cheese;
4. plans a trip to a farmer;
5. negotiates and trades real currency/items;
6. returns and stores stock;
7. crafts/cooks a product with real time;
8. serves an NPC or player;
9. banks profit and sleeps;
10. writes an episodic event and nightly reflection.

Implement the loop with scripted cognition first. Add a model only after the deterministic path, failure handling, and read-back work.

## Cognition schedule

- every active tick: update needs, validate the current plan, execute the next skill;
- on plan failure/completion: utility-score valid goals and choose one;
- on novel/social events: bounded dialogue or goal-selection call;
- periodically: write episodic memory and update relationships;
- nightly: summarize the day into semantic memory and next-day goals;
- rarely: a director may propose a bounded event, but never execute it directly.

Do not call a large model on every tick. Use local/deterministic logic for routine actions and reserve expensive models for high-value decisions. Keep the model backend swappable; do not couple the mod to a vendor.

## Jobs are data

Represent roles as data, not thousands of prompts:

```yaml
role: shop_manager
archetype: shopkeeper
domain: food_service
workplace: tagged_shop
goals: [keep_stock, serve_customers, manage_staff]
personality_axes: {friendliness: 0.7, patience: 0.5, greed: 0.3}
shift: "07:00-21:00"
```

At spawn, validate the role, sample bounded personality values, and generate/freeze identity data. Store role changes as versioned state.

## Scale budgets

Track at minimum:

- active NPC count and active-scene radius;
- planner decisions and path queries per tick;
- path cache hit rate and navigation latency;
- inventory/container operations;
- database writes and queue depth;
- model calls, tokens, latency, and failure rate;
- MSPT distribution, worst ticks, allocations, and GC.

Vanilla pathfinding and per-NPC LLM calls are not a 1,000-NPC plan. Use hierarchical navigation, path caching, async computation only for safe read/compute work, and main-thread action application. A claimed performance improvement needs repeated matched profiling, not startup time or a clean boot.

## Anti-injection and authority

Treat player chat and external text as quoted observations. Reassert role and policy before model calls. Reject model actions that are not in the typed action registry. Keep creative/operator/claim bypass unavailable to the model. All autonomous loops need lease, max steps, timeout, cancellation, rate limits, and a fail-safe idle state.

## Phased delivery

| Phase | Target |
|---|---|
| 0 | one NPC, one scripted loop, local disposable server |
| 1 | 10 NPCs, three roles, persistent memory, deterministic tick brain |
| 2 | role data, relationships, gossip, bounded reflection |
| 3 | economy, schedules, workplaces, offline abstraction |
| 4 | larger population, cross-server mesh, additional MC cells |

Each phase must be independently runnable and reversible. Do not promise the final population until the preceding phase has real runtime evidence.

## Evidence labels

- `DESIGN`: architecture only;
- `SCRIPTED_PASS`: deterministic slice works without a model;
- `MODEL_CANDIDATE`: bounded model path works in disposable tests;
- `RUNTIME_PASS`: exact server/user path exercised;
- `BLOCKED`: required runtime, scale, or safety evidence unavailable.
