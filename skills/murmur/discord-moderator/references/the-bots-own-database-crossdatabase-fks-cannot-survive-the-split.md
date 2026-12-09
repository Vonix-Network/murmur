<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## The bot's own database: cross-database FKs cannot survive the split

Several tables referenced `public.users(id)` in `venary_prod`. In `vonix_bot` that
table does not exist, so a dumped `ADD CONSTRAINT` fails the whole schema batch on
the very first apply. Keep the column and its index, drop the FK, and record why:
integrity becomes the caller's job (only write a `user_id` you just
authenticated). Applies to `discord_oauth_links`, `user_ranks`, `donations` and
`rank_conversions`.
