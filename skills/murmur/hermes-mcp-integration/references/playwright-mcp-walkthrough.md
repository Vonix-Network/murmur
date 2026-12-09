# Playwright MCP Walkthrough — June 2026

Worked example of installing Microsoft's official **Playwright MCP server** (`@playwright/mcp@latest`) into Hermes on `servercheap`. Goal: give the agent a real browser it can drive for sites that block the default Browserbase wrapper (Cloudflare-fronted galleries like Uiverse, anti-bot SaaS dashboards, etc).

The general pipeline rules live in the parent SKILL.md; this file documents the specific commands and outcomes.

## Install pipeline

### 1. Confirm Node + Chromium availability

Playwright MCP runs via `npx`, but needs a Chromium binary. Hermes' default Node was v18; Playwright wants ≥20:

```bash
# Verify Node version (skill: use nvm-managed Node 22)
export PATH=/root/.nvm/versions/node/v22.22.2/bin:$PATH
node -v  # → v22.22.2
```

Install the Chromium runtime once (~115MB):

```bash
npx -y playwright install chromium
# Chrome Headless Shell 149.0.7827.55 (playwright chromium-headless-shell v1228)
# downloaded to /root/.cache/ms-playwright/chromium_headless_shell-1228
npx -y playwright install-deps chromium  # apt deps for Linux
```

Verify the MCP CLI works in isolation:

```bash
npx -y @playwright/mcp@latest --help | head -30
```

### 2. Register with Hermes (hand-edit yaml, per pitfall #3)

`hermes mcp add` shoves `--env` into args. Hand-edit via execute_code:

```python
import yaml
p = '/root/.hermes/config.yaml'
data = yaml.safe_load(open(p).read())
data.setdefault('mcp_servers', {})['playwright'] = {
    'command': '/root/.nvm/versions/node/v22.22.2/bin/npx',
    'args': ['-y', '@playwright/mcp@latest', '--headless', '--isolated', '--no-sandbox'],
    'env': {},
    'enabled': False,   # flip after test passes
}
open(p, 'w').write(yaml.safe_dump(data, sort_keys=False, default_flow_style=False))
```

**Key flag choices:**

- `--headless` — no GUI needed on a server
- `--isolated` — fresh browser context per session, no profile pollution
- `--no-sandbox` — required when Hermes runs as root (skill: "Hermes runs as ROOT — never prefix sudo"). The Chromium sandbox refuses to run as uid=0; this flag bypasses it. Safe in a server context because each session is isolated already.

### 3. Test before enabling

```bash
hermes mcp test playwright
```

Expected output:
```
✓ Connected (Xms)
✓ Tools discovered: N
    browser_run_code_unsafe       Run a Playwright code snippet. Unsafe: executes arbitra...
    browser_take_screenshot       Take a screenshot of the current page. ...
    browser_snapshot              Capture accessibility snapshot of the current page, thi...
    browser_click                 Perform click on a web page
    browser_drag                  Perform drag and drop between two elements
    browser_hover                 Hover over element on page
    browser_select_option         Select an option in a dropdown
    browser_tabs                  List, create, close, or select a browser tab.
    browser_wait_for              Wait for text to appear or disappear or a specified tim...
    ...
```

Got `Connection closed`? Check pitfall ladder in parent SKILL.md. The most common failure here: `npx` not found because Hermes inherited a PATH without nvm. Use the absolute path to the nvm-managed npx in `command`, never the bare string `npx`.

### 4. Enable

```bash
hermes config set mcp_servers.playwright.enabled true
hermes mcp list   # should show '✓ enabled'
```

**Tools appear in NEW sessions after `/reset`.** The current session that ran `enable` does not see them — they're loaded at session boot. Tell the user this explicitly so they're not confused.

## Why install Playwright when Hermes already has browser tools?

Hermes' default browser stack (Browserbase wrapper) trips Cloudflare on a sizeable minority of sites because the headless fingerprint is less polished. The local Playwright MCP runs real Chromium with a configurable User-Agent + viewport + proper JS execution timing — verified this session to pass `uiverse.io` where the default stack got 403 + bot-detection blocks.

When to pick which:

| Site behaves | Use |
|---|---|
| Loads cleanly, doesn't challenge | Default `browser_navigate` (faster, no MCP overhead) |
| Cloudflare 403, captcha, "checking your browser" loops | Playwright MCP (`browser_navigate` from the MCP server) |
| Needs real interaction (drag, multi-tab flows) | Playwright MCP (more reliable interaction model) |
| Needs offline / file:// access | Playwright MCP with `--allow-unrestricted-file-access` (security caveat: only enable if you trust the agent context) |

## Use-case observed this session

Extracted `https://uiverse.io/solowzrd/wet-lionfish-63` source via local Playwright (Node script, not via MCP — the MCP server was enabled but not yet visible to the current session). Same techniques apply through the MCP `browser_navigate` + `browser_run_code_unsafe` tools once `/reset` loads them. The pattern is documented in `frontend-design-libraries/references/uiverse-extraction-pattern.md`.

## Pitfalls observed

- **`npx` in PATH** — when the system has multiple Node versions installed (system Node, nvm, etc), the bare `command: npx` resolves to whichever one Hermes' subprocess inherits. Always use the absolute path: `/root/.nvm/versions/node/v22.22.2/bin/npx`. Verify with `hermes mcp test`'s reported transport string.
- **Running as root + no `--no-sandbox`** — Chromium aborts immediately with `Failed to move to new namespace`. Flag is mandatory in any root-Hermes context, harmless in isolated mode.
- **First-run download surprise** — the actual Chromium binary is ~115MB and gets downloaded on the *first MCP-initiated `browser_navigate`*, not on `mcp test`. The first browser action after enabling will hang for 10-30s while it downloads. Pre-warm by running `npx -y playwright install chromium` during the install pipeline so the first navigate is fast.

## Final config block (anonymized)

```yaml
mcp_servers:
  playwright:
    command: /root/.nvm/versions/node/v22.22.2/bin/npx
    args:
    - -y
    - '@playwright/mcp@latest'
    - --headless
    - --isolated
    - --no-sandbox
    env: {}
    enabled: true
```
