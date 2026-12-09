<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Validation gates

- Ticket buttons: normalize using the same limits as `normalizeButtonsForStorage` in `server/modules/discord/index.js`; maximum 25 buttons, label ≤80, emoji ≤32, valid button color, and maximum 5 modal fields.
- Role menu: verify the menu style/mode and Discord component limits. Button-style menus are capped at 25 options; select menus are also capped at 25 options.
- Parity: every authoritative server has exactly one intended ticket entry and one proven role mapping; no duplicate server IDs; unrelated options remain unchanged.
- Effect: database read-back proves stored candidate equality only. Each publish must be treated as a separate external Discord effect with its own response and message-identity/read-back evidence.
