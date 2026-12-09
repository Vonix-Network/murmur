<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Grok reasoning and native fan-out

- Use `grok-4.6` with `--reasoning-effort high` for broad implementation, concurrency, lifecycle, and integration decisions.
- Use `--reasoning-effort medium` only for bounded, low-ambiguity mechanical or static lanes whose quality floor is covered by parent gates.
- The installed CLI exposes `--no-subagents`; omit it only for an explicitly approved native Agent fan-out. Give each subagent disjoint file/module ownership, forbid cross-lane writes, and make the parent Grok worker reconcile conflicts, run final gates, and produce the single candidate report. Per-subagent effort/model flags are not documented here unless the live Agent tool exposes them.
- A fan-out is not independent verification. Hermes still owns candidate identity, parent gates, fresh cross-family review, acceptance, and effects.
