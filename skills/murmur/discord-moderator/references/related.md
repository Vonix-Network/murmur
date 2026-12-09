<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Related

- Ticket-panel one-off/reusable procedure: `references/ticket-panels.md`
- Console theming / CSP-safe component import: `references/console-theming-and-csp-assets.md`
- Category change + existing-channel move + Tickets editor: `references/ticket-panel-category-and-editor.md`
- Stack / nginx / secrets: `vonix-network`
- SaaS panel port of features: `discord-panel-dev` (+ product-boundary)
- Admin API for HTTP surfaces: `venary-admin-api`
- Nyx / public support: `nyx-management` / `veltbot-knowledge-ops`

# Admin console surfaces over the bot's Postgres

Depth for building or auditing a web console that reads and writes the bot's
`discord_*` tables. SKILL.md carries the always-on rules; this file carries the
layout, the JSON-column write pattern, and the chart-shaping recipe.
