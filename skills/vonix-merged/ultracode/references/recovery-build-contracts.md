# Recovery Build Contracts

Use this reference for bounded work spanning runtime, adapters, UI, and knowledge/docs.

## Contract checks

1. Inspect the installed CLI/API directly before coding. Record the exact invocation, flags, response shape, and failure behavior.
2. Preserve security hooks. For Hermes one-shot execution, `hermes -z PROMPT --usage-file PATH` is the core contract; do not add `--safe-mode` when the tenant trust-gate is implemented as a plugin, because safe mode disables plugins.
3. Store temporary usage/artifacts inside the tenant-scoped home, parse only an allowlisted schema, and delete temporary files in `finally` on success, timeout, non-zero exit, malformed output, and cleanup errors.
4. Do not expose stderr, provider metadata, session IDs, raw usage, credentials, or arbitrary child output in user-facing errors.

## Panel adapter pattern

Require all startup environment variables before constructing adapters. Resolve the principal through `/agent/me` immediately, then close over that immutable principal for tool registration. Build the control-plane resolver, owned-server lookup, credential resolver, audit sink, rate limiter, and tenant-scoped client factory before exposing stdio. Test missing env, principal resolution, exact tool names, dispatch, and secret-safe failure mapping with mocked service/client boundaries.

FastMCP 1.26.0 is provided by the `mcp` package as `mcp.server.fastmcp.FastMCP`; verify the installed distribution rather than assuming a separate `fastmcp` package. MCP tool calls may return `TextContent` blocks containing JSON, so tests should decode the returned text before asserting payloads.

## Verification and reporting

Run focused offline tests first, then the affected module suite, typecheck/build where applicable, and syntax/diff checks. Report exact counts and commands. Distinguish parent-verified results from self-reports. Do not claim live provider/control-plane success when no live turn was run; list packaging, credential, or integration gaps as blockers instead of inventing routes or rates.
