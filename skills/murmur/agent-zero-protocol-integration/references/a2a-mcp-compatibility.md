# A2A/MCP compatibility notes for Hermes ↔ Agent Zero

This reference records reusable protocol and verification findings. It is not a copy of either project's full documentation.

## Authoritative distinctions

Agent Zero's current connectivity guidance separates the paths this way:

- A0 CLI: let Agent Zero work on host files, shell, or browser.
- MCP: add a third-party tool or service to Agent Zero.
- A2A: let another agent talk to Agent Zero as a collaborator.

Hermes' A2A plugin also has both directions:

- Outbound client tools: `a2a_discover`, `a2a_call`, `a2a_list`, `a2a_history`, and `a2a_orchestrate`.
- Inbound platform: Agent Card plus JSON-RPC task methods.

Use the direction that matches the owner goal. Do not infer inbound MCP or A2A service activation from source presence, a healthy Web UI, or a tool catalog entry.

## Agent Zero A2A route shape

The supported Agent Zero setup flow enables A2A in Settings → MCP/A2A and exposes an exact generated connection URL. Documented examples use a tokenized route shaped like:

```text
http://<host>:<port>/a2a/t-<generated-token>
```

A project-aware route may append a project selector. The URL is credential-bearing. Treat it as a secret-bearing runtime reference, not as a value to copy into reports or examples with a real token.

Some Agent Zero releases or adapters may differ in whether they accept a bearer header, a tokenized path, a legacy Agent Card path, or the A2A v1 JSON-RPC path. Preserve the exact generated URL and verify it against the live instance; do not normalize it from memory.

## Hermes A2A client behavior

The Hermes client resolves a configured peer from `a2a_agents` or accepts a direct HTTP(S) URL. It prefers the canonical A2A v1 Agent Card path:

```text
/.well-known/agent-card.json
```

It falls back to the legacy:

```text
/.well-known/agent.json
```

The client then selects the JSON-RPC interface advertised by the card and sends a v1 JSON-RPC `SendMessage` request. A peer's card and one successful call are separate evidence gates.

Hermes config interpolation supports `${VAR}` and `${env:VAR}` references in resolved configuration. Use that capability to keep a protected token in the approved dotenv source rather than writing a literal token into `config.yaml`, but verify the target Hermes version's resolved config metadata without printing the value.

## Safe probe interpretation

| Observation | Meaning | Action |
|---|---|---|
| Root/UI HTTP 200 | Service boundary is reachable | Continue to protocol-specific discovery; do not claim readiness |
| A2A endpoint returns `403` with A2A disabled | A2A feature is off | Enable A2A through the supported A0 settings boundary; do not retry credentials |
| Agent Card returns 200 with parsed card | Protocol discovery passed | Compare identity, interface, and advertised capability to scope |
| Hermes A2A toolset appears in a tool list | Tool registration/config gate passed | Require a fresh process and a2a discovery |
| MCP initialize/list-tools passes | MCP transport and schema gate passed | Call only a bounded read-only allowlisted tool |
| One A2A task returns a reply | One user-path probe passed | Do not infer acceptance, full capability correctness, or effect authority |

## Secret-safe evidence shape

Record only:

- key name and presence/non-empty state;
- file mode and owner metadata;
- endpoint host/port and non-secret path shape;
- HTTP method, status, content type, and bounded parsed keys;
- toolset/server name and selected tool names;
- candidate/config hash when a candidate exists;
- exact blocker and owner action.

Never record:

- token values or tokenized URLs;
- raw dotenv lines or environment dumps;
- credential-bearing headers;
- full peer messages when they contain protected data;
- screenshots containing secrets.

## Official references

- Agent Zero connectivity: https://github.com/agent0ai/agent-zero/blob/main/docs/developer/connectivity.md
- Agent Zero A2A setup: https://github.com/agent0ai/agent-zero/blob/main/docs/guides/a2a-setup.md
- Agent Zero MCP setup: https://github.com/agent0ai/agent-zero/blob/main/docs/guides/mcp-setup.md
- Hermes A2A: https://hermes-agent.nousresearch.com/docs/user-guide/messaging/a2a
- Hermes MCP: https://hermes-agent.nousresearch.com/docs/user-guide/features/mcp
