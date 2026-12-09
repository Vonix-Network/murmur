# Venary Discord console — Soft UI first-pass pattern

Use when polishing the standalone Venary Discord admin/console toward Creative Tim Soft UI Dashboard 3 without a broad rewrite.

## Safe scope

- Prefer the standalone Discord console assets first:
  - `public/discord.html`
  - `public/css/discord/console.css`
  - `public/css/discord/console-fui.css`
  - `public/js/discord/pages/*.js`
  - `public/js/discord/components/*.js`
- If the request mentions admin/panel Discord pages, also inspect admin fragments such as:
  - `public/admin-pages/discord-*.html`
  - `public/js/admin/pages/discord-*.js`
- Always start with `git status --short` because this repo often has many unrelated dirty files. Do not edit untracked/modified sibling work unless it is directly needed.
- Respect explicit “do not restart services”; perform static checks and report that no restart was done.

## Soft UI Dashboard 3 translation

A focused first pass can safely add CSS/markup patterns without changing API behavior:

- KPI cards: soft rounded tiles, large number, small contextual delta chip, icon badge on the right.
- Resource/module grid: card rows/tiles with icon badge, module/status chip, description, and footer affordance.
- Activity timeline: “Orders overview”-style right rail for AutoMod/audit/recent events.
- Help/playbook card: sidebar or right-column operational guidance with quick links.
- Shell polish: frosted topbar/sidebar, rounded active nav states, subtle shadows, cursor spotlight if already supported.
- Tables: soft separated rows, rounded row ends, progress/avatar utility classes for later use.

## Verification commands

For browser ES modules in this CommonJS package, direct `node --check file.js` reports import/export syntax errors. Use stdin module mode instead:

```bash
cd /var/www/VenaryService
node --input-type=module --check < public/js/discord/pages/overview.js
node --input-type=module --check < public/js/discord/components/rail.js
```

For CSS-only changes, at minimum check brace balance and diff whitespace:

```bash
python3 - <<'PY'
from pathlib import Path
for p in [Path('public/css/discord/console.css')]:
    text = p.read_text()
    print(f'{p}: braces {{={text.count("{")} }}={text.count("}")} balanced={text.count("{") == text.count("}")}')
PY

git diff --check -- public/css/discord/console.css public/js/discord/pages/overview.js public/js/discord/components/rail.js
```

## Reporting

Return exact changed files, a concise visual summary, and real verification command results. Also mention pre-existing dirty files that were intentionally left alone when relevant.