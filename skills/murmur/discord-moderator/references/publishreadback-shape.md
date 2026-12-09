<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Publish/read-back shape

Ticket and role messages are separate Discord effects. For each one, require:

- HTTP 200 PATCH/publish response;
- unchanged channel/message identity when editing in place, or explicit evidence of a new message if fallback send occurs;
- fresh Discord message GET showing the expected component count and custom-ID family (`vtkt:open:<panel>:<index>` or `vrm:btn:<menu>:<role_id>`).

Database row counts do not prove Discord visibility. No service restart is needed for JSON panel/menu changes when runtime reads configuration during publish/interactions.

# Minecraft server-option parity reference

Use this reference for the recurring request: every authoritative Minecraft server must be represented in both the Venary ticket panel and the Minecraft react-role surface.
