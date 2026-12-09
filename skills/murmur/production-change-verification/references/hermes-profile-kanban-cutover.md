# Hermes profile/Kanban cutover reference

Use this reference when staging durable delegation across isolated Hermes profiles without restarting the gateway in the same workstream.

## Candidate layout

- Owner-facing profile: interactive only; never the Kanban fallback or orchestrator.
- `kanban-orchestrator`: dormant, no bundled skills/alias, Kanban-only, no MCP.
- `kanban-verifier`: dormant, Kanban-only, no MCP, separate provider family from the implementation/orchestrator lane.
- Domain workers: explicit role descriptions, bounded toolsets, `no_mcp` in their worker platform list unless a reviewed operational use case requires a named MCP server.

## Fail-closed routing

```yaml
kanban:
  orchestrator_profile: kanban-orchestrator
  default_assignee: ""
  auto_decompose: false
  auto_decompose_per_tick: 1
  max_spawn: 2
  max_in_progress: 3
  max_in_progress_per_profile: 1
  dispatch_interval_seconds: 60
  failure_limit: 2
  dispatch_stale_timeout_seconds: 14400
```

Set `dispatch_in_gateway: true` only on the intended dispatcher and `false` on every other profile. Do not use automatic decomposition while assignment semantics are being established. Explicitly assign every ready task; an empty fallback must leave unassigned work skipped.

## Safe staging sequence

1. Read the live root and profile configs; identify all affected paths and preserve unrelated provider, MCP, plugin, gateway, Discord, and skill sections.
2. Create a mode-preserving backup before edits. Never print credential values; preserve protected blocks opaquely.
3. Create the two dormant profiles with `--no-skills --no-alias`; do not clone a broad profile because cloning can copy credentials, skills, and broad config.
4. Stage list-valued toolsets as structured YAML, not scalar text. `hermes config set` scalar-coercion can turn a list into a string.
5. Add explicit profile descriptions and bounded Kanban settings.
6. Read back parsed YAML types, profile roster, model/provider identities, assignee state, and MCP names only (not values).
7. Run `hermes kanban dispatch --dry-run --json`; require no spawn and no automatic default assignment.
8. Observe service active state, gateway PID/start time, and the dispatcher lock holder. A running process may still have stale pre-edit state.
9. Hand off manual restart as a separate owner-authorized effect. Do not start orchestrator/verifier gateways if the default dispatcher launches them as profile-scoped workers.

## Recovery pitfall

If a profile edit accidentally removes its protected `mcp_servers` or other operational sections, restore the complete file from a known-good backup, then reapply only the scoped routing/toolset keys. Do not reconstruct provider or credential blocks from memory. Verify preserved MCP names and the final parsed routing config before handoff.

## Acceptance boundary

Configuration parse and dry-run dispatch prove staged configuration only. They do not prove runtime activation, provider credential readiness, dispatcher ownership after restart, worker startup, or downstream task correctness. Those require fresh post-restart evidence and remain separate from deployment/effect authority.
