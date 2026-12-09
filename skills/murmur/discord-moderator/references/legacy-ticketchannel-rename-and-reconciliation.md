<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Legacy ticket-channel rename and reconciliation

For an owner-authorized rename of existing Venary ticket channels, use a pinned, read-first plan rather than renaming every channel whose name happens to contain `ticket`.

1. Query the live `discord_tickets` rows for `ticket_no`, `channel_id`, and username. Resolve each channel through the configured guild using an in-process `Config.get('discord.botToken')`; never print or persist the token.
2. Build the desired name with one shared helper: `🎟️┃<ticket_no>-<safe username>`. Normalize username with NFKC, lowercase, replace runs of characters outside Unicode letters/numbers/`_`/`-` with `-`, trim separators, cap the username component, and use a non-empty fallback. Detect desired-name collisions before any PATCH.
3. A row is eligible only when the fresh Discord GET proves the channel belongs to the configured guild, is a type-0 guild text channel, still has the old `ticket-` prefix, and exactly matches the pinned pre-change name. Already-correct names, drifted names, other channel types, guild mismatches, missing channels, and stale database references are no-ops.
4. Apply only `PATCH /channels/:id {name}` for eligible rows. Preserve topic, parent, permissions, messages, and status. Read each channel again after the PATCH and record a per-channel verified result; a worker success summary is not acceptance.
5. Run a separate read-only verifier against the pinned target list, then scan all guild channels for remaining old-prefix names. Do not rename generic channels such as `ticket-completions` or untracked channels without a proven ticket identity. Keep plan, result, verification, and guild-scan artifacts with the deployment record.

The reusable request/plan/PATCH/read-back recipe is in `references/ticket-channel-renames.md`. This is a Discord external effect and remains separate from source acceptance, migration application, and service restart authority.
