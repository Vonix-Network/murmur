# Default/general Hermes toolkit pruning — session reference

## Durable lessons

- Scope must be pinned before mutation. `hermes tools disable ...` without `-p <profile>` targets the default/general configuration; `hermes -p <profile> ...` targets a specialist profile. A mistaken specialist edit must be restored from its pre-change backup before reporting the general result.
- In the audited default history, whole built-in toolsets with zero calls were `computer_use`, `tts`, and `video`. `image_gen` and `x_search` had observed use and were retained. Treat this as evidence for a method, not a permanent universal list.
- MCP usage must be normalized across naming generations (`mcp_<server>_<tool>`, `mcp__<server>__<tool>`, and server aliases) before classifying a server/tool as unused. A raw prefix query can undercount or double-count.
- For an active MCP server, use a per-server `tools.include` allowlist and disable `prompts`/`resources` when not needed. In the audited Pterodactyl server, 28 of 65 native tools had historical calls; the allowlist preserved those 28 and excluded unused account/API-key/2FA/scheduling/admin operations.
- `hermes mcp test <name>` tests the native MCP server and may report all native tools even when Hermes filtering is configured. Pair it with `hermes mcp list`, YAML type/count inspection, and a fresh runtime/session verification.

## Config typing gotcha

`hermes config set mcp_servers.<name>.tools.include '<comma-separated names>'` stores a scalar string, not a YAML sequence. Hermes then renders the include value as individual characters and the filter is malformed. If the CLI cannot represent a list correctly, normalize only that node with a local YAML load/edit/write script or a carefully scoped manual edit, after taking a backup. Verify:

```python
import yaml
cfg = yaml.safe_load(open('/root/.hermes/config.yaml'))
include = cfg['mcp_servers']['<name>']['tools']['include']
assert isinstance(include, list)
print(len(include))
```

Never print credential-bearing values while inspecting the surrounding config.

## Minimal evidence/report shape

Report: target scope; backup path; zero/low-use evidence and its limits; disabled built-ins; disabled MCP servers; active MCP allowlist count; `hermes config check` result; `hermes tools list`/`hermes mcp list` result; native MCP connectivity result; sibling-profile preservation; and fresh-session/reset requirement.
