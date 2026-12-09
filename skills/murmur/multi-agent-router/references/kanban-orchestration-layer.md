<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Kanban orchestration layer

The routing and delegation sections above describe how a task reaches a worker; when the work is managed on a Kanban board with dispatcher-owned workers, completion, and recovery, the orchestrator contract below applies.

### Kanban-orchestrator router

Use when managing a Kanban board/dispatcher: decompose goals, create/link tasks, assign workers, monitor claims/heartbeats, recover stale work, and close verified tasks.
