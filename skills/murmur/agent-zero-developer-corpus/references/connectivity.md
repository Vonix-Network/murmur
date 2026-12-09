# Connectivity choices and external API surface

Source: `docs/developer/connectivity.md` in `agent0ai/agent-zero`.

## Choose the connection surface

| Need | Use |
| --- | --- |
| Host files, shell, or host browser | A0 CLI Connector |
| Third-party tools or services | MCP |
| Another agent as collaborator | A2A |
| One workflow against an external service | API Integration |
| API, MCP, or A2A internals | DeepWiki plus current source |

Use the narrowest surface that satisfies the requirement. Do not turn a one-workflow API call into a general MCP or A2A integration without a reason.

## External API basics

- Find the API token in Agent Zero at `Settings > External Services`.
- The documented external endpoints include:
  - `POST /api_message` — send a message.
  - `GET/POST /api_log_get` — read chat logs.
  - `POST /api_terminate_chat` — stop a running chat.
  - `POST /api_reset_chat` — reset a chat.
  - `POST /api_files_get` — retrieve files.
- External API calls use the `X-API-KEY` header.
- The local guide intentionally does not define exact request/response schemas. Inspect the current source or matching DeepWiki page before writing a client.

## MCP versus A2A

- MCP exposes tools from another app or service to Agent Zero.
- A2A lets another agent communicate with an Agent Zero instance as a collaborator.
- Both can use the same instance and can be project-aware when configured that way.

## Implementation sequence

1. Write down the required capability and whether it is a tool call, agent conversation, or single workflow.
2. Choose A0 CLI, MCP, A2A, or external API using the table above.
3. Identify where the remote process runs and which credentials are required.
4. Load the matching setup reference before writing configuration.
5. Keep tokens in settings, project secrets, or environment variables; never paste real credentials into public examples.
6. Verify transport, authentication, policy scope, project context, and the actual result separately.
7. Pin the current source revision when exact endpoint or protocol behavior matters.

## Pitfalls

- A valid token proves identity, not authorization scope or safe data handling.
- A green connection proves transport only; it does not prove the expected tool, project policy, or endpoint semantics.
- Do not invent request bodies from endpoint names. The local docs explicitly defer exact schemas to source/DeepWiki.
