# Bounded multi-action MCP wrapper pattern

Use this pattern when one upstream MCP tool must be invoked repeatedly for a set of independent actions and reducing model round-trips is valuable. For a full management surface, generalize the wrapper into a typed allowlisted operation registry over the authoritative management router; do not turn it into an arbitrary HTTP or tool multiplexer.

## Contract

- Add a **local convenience tool** rather than changing the upstream tool's authorization contract.
- Keep the batch schema explicit: required `actions` array, bounded maximum (20 in the validated Discord implementation), and per-action `arguments` object.
- Restrict the wrapper to the intended upstream tool (`discord_send_channel` in the validated implementation); do not create an arbitrary tool-execution multiplexer.
- Execute sequentially in input order by default. This preserves audit ordering and avoids rate-limit/concurrency surprises.
- Fail fast on the first upstream error and return structured results: requested count, completed count, stopped-on-error, and per-action result/error.
- Validate the entire batch shape before making any remote call.
- Redact credentials and token-like material from propagated error text.

## Implementation shape

1. Define the synthetic tool in the local catalog so `tools/list` exposes it even when upstream discovery is offline.
2. Dispatch the synthetic name locally in `tools/call`; ordinary names continue to use the existing remote call path.
3. Implement a bounded helper around the existing `callToolRemote` function.
4. Keep the remote endpoint and authorization headers unchanged; the wrapper should not add a second credential or bypass server-side permission/audit checks.
5. Add offline tests with a mocked `fetch` that prove ordering, fail-fast behavior, validation-before-network, and error redaction.
6. Run syntax checks, the package test suite, offline handshake, and offline `tools/list` read-back.

## Management operation-registry extension

When the owner requests full Discord management rather than send-only batching:

1. Inventory the authoritative server-side Discord router and record every current method/path before editing the wrapper.
2. Represent each operation as a named registry entry with fixed method/path, allowed path parameters, allowed query keys, body allowance, and a destructive/external confirmation flag.
3. Build requests from `{ operation, params, query, body, confirm }`; reject unknown operations, unknown query keys, missing path parameters, malformed objects, and unconfirmed sharp edges before network I/O.
4. Expose both a single-operation tool and a bounded heterogeneous batch tool. Keep a compatibility alias only if it points at the generalized batch contract.
5. Preserve the upstream auth, PAT scope, permission, audit, reauth, rate-limit, and kill-switch boundaries. Local confirmation is only an early guardrail; it is not effect authority.
6. Test route coverage against the live source inventory, request construction, negative validation, ordered fail-fast behavior, explicit continue-on-error behavior, and offline MCP schema discovery.

The wrapper's base URL must match the actual server mount. If legacy MCP routes and admin-management routes differ, document and test the path split instead of assuming `/mcp` is the management base.


```json
{
  "name": "discord_batch_send",
  "arguments": {
    "actions": [
      {"arguments": {"channel_id": "<channel>", "content": "<message 1>"}},
      {"arguments": {"channel_id": "<channel>", "content": "<message 2>"}}
    ]
  }
}
```

## Pitfalls

- A batch wrapper does **not** make multiple effects atomic. Earlier actions may succeed before a later action fails; report partial completion clearly.
- A generic `batch_call` or arbitrary URL proxy is not full management: it bypasses typed route coverage, makes destructive review ambiguous, and weakens authorization reasoning.
- Do not infer the management endpoint from the old MCP endpoint name. Read the server mount and probe route shape read-only; a 401 proves only that authentication is present, not that authenticated management works.
- Do not mark every mutating operation destructive solely by HTTP verb if the contract distinguishes safe configuration writes; classify externally visible and irreversible actions explicitly, then keep server permissions authoritative.

- Do not use `Promise.all` by default for messaging or other ordered/audited effects.
- Do not expose the wrapper as an unrestricted `batch_call` that accepts arbitrary remote tool names.
- Do not claim production availability from source tests or a local handshake. Verify profile wiring, process activation, live `initialize`/`tools/list`, and one safe read-only call separately.
- Adding a local tool can make offline discovery return only the synthetic tool; integration tests should also cover the normal upstream-discovery merge path when available.
- Test mocks that replace global `fetch` must keep the replacement installed until the imported client has completed its calls; restore it after each test.

## Validated evidence

The Discord implementation was exercised with Node syntax checks, three offline batch tests, an offline MCP handshake, and an offline `tools/list` probe. It was kept candidate-only; no production restart, deployment, or Discord message was performed. The live admin-MCP endpoint was not treated as verified because an unauthenticated probe returned 401.
