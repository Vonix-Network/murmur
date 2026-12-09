# Discord admin-guide embeds via Venary

Use this reference when the user asks to post a detailed guide, SOP, or staff-facing documentation into a Vonix Discord channel as an embed.

## Workflow

1. **Ground the guide before drafting.** For plugin/admin guides, check the live upstream docs first and, when the guide mentions Vonix-specific behavior, verify the relevant local source/config too.
   - Example from the LuckPerms guide session: use LuckPerms official wiki/raw markdown for commands, web editor, meta/prefixes; verify VSU prefix parsing in `Vonix-Server-Utilities-Architechtury` source.
2. **Prefer one rich embed, but validate Discord limits before sending.** Count title + description + footer + field names + field values; keep total under Discord's 6000-char embed limit and each field value under 1024 chars. Split into multiple embeds only if needed.
3. **Use tmpfile JSON + PAT-backed Venary endpoint.** Do not post staff guides via plain `send_message`; route through `POST /api/admin/discord/send` so the Venary bot is the official Vonix voice.
4. **Verify the response.** Expect `HTTP 200 {"ok":true}`. Report that in the final.

## LuckPerms + VSU prefix gotchas

- LuckPerms commands generally use `/lp ...` in-game and `lp ...` from console. Proxy-specific variants are `/lpb` for BungeeCord and `/lpv` for Velocity.
- LuckPerms web editor sessions are created by `/lp editor`, `/lp editor groups`, `/lp group <group> editor`, or `/lp user <user> editor`. Changes are not live until the generated apply command is run back in-game/console.
- For VSU chat formatting, prefer legacy ampersand color codes and hex strings: `&c`, `&d`, `&r`, `&#FFD700`. Do **not** tell admins to paste raw `§` in ordinary commands.
- Always quote prefixes with spaces, include `&r`, and usually end with a trailing space: `/lp group admin meta setprefix 100 "&c[Admin]&r "`.
- Useful VSU nodes observed in source include: `vsu.mod.ban`, `vsu.mod.mute`, `vsu.mod.kick`, `vsu.mod.warn`, `vsu.bypass.mute`, `vsu.admin.manage`, `vsu.admin.teleport`, `vsu.admin.gamemode`, `vsu.admin.fly`, `vsu.admin.god`, `vsu.admin.heal`, `vsu.admin.vanish`, `vsu.admin.world`, `vsu.admin.warp`, `vsu.admin.setspawn`, `vsu.admin.broadcast`, `vsu.admin.lag`, `vsu.admin.peek`, `vsu.admin.smite`, plus player utility nodes under `vsu.command.*`.

## Embed content structure that worked

- Title: concise guide name.
- Description: what the guide is for + command target notes.
- Fields:
  1. Create/inspect groups.
  2. Parent hierarchy/inheritance.
  3. Give/remove permissions.
  4. Prefix format and examples.
  5. Web GUI workflow.
  6. Contexts + temporary access.
  7. Vonix/VSU node map.
  8. Debug checklist.
  9. Golden rules.
- Footer: cite the online docs and local source review.
