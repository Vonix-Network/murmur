<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Ticket panel operations

For a bounded request to add or change a visible option on the live Venary ticket panel, use the class workflow in `references/ticket-panels.md`. The durable rule is: inspect the single live `discord_ticket_panels` row first; back up the complete `buttons` array; preserve existing entries structurally and in order; validate against `normalizeButtonsForStorage` and Discord's 25-button/5-field caps; update only the pinned panel row through peer-auth Postgres; read back exact candidate equality; then republish through the authenticated admin endpoint only under the owner's explicit effect authority. A database write alone does not update the visible Discord message, and an HTTP 200 from publish is not visual/read-back proof. No Venary restart is required for a panel JSON change because ticket interactions read the panel configuration fresh.

Keep acceptance separate from external effect authority. Record the panel id, channel/message metadata, before/after counts, rollback artifact, exact candidate digest, publish response, and post-publish message identity without exposing credentials or ticket contents. If the existing message cannot be edited, the runtime falls back to sending a new panel message and stores its new message id; treat that as a distinct external outcome.

### Category vs existing channels

`category_id` on the panel (or a button override) is used only at create time: `btnCfg.category_id || p.category_id`. Changing the stored category does **not** move existing ticket channels. IF the owner also wants current open tickets under the new category, THEN treat that as a separate Discord parent write: PATCH each open ticket channel's `parent_id`, read back every parent, and do **not** move the panel publish channel unless the owner named it. Closed tickets stay put unless separately authorized.

Do not republish the Discord panel message for a category-only change; visible buttons are unchanged. `buttons` is a TEXT JSON column — do not `jsonb_typeof` it.

### Admin editor and merge-safe PUT

The live Tickets page is `admin-mui/src/pages/discord/DiscordTickets.tsx` on `admin.vonix.network` (`admin-mui/dist`). Stale AGENTS.md paths (`/var/www/VenaryAdminMUI`, `betaadmin`) are not the live root. The page has an Edit dialog for name, panel channel, ticket category, transcript channel, title, description, open message, and enabled. It does not send `buttons`.

`PUT /api/admin/discord/ticket-panels/:id` MUST merge omitted fields against the existing row. Omit or `null` `buttons` keeps the stored array; only an explicit array replaces it. The old full-replace PUT would wipe all buttons if the editor omitted them. A Venary restart is required after that handler change; it is not required for a DB-only category write.

Category-change and existing-channel-move procedure lives in `references/ticket-panels.md`. Session IDs and read-back from the 2026-08-16 move: `references/ticket-panel-category-and-editor.md`.
