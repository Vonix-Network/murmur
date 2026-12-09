<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Effect and verification

For each pinned eligible row:

1. Fresh GET and exact precondition check.
2. `PATCH /channels/:id` with only `{name: desired}` and an audit reason.
3. Fresh GET of the same channel.
4. Require HTTP 200, configured guild, type 0, and exact desired name.
5. Record `renamed_verified`, `patch_failed`, `skipped_drift_or_unavailable`, or `renamed_unverified`.

Run a separate read-only verifier in a new process over the pinned target list. Then GET the entire configured guild channel list and report remaining names beginning with `ticket-`. A generic channel such as `ticket-completions` is not a ticket row and must remain unchanged unless separately named. Missing Discord channels referenced by the database are stale references, not rename failures requiring guessed replacements.
