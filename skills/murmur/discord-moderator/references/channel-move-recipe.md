<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Channel move recipe

1. Backup panel row + `buttons` + open-ticket channel IDs under `/root/DEV/backups/venary-ticket-panel-category-<stamp>/`.
2. Update `category_id` with a guarded peer-auth UPDATE (`WHERE id = 1 AND category_id = <old>`).
3. Read back category, button count, and buttons SHA-256 against the backup digest.
4. PATCH only the owner-authorized open ticket channel IDs. Verify each `parent_id`. Re-fetch the publish channel and confirm it did **not** move.
5. Do not print ticket message contents or the bot token. Config load stays in-process.

This session moved open tickets `63, 77, 82, 96, 97, 100, 104, 107, 109`. `#open-ticket` stayed under Support.
