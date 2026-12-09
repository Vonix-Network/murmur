<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Admin UI deploy

- Source: `/var/www/VenaryService/admin-mui/src/pages/discord/DiscordTickets.tsx`
- Live static root: `/var/www/VenaryService/admin-mui/dist` via `admin.vonix.network`
- Stale: `/var/www/VenaryAdminMUI`, `betaadmin.vonix.network`
- Build: `VITE_USE_MOCK=0 npm run build` in `admin-mui`. Archive `dist/` first.
- Editor fields: name, panel channel, ticket category, transcript channel, title, description, open message, enabled. Select menus need an unknown-ID fallback MenuItem so a saved snowflake still renders if the channel list is incomplete.
