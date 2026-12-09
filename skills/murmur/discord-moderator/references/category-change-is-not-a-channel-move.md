<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Category change is not a channel move

`category_id` (panel default or per-button override) is applied only when a ticket channel is created. Updating the stored category does not relocate existing ticket channels. IF the owner wants current open tickets under the new category, THEN PATCH those channels' `parent_id` as a separate Discord write, read back every parent, and leave the panel publish channel in place unless the owner named it. Do not republish for a category-only change.

`PUT /api/admin/discord/ticket-panels/:id` MUST merge omitted fields. The Tickets editor does not send `buttons`; a full-replace PUT would wipe the stored array. Omit or `null` `buttons` keeps the existing TEXT JSON. Session IDs and editor/deploy notes: `references/ticket-panel-category-and-editor.md`.
