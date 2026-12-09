# Profile-Scoped Hermes Tool Pruning

## Why this matters

Hermes profiles are separate `HERMES_HOME` directories. A profile may have a model configured but still inherit neither the default profile's built-in tool selection nor its MCP server configuration. Use profile-scoped commands and runtime inspection when preparing a specialist profile such as SOL.

## Safe procedure

1. **Classify the change.** Removing tool schemas from one profile is normally a reversible R2 configuration mutation. It is not permission to change provider credentials, gateways, production state, or external effects.
2. **Target the profile explicitly.** Use `hermes -p <profile> ...`; do not run plain `hermes tools ...` unless the default profile is the intended target.
3. **Back up the target config.** Preserve the profile config before changing it, without printing credential values:
   ```bash
   cp --preserve=mode,timestamps \
     ~/.hermes/profiles/<profile>/config.yaml \
     ~/.hermes/profiles/<profile>/config.yaml.pre-tool-prune-$(date +%Y%m%d)
   ```
4. **Disable whole built-in toolsets first.** Prefer the supported CLI over hand-editing:
   ```bash
   hermes -p <profile> tools disable tts computer_use image_gen x_search --platform cli
   ```
   Add only capabilities that are genuinely unnecessary for the specialist's job. Keep core inspection/editing tools needed for verification.
5. **Treat MCP exposure separately.** MCP server configuration is profile-local. Inspect `hermes -p <profile> mcp list` and the target profile's `mcp_servers` block. If the profile has no MCP servers, do not disable or remove MCP servers from the default profile merely to reduce SOL's surface.
6. **Verify the resolved surface, not only the YAML.** Run both:
   ```bash
   hermes -p <profile> tools list
   HERMES_HOME="$HOME/.hermes/profiles/<profile>" python3 - <<'PY'
   from hermes_cli.config import load_config
   from hermes_cli.tools_config import _get_platform_tools
   from model_tools import get_tool_definitions
   config = load_config()
   toolsets = sorted(_get_platform_tools(config, "cli"))
   defs = get_tool_definitions(enabled_toolsets=toolsets, quiet_mode=True)
   names = sorted(d.get("function", {}).get("name") or d.get("name") or "" for d in defs)
   print("toolsets=", ",".join(toolsets))
   print("tool_count=", len(names))
   print("tools=", ",".join(names))
   PY
   ```
7. **Check absence of forbidden tools.** Assert the specialist-only exclusions are absent from the resolved definitions. A successful `tools list` alone is not enough because capability checks can further filter tools at runtime.
8. **Start a fresh session/reset.** Tool changes are snapshotted for a session; an already-running gateway or conversation keeps its cached tool surface until reset/restart.

## Default profile versus specialist profile

Do not infer usage from the default profile's tool counts. Compare the actual target profile. For example, a minimal SOL profile may legitimately have no `platform_toolsets` or `mcp_servers` initially; `_get_platform_tools` then resolves the normal built-in CLI set, while MCP tools remain absent because no servers are configured there.

## Reversal

Use the saved config backup or `hermes -p <profile> tools enable <toolset> --platform cli`, then repeat the runtime verification. Restore only the intended profile; never overwrite a sibling profile's config.

## Pitfalls

- Running `hermes tools disable ...` without `-p <profile>` edits the sticky/default target, not necessarily SOL.
- Disabling an MCP server in the default profile does not reduce a profile that has its own MCP config; conversely, a profile with no MCP config cannot use the default profile's MCP servers.
- `hermes doctor` reports general tool availability and prerequisites, not the exact active schema for every profile. Pair it with `_get_platform_tools` + `get_tool_definitions`.
- Do not delete credentials or MCP installations to reduce schema size. Tool selection is the reversible, correctly scoped layer.

## Durable evidence to report

Record the target profile, disabled toolsets, config backup path, resolved tool count, excluded-tool absence, MCP server names/count (names only), and the reset/restart requirement. Never report credential values or whole credential-bearing config files.
