<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Merge-safe PUT (required)

`PUT /api/admin/discord/ticket-panels/:id` in `server/modules/discord/index.js` MUST load the existing row and keep omitted fields, especially `buttons`. Omit or `null` `buttons` keeps the stored TEXT JSON. An explicit array replaces it. A full-replace PUT from the new editor would have wiped all 11 buttons.

Restart `venary` after that handler change. Do not restart for a DB-only `category_id` write.
