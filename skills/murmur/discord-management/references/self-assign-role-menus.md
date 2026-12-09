# Self-assign role menus (the "pick your roles" panel)

A guild's self-assign panel is usually **one bot-authored message full of buttons**, not reactions. Read the live message before designing anything: `GET /channels/<ch>/messages/<id>` and inspect `components[].components[]`.

## What the panel actually is

- Button `custom_id` carries the role: `vrm:btn:<menu>:<role_id>`. The label/emoji are decoration; the trailing snowflake is the authority.
- The message is authored by whichever application owns the handler (`vrm:` here = the in-house Venary bot, `Vonix.Network`). Another bot cannot edit it — `PATCH` on a foreign bot's message is a 403, not a permission to work around.
- Because the panel is rebuilt by the owner application, never hand-PATCH components into it. The next publish from the app overwrites whatever you crafted, and the app's own state (DB) still disagrees with the message.

## Where the option list lives (Venary stack)

- Tables: `discord_role_menus` (one row per panel: name, channel_id, style, mode, title, description, color, enabled) and `discord_role_menu_options` (menu_id, role_id, label, description, emoji, sort_order).
- Admin API, mounted at `/api/admin/discord`:
  - `GET  /role-menus` — menus with their options
  - `POST /role-menus` — create with an `options[]` array
  - `PUT  /role-menus/:id` — replace header + **replace the whole options array** (it deletes then re-inserts, so send every option, not just the new one)
  - `POST /role-menus/:id/publish` — rebuilds the Discord message from the DB rows and returns the published menu
  - `DELETE /role-menus/:id`
- Writes need a CONFIGURE-scoped credential; reads need READ. The mutation is incomplete without the `publish` call — the DB row alone changes nothing visible.
- Prefer the existing scoped Venary admin API or an approved backend tool over hand-editing components; the website and the API write the same rows. Inspect the live route and handler before a write. Publish may try an in-place edit then fall back to a new message; check the resulting message ID and reconcile a replacement explicitly rather than assuming it could not post.

## Role hygiene before adding an option

- `managed: true` roles are owned by an integration (a `[TAG] Pack` role next to the human-made ones is the classic case). Bots cannot assign, edit, or reorder them. Create a normal role for the menu option and leave the managed one alone; report it rather than trying to repurpose it.
- Match the sibling server roles when creating one: no permissions (`permissions: "0"`), color `0`, `hoist: false`, `mentionable: false`, name = the pack's short name. Consistency here is what makes the panel look maintained.
- **Positioning a role needs a bulk PATCH.** `PATCH /guilds/<g>/roles/<id>` with `{"position": N}` answers 200 and leaves the role at the bottom when `N` is already occupied (new roles start at position 1). Reorder with the array form — `PATCH /guilds/<g>/roles` body `[{"id": new, "position": 10}, {"id": neighbour, "position": 11}]` — then re-read the sorted role list. The new role must stay below the bot's own highest role or it becomes unmanageable by that bot.
- The channel that hosts server discussion follows the same rule: a channel created with a `parent_id` lands after its siblings inside the category, so place it with `PATCH /guilds/<g>/channels` body `[{"id": ch, "position": N}, {"id": next, "position": N+1}]` and verify by listing the category in position order.
- Audit stale options while you are in there: every button's trailing role ID should resolve. A deleted role leaves a button that errors when clicked; report stale options, do not silently delete them. When asked to remove a named role, clarify whether that means the button, the guild role, or both. Confirm exact option IDs and live guild-role IDs separately: an option may refer to a role that no longer exists. Before a member-impacting guild-role deletion, read the bulk role/member-count map, disclose counts and obtain exact owner authorization. First save a restricted complete preimage, then remove the button via a complete menu PUT preserving all survivors and order; publish and read back the same message ID and full ordered component list (the publisher may fall back to a new message); only then delete separately authorized live roles after fresh ID/name/count checks before each deletion. Read the role inventory after each 204 response to prove absence. A new role cannot recover the deleted snowflake or members' assignments, so the preimage is evidence rather than an automatic rollback.

## Verification

1. Read the panel message back and assert the new button exists with the intended `custom_id` role id.
2. Assert the operator's own authoritative read agrees (DB rows via `GET /role-menus`, message components via the channel).
3. Do not claim "members can now pick it" from a successful publish — clicking is the user path, and the role must be below the bot's own highest role or the toggle silently fails at click time.
