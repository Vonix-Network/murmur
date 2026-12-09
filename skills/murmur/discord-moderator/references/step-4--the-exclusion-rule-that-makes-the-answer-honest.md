<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Step 4 — the exclusion rule that makes the answer honest

Message XP writes the same `discord_levels` row (`last_message_at` and `updated_at`),
so **a row update alone is not a voice session**. For each candidate, pull their
messages in the window and compare:

- `updated_at` equal to a message timestamp at second resolution → message write.
- has messages in the window and XP grew by more than the voice formula → mixed;
  cannot attribute without the channel.
- **zero messages in the window** and `updated_at` equal to a plausible leave
  moment and XP matching the formula → voice flush. This is the strong signal.

Message rows live in every text channel; scan `type` 0 and 5 channels with
`GET /channels/:id/messages?limit=100` (paginate with `before`) and filter by author
id before looking at content. Do not read DM channels and do not persist content.
