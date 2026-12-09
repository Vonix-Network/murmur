<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Query trap

`discord_ticket_panels.buttons` is TEXT, not jsonb. `jsonb_typeof(buttons)` fails. Export to a file, then `json.loads`.

# Live Venary ticket-panel change workflow

Use for bounded changes to the in-house Venary Discord ticket panel stored in `venary_beta.discord_ticket_panels`. This is for the internal Venary bot, not Discord Panel SaaS.
