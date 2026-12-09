<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## 1. Preimage must be hash-stable

Capture id, name, `type`, `parent_id`, `position`, `topic`, `nsfw`,
`rate_limit_per_user`, `bitrate`, `user_limit`, and `permission_overwrites` for every
channel in one `GET /guilds/{id}/channels`.

Sort `permission_overwrites` by `id` (then `type`) before serializing. Discord returns
the overwrite array in an order that varies between identical requests, so a raw capture
re-hashes to a different value each time and no plan can be pinned to it. Verify the fix
by building the preimage twice and requiring identical SHA-256 before you publish any
pin that references it.

Do not paste the whole preimage into the conversation or a report; it is full of channel
metadata. Emit a non-secret fingerprint plus a channel count, and keep the file at mode
`600`.
