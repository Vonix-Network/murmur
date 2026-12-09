<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Validated outcome pattern

A successful run should retain four artifacts beside the deployment record:

- `discord-channel-rename-plan.json`
- `discord-channel-rename-results.json`
- `discord-channel-rename-verification.json`
- `discord-guild-legacy-channel-scan.json`

Acceptance requires exact target-list read-back plus the independent verifier. The guild-wide scan is a completeness check, not permission to rename untracked or generic channels.

# Venary ticket message synchronization

Use this reference whenever a Venary Discord ticket conversation is expected to synchronize automatically into `discord_ticket_messages` and the admin dashboard.
