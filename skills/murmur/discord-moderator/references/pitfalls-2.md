<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Pitfalls

- Snowflake validation can be silently broken by over-escaping during patching. The runtime validator must be `/^\d{15,25}$/`, not a pattern matching a literal backslash followed by `d`. Test the exact requested channel ID in a pure helper/contract test before restart.
- `discord_settings` is cached at process startup. A database insert is not proof that the running bot has loaded it; verify after the normal restart/settings-load path.
- Service active, bot-online logs, and HTTP health do not prove Discord delivery. Delivery proof requires a real message ID read-back; never invent one.
- Existing submitted rows predate the feature. Historical backfill is a separate external effect; do not silently send old applicant metadata.
- Acceptance, independent verification, migration application, restart authority, and live effect evidence remain separate records.

# Guild-wide channel naming standardization

Reusable recipe for an owner request to rename/reorganize many or all channels in one
guild into a consistent `<emoji>┃<name>` style. Rename-only: no moves, no reorder, no
permission, topic, or type changes.
