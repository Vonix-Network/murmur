# 21st.dev

## What it is
21st.dev is an AI-first UI component marketplace and registry positioned as "Infrastructure and UI building blocks for the agentic internet." It pairs a community-driven, shadcn-compatible component registry with **Magic** — a hosted AI agent that generates production-ready React/Tailwind components from natural-language prompts directly inside your IDE. Backed by Y Combinator.

## Tech stack
- React + TypeScript
- Tailwind CSS
- shadcn/ui-compatible registry (`shadcn` CLI consumes its component JSON)
- Components ship with their dependencies (Radix, lucide-react, motion/framer-motion, etc. depending on author)

## Install / setup (exact CLI command from docs)
Magic MCP install (recommended, one-shot per IDE) — from the official `@21st-dev/magic-mcp` README:
```bash
npx @21st-dev/cli@latest install <client> --api-key <key>
```
Supported clients: `cursor`, `windsurf`, `cline`, `claude`.

Individual components are added via the standard shadcn CLI against the 21st registry (e.g. `npx shadcn@latest add "https://21st.dev/r/<author>/<component>"`).

## MCP server (if any — install + config snippet)
**✅ MCP AVAILABLE — this is the flagship feature.** Server name: `@21st-dev/magic` (a.k.a. "Magic MCP" / "Magic Component Platform").

Manual MCP config (verbatim from README):
```json
{
  "mcpServers": {
    "@21st-dev/magic": {
      "command": "npx",
      "args": ["-y", "@21st-dev/magic@latest", "API_KEY=\"your...\""]
    }
  }
}
```
Config file locations: `~/.cursor/mcp.json`, `~/.codeium/windsurf/mcp_config.json`, `~/.cline/mcp_config.json`, `~/.claude/mcp_config.json`.

VS Code variant uses `env: { API_KEY: "***" }`. API key from https://21st.dev/magic/console.

Magic exposes three tools (verified on /magic page):
- **Inspiration Search** (Free) — semantic search across the component registry.
- **SVG Icon Search** (Free) — brand/logo search powered by svgl.
- **Magic Generate** (Pro, $20/mo) — generates 5 polished UI variants; user picks one in browser, code is sent back to the agent.

Slash command in IDE: `/ui <description>`.

## Component inventory (grouped list)
Verbatim category counts from /community/components sidebar:

**Marketing Blocks**: Announcements (10), Backgrounds (33), Borders (12), Calls to Action (34), Clients (16), Comparisons (6), Docks (6), Features (36), Footers (14), Heroes (73), Hooks (31), Images (26), Maps (2), Navigation Menus (11), Pricing Sections (17), Scroll Areas (24), Shaders (15), Testimonials (15), Texts (58), Videos (9).

**UI Components**: Accordions (40), AI Chats (30), Alerts (23), Avatars (17), Badges (25), Buttons (130), Calendars (34), Cards (79), Carousels (16), Checkboxes (19), Date Pickers (12), Dialogs/Modals (37), Dropdowns (25), Empty States (1), File Trees (2), File Uploads (7), Forms (23), Icons (10), Inputs (102), Links (13), Menus (18), Notifications (5), Numbers (18), Paginations (20), Popovers (23), Radio Groups (22), Selects (62), Sidebars (10), Sign Ins (4), Sign ups (4), Sliders (45), Spinner Loaders (21), Tables (30), Tabs (38), Tags (6), Text Areas (22), Toasts (2), Toggles (12), Tooltips (28).

Also: Featured, Newest, Best of the Week, Themes, Top Authors sections.

## 3 representative code snippets (verbatim from docs/registry)

**1. Magic MCP — manual config (from official README):**
```json
{
  "mcpServers": {
    "@21st-dev/magic": {
      "command": "npx",
      "args": ["-y", "@21st-dev/magic@latest", "API_KEY=\"your...\""]
    }
  }
}
```

**2. Magic MCP — CLI install (from official README):**
```bash
npx @21st-dev/cli@latest install <client> --api-key <key>
```

**3. VS Code `.vscode/mcp.json` (verbatim from README):**
```json
{
  "inputs": [
    {
      "type": "promptString",
      "id": "apiKey",
      "description": "21st.dev Magic API Key",
      "password": true
    }
  ],
  "servers": {
    "@21st-dev/magic": {
      "command": "npx",
      "args": ["-y", "@21st-dev/magic@latest"],
      "env": {
        "API_KEY": "***"
      }
    }
  }
}
```

(Per-component source snippets are exposed only via the shadcn `add` URL per author/component; the generic `/r/<name>.json` endpoint 404s — unverified for a non-namespaced path.)

## Aesthetic notes
Wide stylistic range because it is community-curated. Heavy on modern SaaS/landing-page aesthetics: gradient heroes, glassmorphism, animated backgrounds, shaders, dock-style navs, AI-chat UIs. Quality varies by author; "Featured" and "Best of the Week" surface the polished entries. Dark-mode-first feel on the marketplace itself.

## License & attribution
Per-component licensing — each author publishes under their chosen terms. The Magic MCP source repo (`serafimcloud/21st` / `21st-dev/magic-mcp`) is on GitHub; users own the generated component code ("Full Ownership" is an advertised feature). Magic Generate (the AI variant generator) is a paid product. Revenue sharing is offered to component authors.

## When to reach for it (vs ReactBits/MagicUI/Aceternity)
- **Reach for 21st.dev** when you want the AI agent to *discover and drop in* a component during a prompt-driven workflow inside Cursor/Windsurf/Claude Code/VS Code — the MCP is the moat. Also best when you want broad coverage of marketing blocks and SaaS UI patterns from a community marketplace rather than a single author's voice.
- **Prefer MagicUI/Aceternity** for cohesive, opinionated, animation-forward libraries with a consistent visual identity.
- **Prefer ReactBits** for hand-picked, GSAP/Three.js-heavy hero/interaction components curated by a single team.

## URLs
- Homepage: https://21st.dev
- Components: https://21st.dev/community/components
- Magic landing: https://21st.dev/magic
- Magic Console (API keys): https://21st.dev/magic/console
- MCP README: https://github.com/21st-dev/magic-mcp
- Main repo: https://github.com/serafimcloud/21st
