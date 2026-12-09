# MCP consolidation review from the default toolkit audit

## Observed pattern

The default Hermes setup had two custom Pterodactyl-facing MCP servers with overlapping domains but different authority scopes:

- `pterodactyl_mux`: 28 configured tools selected from 65 native tools.
- `mcpanel`: 8 configured tools selected from 100 native tools, including panel/admin capability in its native registry.

`hermes mcp test` reports native discovery, not the configured runtime allowlist. Therefore its output is evidence of server connectivity and native coverage, not evidence that all discovered tools enter the model schema.

## Decision rule

Keep client-scoped and admin/application-scoped servers separately registered when their authority boundaries differ. Consolidate shared implementation code below the MCP layer, or introduce a narrow typed read-only facade. Do not merge servers solely to reduce registration count, and do not replace typed tools with a generic action/parameters router unless its schema, authorization, and audit semantics are independently designed and tested.

## Review checklist

1. Compare configured allowlist count with native discovery count.
2. Map each overlapping tool to its authority tier and side-effect class.
3. Check whether merging would expose admin/destructive tools through a client path.
4. Measure actual runtime tool-schema count on the target platform after a fresh session/reset.
5. Prefer typed read-only composite tools for repeated workflows; preserve explicit tools for writes and destructive actions.
6. Validate each active MCP server independently, then verify the final combined schema.

## Hermes-specific evidence commands

```bash
hermes tools list
hermes mcp list
hermes mcp test <server>
hermes prompt-size --platform discord --json
```

Interpret `hermes mcp list` as the configured exposure and `hermes mcp test` as native server discovery. Tool/config changes require a fresh session or reset before judging the live model schema.
