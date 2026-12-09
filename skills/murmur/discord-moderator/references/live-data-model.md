<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Live data model

- Authoritative roster: `venary_beta.mc_servers`
- Ticket surface: `discord_ticket_panels.buttons` JSON, target row identified by the live panel inspection
- React-role surface: `discord_role_menus` plus `discord_role_menu_options`, target menu identified by the live menu inspection
- Runtime publishers: `tickets.publishPanel(panelId)` and `roleMenus.publish(menuId)`
- Admin API routes: `POST /api/admin/discord/ticket-panels/:id/publish` and `POST /api/admin/discord/role-menus/:id/publish`
