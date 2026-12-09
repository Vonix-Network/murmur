# A2A server setup and delegation boundary

Source: `docs/guides/a2a-setup.md` in `agent0ai/agent-zero`.

## Purpose

A2A (Agent-to-Agent) lets Agent Zero instances communicate through FastA2A for distributed workflows, isolated project contexts, long-running collaboration, and project-specific delegation.

Use A2A when another agent's reasoning and conversation are needed. Use MCP when only tool/function access is needed.

## Enable in the Web UI

1. Open `Settings`.
2. Navigate to `MCP/A2A`.
3. Open `A0 A2A Server`.
4. Turn on `Enable A2A server`.
5. Open `connection example`.
6. Record the generated API token, connection URL, and optional project selector.
7. Click `Save`.

## URL forms

Basic:

```text
http://YOUR_HOST:PORT/a2a/t-YOUR_API_TOKEN
```

Project-specific:

```text
http://YOUR_HOST:PORT/a2a/t-YOUR_API_TOKEN/p-PROJECT_NAME
```

A project URL runs conversations in that project's context and exposes its project-specific resources and knowledge. Project names are case-sensitive.

## Security rules

- Treat the API token as full access to the instance.
- Use HTTPS for production communication.
- Restrict endpoint access with firewalls or reverse proxies.
- Changing Agent Zero credentials changes the API token and invalidates existing connection URLs.
- Never publish real tokens in examples or issue reports.

## Docker networking

- Same host: `host.docker.internal:PORT` on macOS/Windows or container networking on Linux.
- Different hosts: target public IP or domain.
- Confirm the target port is exposed and reachable.

## Low-risk connectivity test

Invoke the documented test through the `terminal` tool only with a disposable token and non-sensitive message:

```bash
curl -X POST http://localhost:8080/a2a/t-YOUR_TOKEN \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello from another agent"}'
```

The response proves transport and endpoint handling only; it does not prove project authorization or safe delegation.

## Troubleshooting

- Connection refused: enable the server, confirm the instance is running, and check firewall/port access.
- Invalid token: generate a new connection URL after credential changes.
- Project not found: verify exact case and existence of the target project.
