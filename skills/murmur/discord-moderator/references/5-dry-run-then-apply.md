<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## 5. Dry run, then apply

Dry-run each entry with a fresh per-channel `GET`, failing closed per channel on:
channel unavailable, guild mismatch, live name != pinned `old_name`, or type mismatch.
A plan with zero blocked entries is ready for the effect decision — it is **not** apply
authority. Present the itemized mapping grouped by parent category and wait.

On apply:

1. Re-verify the pinned preimage and plan hashes inside the effect script and abort on
   mismatch before the first request.
2. Snapshot the guarded fields (`type`, `parent_id`, `position`, `topic`,
   `permission_overwrites`, `bitrate`, `user_limit`, `rate_limit_per_user`, `nsfw`)
   before each PATCH.
3. `PATCH /channels/:id` with `{"name": ...}` and an `X-Audit-Log-Reason` header. URL-encode
   the reason.
4. Re-`GET` the channel and require the new name, the configured guild, and byte-equal
   guarded fields. Record renamed_verified / skipped_drift / patch_failed / renamed_unexpected_state
   per channel rather than a single summary.
5. Honor `retry_after` on 429 with a bounded retry and no busier loop than ~1 request per
   0.3s, so the guild-wide run does not trip rate limits.
