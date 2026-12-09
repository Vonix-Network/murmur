# Architecture and authority

Source: `docs/developer/architecture.md` in `agent0ai/agent-zero`.

## What this topic establishes

- The local architecture page is intentionally a short handoff.
- DeepWiki is the source-linked architecture guide for the agent loop, message flow, Web UI internals, plugin discovery/lifecycle, projects, memory, tools, scheduler internals, backend APIs, WebSockets, deployment, and runtime structure.
- Exact behavior belongs to the current source revision being changed or operated.

## Practical starting-point map

| Goal | Start with |
| --- | --- |
| Install or update | `docs/setup/installation.md` |
| Learn Web UI behavior | `docs/guides/usage.md` |
| Isolate files, memory, secrets, and instructions | `docs/guides/projects.md` |
| Use browser surface | `docs/guides/browser.md` |
| Connect host files or shell | `docs/guides/a0-cli-connector.md` |
| Build a plugin | `docs/developer/plugins.md` and `docs/guides/create-plugin.md` |
| Build an extension | `docs/developer/extensions.md` |
| Configure MCP | `docs/developer/mcp-configuration.md` and `docs/guides/mcp-setup.md` |

## Developer workflow

1. State the behavior or integration boundary being changed.
2. Load the narrow local guide for the boundary.
3. Read the matching DeepWiki source-linked explanation when internals matter.
4. Inspect the current repository source before editing; do not infer contracts from a stale page.
5. Identify the smallest change surface and its trust boundary.
6. Run focused deterministic tests plus the relevant runtime path.
7. Verify the exact candidate against current source and observed behavior.

## Boundary rules

- A documentation handoff is not an architecture proof.
- A DeepWiki explanation is not a substitute for inspecting the pinned source candidate.
- A running service is not proof that every backend, Web UI, WebSocket, plugin, or scheduler path is healthy.
- Keep user-facing behavior in the relevant practical guide; keep source-linked internals in the architecture authority.

## Questions this reference answers

- Where should an Agent Zero implementation investigation start?
- Which source is authoritative for exact behavior?
- When should a local plugin, extension, project, MCP, or host connector be investigated?
- What evidence is required before calling a core behavior change complete?
