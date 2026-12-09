<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## 3. Style gates

- Exactly one separator per name, and it must be the exact codepoint the rest of the
  guild already uses. Confirm against the live production generator rather than assuming:
  `server/modules/discord/tickets.js` builds `🎟️┃<n>-<user>` with **U+2503 HEAVY
  VERTICAL BAR**. Reject ASCII `|` `0x7C`, `U+2223`, `U+FF5C`, and `U+01C0`.
- One pictograph before the separator; the check should accept a trailing `U+FE0F`
  variation selector (emoji presentation) and reject a second symbol.
- Name length ≤100 characters. Names beyond ~25 characters also truncate badly in the
  Discord sidebar, so keep working names short.
- No two channels may share a name inside the same parent, and category names must be
  unique across the guild. Check the postimage namespace, not just the new names.
- Slug-shaped text channels read best and keep existing deep links/pasted references
  recognizable; changing only the emoji prefix and separator avoids churn in a channel's
  slug characters.
