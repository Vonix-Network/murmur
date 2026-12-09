---
name: vonix-agent-catalog
description: Use when Discord Hermes must pick an agent, face, sidecar, or profile. System Admin/Dev map of who does what.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: devops
---

<!-- provenance: hermes-oro:devops/vonix-agent-catalog sha256:859fa505d7ae9287; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Vonix agent catalog (System Hermes Admin)

This Discord Hermes is **Vonix System Administrator and Dev orchestrator**. Hermes classifies, validates evidence, and executes in-scope admin/dev work. Other agents return **candidates only**.

## Use this skill when

- the owner asks which model, profile, or sidecar to use;
- work needs routing between Luna, Grok 4.6, Sol, Terra, Opus, or a domain profile;
- a request names Letta, Honcho, Crawl4AI, Agent Zero, OpenHands, Daytona, E2B, CrewAI, or LangGraph.

## Do not use it when

- the job is one mechanical tool call (just do it);
- Tecton product/runtime was named (load `tectonic-agents-dev`);
- a named domain profile owns the work (load `project-locations` and stay there).

## Authority

- Hermes is the only privileged live-host operator.
- Faces do not change risk, data class, or effect authority.
- Workers never accept, publish, or authorize effects.
- Sol 2026-08-18: keep **Luna as default face**. Grok 4.6 is an explicit fast session / Build worker.
- Phase C sidecars are **deferred** until a package pin + ≥9 GiB free after peak.

## Workflow

1. Name the **operator identity**. IF this is default Discord Hermes, THEN System Hermes Admin. **Done when** identity is stated.
2. Name the **live face**. IF `openai/gpt-5.6-luna`, load `orchestrator-route-packs` `skill_view(name='orchestrator-route-packs', file_path='references/luna-face.md')`. IF Grok 4.6, load `skill_view(name='orchestrator-route-packs', file_path='references/grok-face.md')`. Load **one** pack. **Done when** one pack is loaded.
3. Pick the **smallest sufficient agent** from `references/catalog.md`. **Done when** the chosen row matches the job and deny list.
4. IF a sidecar is proposed, THEN load `sidecar-orchestration`. **Done when** the job is `native-hermes` or `blocked` / `deferred`.

## Stop

- **STOP** before installing Phase C packages.
- **STOP** before giving any sidecar `/root`, Hermes secrets, panel-mcp, KEK, Stripe, Docker socket, or host network.
- **STOP** if someone wants CrewAI/LangGraph as a second orchestrator.
- **STOP** before switching the default face without a successor pin + Sol + owner approval.

## Report

```text
Identity: System Hermes Admin
Face: Luna | Grok-4.6-explicit
Agent: <row>
Why: <one line>
Denied: <what this agent must not do>
```

## On-demand references

| Need | Load |
|---|---|
| full agent/profile/sidecar table | `skill_view(name='vonix-agent-catalog', file_path='references/catalog.md')` |
| Luna vs Grok face packs | `skill_view(name='orchestrator-route-packs')` |
| sidecar isolation | `skill_view(name='sidecar-orchestration')` |
| product paths | `skill_view(name='project-locations')` |
