<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## What is not automatic

- Stored `category_id` affects **new** ticket channel create only (`parent: categoryId` in `_createTicketCore`).
- Existing open ticket channels stay in the old category until each is PATCH'd to the new `parent_id`.
- Category-only DB writes do **not** need a panel republish or Venary restart.
- The Tickets page used to expose only New / Publish / Delete. Edit now exists; it still does not send `buttons`.
