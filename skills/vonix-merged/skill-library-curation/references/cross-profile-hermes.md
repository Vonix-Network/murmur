# Cross-profile Hermes delegation reference

Use this reference when curating or reviewing a Hermes topology that delegates durable work across named profiles.

## Proven setup facts

- `delegate_task` does not provide a per-call profile selector. It inherits the active profile's delegation configuration and is suited to ephemeral same-profile children.
- Kanban is the durable profile-aware mechanism: assign a task to a named profile and keep board state, retries, comments, blockers, and verification tasks separate from the owner-facing chat.
- Use a dedicated `kanban-orchestrator` profile for board coordination and a distinct `kanban-verifier` profile for read-only review. Do not use `default` as `default_assignee` or as the worker fallback.
- Keep `kanban.default_assignee` empty so unassigned tasks are visible/skipped rather than silently routed to the owner-facing profile.
- Set `auto_decompose: false` unless automatic decomposition is explicitly desired. Bound `max_spawn`, `max_in_progress`, and `max_in_progress_per_profile`.
- Exactly one live gateway/process should dispatch. Other profile configs use `dispatch_in_gateway: false`; the chosen dispatcher uses true. Config files do not reconfigure an already-running process. Inspect the live dispatcher lock and treat restart as a separate owner-authorized runtime effect.
- Profile role descriptions are stored in `<profile>/profile.yaml`; runtime model/tool/Kanban settings are stored in `<profile>/config.yaml`.
- The supported `no_mcp` sentinel in a platform toolset suppresses inherited MCP servers. Treat profiles as process/config isolation, not as an OS security boundary.

## Safe application sequence

1. Inspect the live root config, every target profile, profile metadata, active gateways, and the dispatcher lock. Redact credentials and never copy secret-bearing config into the packet.
2. Create an immutable, sanitized candidate packet with the exact paths, profile names, supported keys, and intended dispatcher ownership.
3. For a “best setup” claim or consequential routing change, obtain a complete read-only Sol advisory through the approved Routera/Codex path. A clean process exit, prose, or partial output is not a verdict.
4. Back up the exact files before editing. Preserve unrelated profile settings and user changes.
5. Create narrow orchestrator/verifier profiles without copying broad skills or MCP state. Add explicit role descriptions and bounded toolsets.
6. Apply supported settings through `hermes config` where possible; when profile config files require direct writes, use the safe file-write path and read back immediately.
7. Read back each config and metadata file, list profiles, inspect assignees, run a Kanban dry-run, and verify the live dispatcher lock. Do not restart gateways as part of configuration-only setup.
8. Report current disk configuration separately from runtime activation. If a gateway was already running, state that the new settings require a fresh process and do not claim live activation.

## Known pitfalls

- Do not invent keys merely because a local source function accepts a parameter. Check the live config defaults/CLI validator; unknown keys may be written but ignored.
- Do not conflate a profile's `description` metadata with a `description` key in `config.yaml`; the supported decomposer metadata is `profile.yaml`.
- Do not claim tool pruning from `toolsets` alone. Verify the effective `platform_toolsets` and the MCP sentinel semantics.
- Do not call a Kanban dry-run acceptance. It only proves what the dispatcher would do for the current board.
- Do not silently set `default_assignee` to an owner-facing profile as a convenience.
- Do not use the active gateway's process as proof that new settings are loaded. Read the process start time/lock owner and require a fresh process probe for runtime activation.
- Do not treat a profile model label as verifier independence. Independence requires separate execution and a distinct family/provider or human, plus read-only authority and a pinned candidate.
