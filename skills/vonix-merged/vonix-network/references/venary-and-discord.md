# Venary and Discord branch

Use for Venary backend/admin/disadmin/social/messenger, Discord OAuth/tickets/embeds/trust gates, or admin-card delivery. Keep tenant/user/admin authority distinct; use `venary-admin-api` for protected admin endpoint calls and the Discord-specific skills for message formatting/delivery.

Verify the actual route, authentication boundary, active source tree, and downstream read-back. Do not infer live behavior from a UI label, old vhost, source presence, or a historical service map. Keep tokens, OAuth secrets, webhook values, and private message contents out of logged G0I.

Detailed branches: `references/venary-backend-module-map.md`, `references/admin-auth-and-mcp.md`, `references/discord-trust-gate.md`, `references/discord-embeds-via-venary.md`, `references/discord-oauth-and-xp.md`, and `references/agent-admin-audit-and-health-cards.md`.
