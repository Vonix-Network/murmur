# Venary backend module map

_Source: `vonix/vonix-network/SKILL.md` split from staged optimization 20260702T230816Z._

`server/modules/` holds feature modules: `admin/ appeals/ auth/ discord/ donations/ features/ forum/ friends/ games/ images/ messages/ messenger/ minecraft/ notifications/ pterodactyl/ search/ setup/ social/ stats-public/ themes/ users/`. Each module typically owns its own routes + services; admin endpoints land under `/api/admin/...` (mounted by `server/modules/admin/` and the per-module admin routers like `server/modules/discord/index.js`).

### Discord module (`server/modules/discord/`)

Files: `index.js` (admin REST + bot bootstrap), `_lib.js` (helpers: `parseJson`, `renderTemplate`, `nextCounter`), `tickets.js`, `automod.js`, `custom-commands.js`, `events.js`, `leveling.js`, `logging.js`, `moderation.js`, `role-menus.js`, `scheduled.js`, `starboard.js`.

Tickets data model:
- `discord_ticket_panels` — admin-configured panels. Has a `buttons` TEXT column carrying a JSON array of button configs. Each button can override `category_id`, `staff_role_ids`, `open_message`, and (since migration 015) a `form` array of intake fields.
- `discord_tickets` — one row per opened ticket. `intake_answers` TEXT (JSON) stores submitted intake form answers.

Component routing uses `vtkt:` customId prefixes: `vtkt:open:<panelId>:<buttonIdx>`, `vtkt:close:<ticketNo>` (close immediately), `vtkt:closer:<ticketNo>` (close-with-reason → opens modal), `vtkt:intake:<panelId>:<buttonIdx>` (modal submit), `vtkt:closemodal:<ticketNo>` (modal submit). See `references/discord-tickets.md` for the full intake-form spec and JSON shape.

**Close flow is split** (operator preference, encoded 2026-06-19): close reasons are OPTIONAL. Two slash commands (`/close` instant, `/closereason` modal) and two opening-embed buttons (red **Close** instant, grey **Close with reason** modal). The modal field itself is `setRequired(false)` with no `setMinLength` — even on the reason path the user can submit blank. DM + in-channel reply + transcript all skip the "Reason" line when null instead of printing "No reason provided".

**Every ticket gets an opening embed** (not conditional on intake answers): title `Ticket #N — <button label>`, fields `Category` (resolved live from `guild.channels.fetch(categoryId).name`, shown in inline code) + `Opened by` (user mention), plus one field per intake answer when a form was used. This was the user's explicit request and matches the "admins should see at-a-glance which category/type a ticket came from" requirement.
