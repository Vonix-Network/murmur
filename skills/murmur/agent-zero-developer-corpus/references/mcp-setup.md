# MCP setup and connection checks

Source: `docs/guides/mcp-setup.md` in `agent0ai/agent-zero`.

## Before adding a server

Confirm:

- the app or service to connect;
- trust in the package or URL;
- where it runs: inside Agent Zero, on the host, or online;
- required credentials;
- whether the tool is project-specific or global.

For ordinary browsing, start with Agent Zero's built-in Browser. Use MCP when a distinct external tool or service is needed.

## Web UI path

1. Open `Settings`.
2. Open the `MCP/A2A` tab.
3. Find `External MCP Servers`.
4. Click `Open`.
5. Edit valid JSON and click `Apply now`.

Command-based example:

```json
{
  "mcpServers": {
    "chrome-devtools": {
      "command": "npx",
      "args": ["-y", "chrome-devtools-mcp@latest"]
    }
  }
}
```

## Connection evidence

After applying, inspect:

- connection name;
- tool count;
- green status;
- error text;
- active Agent Profile MCP policy.

A discovered MCP tool may still be unavailable to the current profile. Use `Edit agent -> MCPs` to inspect category defaults and individual `On`/`Off` state.

## Common server shapes

Use the advanced reference for full fields:

- command server: `command` plus `args`;
- URL server: `url` plus optional `headers`.

Do not paste real API keys into examples, screenshots, or issue reports. Prefer project secrets or environment variables.

## Docker networking

- Host macOS/Windows: `host.docker.internal`.
- Another container: its name on the same Docker network.
- Remote server: reachable HTTPS URL.
- Linux host: `host.docker.internal` may not exist by default; a shared Docker network is often cleaner.

## Troubleshooting

- No tools: validate JSON and click `Apply now` again.
- Command not found: install it where Agent Zero can execute it or switch to a URL server.
- Slow first launch: `npx` or `uvx` may be downloading.
- Host unreachable: re-check Docker networking and host address.
- Credential failure: rotate or re-enter the credential, then restart or reapply.

## Verification

Require both a green connection/tool count and a real low-risk tool call whose result matches the intended server and policy scope.
