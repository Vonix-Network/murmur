# Hermes Agentic OS feature map

A research-derived planning reference for an operator-facing Hermes Dashboard. It is inspiration, not a mandate to import another product or duplicate Hermes.

## Sources consulted

- Hermes Dashboard extension docs: dashboard tabs, shell slots, theme composition, Plugin SDK, and optional plugin FastAPI route namespace.  
  <https://hermes-agent.nousresearch.com/docs/user-guide/features/extending-the-dashboard>
- Hermes Dashboard docs: built-in session/analytics/cron/skills/tool surfaces and dashboard authentication context.  
  <https://hermes-agent.nousresearch.com/docs/user-guide/features/web-dashboard>
- Hermes Kanban docs: durable task board, agent lanes, task events, dependency graph, live updates, confirmation on destructive transitions.  
  <https://hermes-agent.nousresearch.com/docs/user-guide/features/kanban>
- CoWork OS public feature inventory: useful patterns include Mission Control, agent/task timelines, side-chat/read-only inspection, automation studio, approval flows, visible provider routing, terminal/browser workbenches, and durable work context.  
  <https://github.com/cowork-os/cowork-os>
- OpenJarvis project: personal-device/agent environment inspiration only; assess integration boundaries before adopting anything.  
  <https://github.com/open-jarvis/OpenJarvis>

## Feature taxonomy

| Layer | Good dashboard capability | Guardrail |
|---|---|---|
| Mission Control | current sessions/workers, queue, blocks, candidate/evidence state | worker self-report is not acceptance |
| Approvals | named decisions, scope, risk, rollback, status | no generic auto-approve control |
| Automations | cron/schedules, paused/failed runs, last evidence, dry-run status | activation/effects remain separate authority |
| Project atlas | approved-root topology, repo/worktree/service/artifact state | protected metadata needs R3 collector policy |
| Knowledge | skills, runbooks, decisions, provenance/staleness | do not expose private session/source data by default |
| Operations | health, incidents, resource pressure, safe runbook links | service-active is not user-path healthy |
| Workbench | scoped terminal/browser artifacts and copy-safe handoffs | never browser-embed unrestricted host access |

## Presentation vocabulary

Use professional sci-fi motifs only when they encode a fact:

- **district / system map:** real project or service topology;
- **beacon:** health or attention state;
- **flow / relation line:** typed dependency or work relationship;
- **pulse:** an active run or changing state, disabled under reduced motion;
- **scanline/grid:** low-contrast orientation layer, never primary content;
- **glow:** selected/alert condition with a text label and non-color cue.

Avoid generic force-directed graphs, fake heat maps, random counters, starfields, humanoid agent imagery, or decorative animations that resemble telemetry but encode nothing.

## Implementation order

1. Make existing Hermes state visible before adding new backend systems.
2. Build UI candidates disabled and fixture-free in production assets.
3. Add protected data collectors only under a separately classified backend ticket.
4. Design each effectful action with an approval and rollback story.
5. Verify live layout and accessibility only after explicit local enablement authority.
6. Treat Cloudflare publication as a fresh public-exposure decision.
