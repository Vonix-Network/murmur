<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Candidate construction

Use stable `mc_servers.id` values as the internal join key. Current display names are data, not identifiers. Preserve unrelated ticket buttons and role-menu options in their existing order. Add or update only the server entries requested by the owner.

For each server, record:

```text
mc_server_id | current_name | ticket_button_label | ticket_button_emoji | role_id | role_option_label | role_option_emoji
```

The `role_id` column must be populated only after a live guild-role read proves that the role snowflake exists in the configured guild. A row in `discord_role_menu_options` is historical configuration, not live Discord evidence.
