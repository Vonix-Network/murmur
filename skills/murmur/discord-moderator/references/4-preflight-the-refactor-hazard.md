<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## 4. Pre-flight the refactor hazard

The real risk of a rename is deployed config that resolves a channel **by name**. Search
`/var/www/VenaryService/server`, `data/config.json` (keys/structure only, never values),
`/root/.hermes/config.yaml`, the skills tree, and `/etc/systemd/system` for each old name.
Classify every hit as ID-based (survives) or name-literal (breaks).

Guild-level settings — `rules_channel_id`, `public_updates_channel_id`,
`system_channel_id` — are ID-based and must be left alone. Hit counts in documentation or
skill reference files are prose labels, not runtime lookups; say so rather than filing
them as breakages.
