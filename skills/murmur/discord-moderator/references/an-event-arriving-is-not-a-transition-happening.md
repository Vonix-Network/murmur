<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## An event arriving is not a transition happening

`GUILD_MEMBER_UPDATE` fires for a nickname change, a role change, a presence
change — dozens of reasons unrelated to boosting. A handler that announces "somebody
boosted" because the event arrived posts a fake boost with a random member's name
every few minutes, and the owner reads it as the bot hallucinating. Measured:
continuous false boost posts until the handler was gated.

- **Derive the transition; do not read the presence.** Keep the last-seen value per
  subject (`user_id -> Option<premium_since>`) and act only on `None -> Some`. A
  first sighting of a member who already has the flag is not a transition either.
- **If the discriminator is not in your struct, the feature cannot work.** `Member`
  parsed `user`, `nick`, `joined_at`, `roles` — never `premium_since` — so no
  handler logic could have been correct. Read the field the event exists to report
  before writing the branch.
- **The same shape occurs without an event: unthrottled repeat-posting.** The
  starboard handler reposted on every qualifying reaction with no threshold check
  and no record of what it had already posted, so three stars produced three posts.
  Count the live aggregate, compare it to the configured threshold, and key an
  entries table by source message id so the second reaction EDITS the existing post
  instead of creating another.
