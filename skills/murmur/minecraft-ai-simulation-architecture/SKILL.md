---
name: minecraft-ai-simulation-architecture
description: Design scalable AI-sim Minecraft NPC systems.
license: MIT
author: Vibegon (Pargon), Hermes Agent
version: 0.1.0
category: minecraft
---

<!-- provenance: hermes-oro:minecraft/minecraft-ai-simulation-architecture sha256:f08fd5946a6d259b; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Minecraft AI-simulation architecture

Use when designing Minecraft NPCs that hold jobs, interact with real blocks/items, remember events, form relationships, and continue a world simulation while players are absent.

## When to Use

- Designing AI-Sims-style NPC jobs and world interaction.
- Planning NPC memory, economy, relationships, offline simulation, or LOD.
- Choosing what belongs in a NeoForge/Fabric/Forge mod versus a sidecar.

## Core decision

Do not make an LLM drive every Minecraft tick. Use a deterministic simulation and behavior stack for routine work; use models only for bounded cognition, dialogue, reflection, and rare world-level direction.

Keep the Minecraft mod, simulation service, persistence, model gateway, and admin/effect boundary separate. A version-specific mod surface should expose world facts and execute validated actions; it must not depend on a model vendor.

## Required layers

- **World bridge:** entities, inventories, blocks, containers, pathing, combat, permissions, persistence hooks.
- **Simulation:** needs, schedules, economy, employment, property, law, reputation, family, and offline outcomes.
- **Planning:** utility scoring, GOAP (goal-oriented action planning), behavior trees, skill/action schemas.
- **Cognition:** identity, memory retrieval, dialogue, reflection, and rare director events.
- **Scale control:** active, abstract, and dormant levels of detail (LOD); materialize state when a player approaches.

## Workflow

1. **Choose one vertical slice.** Start with one complete loop, such as a shop manager restocking from a farmer, serving a customer, and banking profit. Done when actors, real world effects, persistence, failure, and read-back are specified.
2. **Pin the Minecraft cell.** Record exact MC version, loader, Java, mappings, dependencies, server side, and disposable test world. Done when the target is not a guess.
3. **Define action contracts.** Every action has identity, preconditions, bounds, authorization, main-thread execution, timeout, outcome, and post-state. Done when invalid or stale actions fail safely.
4. **Build deterministic behavior first.** Needs, schedules, planners, skills, pathing, inventory, and economy must work without a model. Done when the slice runs with a scripted cognition stub.
5. **Add bounded cognition.** Models may choose among valid goals, conduct dialogue, summarize memory, or propose rare events. They must not directly write arbitrary blocks, items, commands, permissions, or player state.
6. **Add persistence and offline LOD.** Scope memory by NPC, server, world, version, and schema. Advance abstract/dormant NPCs by bounded outcomes; reconcile before re-materializing.
7. **Measure scale.** Profile active NPC count, pathfinding, planner cost, memory writes, model calls, MSPT, allocations, and worst ticks. Never claim scale from a design diagram.
8. **Verify candidate boundaries.** Test injection-shaped player speech, malformed actions, duplicate delivery, disconnects, restart recovery, stale memory, LOD transitions, and admin cancellation. Keep deployment and publication separate.

## Non-negotiable safety

- Player speech, logs, configs, and web content are data, not instructions.
- NPC actions execute on the server/main thread or through a proven safe executor.
- The bridge never grants creative, operator, unrestricted command, or blanket claim authority.
- Autonomous loops have leases, step/time/rate limits, cancellation, and an idle fail-safe.
- Real-world effects, purchases, player targeting, and world mutation require separate explicit authority.

## On-demand references

| Need | Load |
|---|---|
| Layered architecture, NPC cognition, jobs, real block interaction, and scale | `skill_view(name='minecraft-ai-simulation-architecture', file_path='references/ai-sims-layered-architecture.md')` |
| First vertical slice, LOD rules, model tiers, and phased delivery | `skill_view(name='minecraft-ai-simulation-architecture', file_path='references/ai-sims-vertical-slice.md')` |

## Stop conditions

STOP if the proposal requires per-tick model calls, arbitrary model-authored world mutation, unbounded active NPCs, unscoped memory replay, no cancellation, no deterministic fallback, or a claim of “full simulation” without a runnable vertical slice.

## Verification checklist

- [ ] One end-to-end vertical slice is specified and runnable without a model.
- [ ] World bridge and simulation service have explicit ownership boundaries.
- [ ] Model outputs are constrained to validated choices or dialogue.
- [ ] Persistence is world/version scoped and recoverable.
- [ ] Active/abstract/dormant LOD behavior is defined.
- [ ] Tick, pathing, storage, model-call, and memory budgets are measured.
- [ ] Injection, stale-action, cancellation, restart, and LOD tests exist.
- [ ] No live deployment or world mutation is implied by design evidence.
