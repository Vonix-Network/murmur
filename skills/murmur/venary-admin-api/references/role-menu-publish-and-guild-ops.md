# Role menus, guild structure and the publish path

Use for scoped guild-role creation and existing self-serve role panels on the Venary Discord. A supplied channel may be the existing role-menu destination, not a request to create another channel. Resolve its live guild/channel identity, menu row, exact bot-authored message, and role inventory before drafting effects; preserve unrelated channels, roles and options.

## Role menu model

Two tables back the panel: `discord_role_menus` (one row per panel: channel, message id,
style, mode, title, colour, enabled) and `discord_role_menu_options` (role_id, label,
description, emoji, sort_order). The website and the admin API write the same rows; prefer
the API — it publishes and audits for you.

```text
GET    /api/admin/discord/role-menus                 -> { menus: [ { id, channel_id, message_id, options[] } ] }
PUT    /api/admin/discord/role-menus/:id             -> replaces the whole panel definition
POST   /api/admin/discord/role-menus/:id/publish     -> rebuilds/edits the live Discord message
```

- **`PUT` is replace semantics.** Send the complete `options` array; order in the array is the button order. Read the current menu, add or remove only the intended option IDs, and send every survivor in its original relative order. Snapshot the complete preimage with restricted permissions before an R3/R4 write; compare the full menu header and options before/after. The handler may delete and reinsert all option rows, so compare semantic fields rather than row IDs.
- **Removal is two effects.** Removing buttons does not delete the underlying guild roles or revoke members' assignments. Before deleting roles, identify each option's trailing role ID against a fresh guild-role inventory; stale option IDs may have no live role to delete. Query `GET /guilds/{guild_id}/roles/member-counts` for the current impact of each live role, disclose those counts, and require explicit owner authority for the member-impacting deletion. The per-role `.../roles/{role_id}/member-counts` path is not the bulk endpoint. Pin role IDs, names and counts, then recheck them immediately before **each** deletion; stop on drift rather than deleting a similarly named role. Read back the guild role list by exact ID after each `DELETE` (204 has no JSON body); never infer absence from the receipt alone. A recreated role gets a different snowflake and does not restore members' assignments, so treat deletion as R4 even with a saved role preimage.
- **`POST …/publish` attempts an edit, then falls back to sending a new message** if the edit fails. Preflight the existing message ID, channel and bot authorship; if the owner authorized only an in-place change, stop when editability is uncertain rather than assuming the publish route cannot post a replacement. Verify the resulting menu `message_id` and the exact Discord message.
- The route is not a substitute for idempotency: re-read the menu and message before retrying an uncertain response; a second insert duplicates an option, and a fallback publish may create a second message.
- Inspect the live PUT handler before constructing the body; preserve the entire current definition and order and compare the read-back semantically rather than assuming option-row IDs are stable.

## Evidence on the Discord side

Read the message components through the REST API and match the option's `role_id` in the
`custom_id` (`vrm:btn:<group>:<role_id>`), plus the label and emoji:

```python
r = GET /channels/{channel_id}/messages/{message_id}
for row in r["components"]:
    for c in row["components"]:
        c.get("label"), c.get("emoji", {}).get("name"), c.get("custom_id", "").split(":")[-1]
```

## Creating a role; create a channel only when requested

1. Check the live Venary admin/MCP operation allowlist and route handlers. Listing guild roles does not imply `POST /roles` exists. If creation is not exposed, use the Venary bot's verified in-process credential with Discord's guild-role create operation on the approved host; keep the token entirely inside that process. Do not substitute a different bot identity merely because its token can read the guild.
2. Compare guild roles by case-folded exact name before creating. Confirm the Venary bot ID, target guild, `Manage Roles`/Administrator permission, and its highest role position from its guild member roles. For Discord REST, fetch the member at `/guilds/{guild_id}/members/{bot_user_id}`; the literal `/members/@me` form is not the reliable bot lookup. Start with `permissions: "0"`, non-hoisted and non-mentionable unless the owner specifies otherwise. Verify the new role by exact ID, name, permissions and position below the bot.
3. If a channel is also explicitly requested, create it under the proven `parent_id`, supplying a verified topic where relevant; do not create or edit one just because the target panel lives in a channel.
4. **Ordering needs unique target positions when reordering is requested.** A single-role `PATCH {position}` aimed at an occupied slot may land elsewhere. Use a bulk `PATCH /guilds/{gid}/roles` covering the affected roles, then read the stack back sorted by `-position`; likewise for channel reordering. Do not reorder unrelated structure as a default side effect.
5. After a fresh menu precondition check, apply the exact option delta within Discord component limits, retain all surviving definitions and order, update through the admin route, and read back the menu. Publish only under the separately named messaging authority; then read back the exact Discord message ID and complete ordered component-ID list. For a removal, verify every targeted button is absent and every survivor remains before deleting any separately authorized guild roles. If an earlier step partially succeeds, report exact state before any retry or rollback.

## Pitfalls

- **Managed roles.** An integration-created role (`[Pack] Name`) cannot be assigned or edited
  by a bot. Leave it, and report the competing role explicitly — do not try to "fix" it with
  permission edits that will 403.
- **Stale buttons.** A panel can reference `role_id`s that were deleted; those buttons error
  for users on click. Report them as a finding instead of silently rewriting the panel.
- **Secrets.** Tokens belong in the profile `.env`; the API client reads `VENARY_ADMIN_KEY` by
  name. Never echo a minted PAT into chat or a log.
- A `200` from `publish` is transport success only; the message read-back is the acceptance.
