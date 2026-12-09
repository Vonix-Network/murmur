<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Step 0 — is there a real log at all?

`server/modules/discord/logging.js` advertises five categories
(`messages`, `members`, `voice`, `server`, `joins`) and registers
`voiceStateUpdate` with join/leave/move embeds. None of it fires unless
`discord_log_config` has a row:

```sql
SELECT count(*) FROM discord_log_config;                       -- 0 = nothing was ever posted
SELECT category, channel_id, enabled FROM discord_log_config;   -- else: which channel, and is it on
```

`send()` returns immediately when `!cfg?.enabled || !cfg.channel_id`, so an empty
table means the feature is **unconfigured**, not broken. Enablement path (a live
config effect requiring separate authority): insert/update the `voice` row via
`PUT /api/admin/discord/logging/:category` or an equivalent narrow write, plus
`loggingMod.reloadConfig()` or a `venary.service` restart. Only a row plus that
reload makes future events appear.

Also confirm the search did not silently fail: querying the audit log and the log
channels and finding nothing is only meaningful once you have proven the table is
empty. Report both facts.
