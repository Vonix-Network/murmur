# Advanced MCP configuration

Source: `docs/developer/mcp-configuration.md` in `agent0ai/agent-zero`; start with `docs/guides/mcp-setup.md` for the Web UI path.

## Configuration shape

Command-based server:

```json
{
  "mcpServers": {
    "sqlite": {
      "command": "uvx",
      "args": ["mcp-server-sqlite", "--db-path", "/root/db.sqlite"]
    }
  }
}
```

URL-based server:

```json
{
  "mcpServers": {
    "external-api": {
      "url": "https://api.example.com/mcp",
      "headers": {
        "Authorization": "Bearer YOUR_API_KEY"
      }
    }
  }
}
```

## Field meanings

| Field | Meaning |
| --- | --- |
| `command` | Starts a local MCP tool from a command. |
| `args` | Arguments passed to that command. |
| `url` | Connects to an already-running MCP tool. |
| `headers` | Optional HTTP headers, often authentication. |
| `env` | Optional environment variables for command-based tools. |
| `disabled` | Temporarily turns one MCP entry off. |

Use `command` for a local process and `url` for a service already running elsewhere.

## Docker address rules

| MCP location | Address from Agent Zero |
| --- | --- |
| Host macOS/Windows | `host.docker.internal` |
| Another container | Container name on the same Docker network |
| Remote machine | Reachable HTTPS URL |
| Agent Zero container | Command-based configuration |

On Linux, `host.docker.internal` may require extra Docker setup. A shared Docker network is often simpler.

## Web UI setup and gates

1. Open `Settings`.
2. Open the `MCP/A2A` tab.
3. Find `External MCP Servers` and click `Open`.
4. Add valid JSON and click `Apply now`.
5. Check the reported name, tool count, green status, and any error text.
6. Check the active Agent Profile MCP policy; discovered tools are not automatically authorized for every profile.

## Safety

- Use only MCP packages and URLs you trust.
- Keep API keys out of screenshots, public files, and repositories.
- Prefer project secrets or environment variables.
- Remove servers that are no longer needed.
- Treat a connected tool as a new capability boundary and verify its actual permissions.

## Troubleshooting map

- No tools: validate JSON and apply again.
- Command not found: install the command where Agent Zero can run it, or switch to a URL server.
- Slow first launch: `npx` or `uvx` may be downloading a package.
- Host unreachable: check Docker networking and host address.
- Credentials fail: rotate or re-enter the credential, then restart or reapply.
