# MCP servers — exact configs

_Source: `creative/frontend-design-libraries/SKILL.md` split from staged optimization 20260702T230816Z._

### 21st.dev MCP (`@21st-dev/magic`) — broadest catalog
```bash
npx @21st-dev/cli@latest install claude --api-key <YOUR_KEY>
# Also supports: cursor, windsurf, cline
```
Or manual JSON in `claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "@21st-dev/magic": {
      "command": "npx",
      "args": ["-y", "@21st-dev/magic-mcp"],
      "env": { "API_KEY": "<YOUR_KEY>" }
    }
  }
}
```

### Magic UI MCP (official)
```bash
npx @magicuidesign/cli@latest mcp install claude
# or manually in claude_desktop_config.json:
```
```json
{
  "mcpServers": {
    "magicui": {
      "command": "npx",
      "args": ["-y", "@magicuidesign/mcp"]
    }
  }
}
```

### shadcn MCP (covers ReactBits, Aceternity, Magic UI via registries)
```bash
npx shadcn@latest mcp init --client claude
```

### Aceternity community MCP
```bash
npm install -g aceternity-ui-mcp-server
# Config snippet in references/aceternity.md
```
