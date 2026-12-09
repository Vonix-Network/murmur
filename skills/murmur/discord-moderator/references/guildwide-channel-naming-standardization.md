<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Guild-wide channel naming standardization

For an owner request to rename/reorganize many or all channels in one guild into a consistent `<emoji>┃<name>` style (the ticket channels already follow `🎟️┃<n>-<user>`), run this as a pinned rename-only effect, not a rename-every-channel loop:

1. Capture a read-only preimage of the whole guild (id, name, type, parent, position, topic, nsfw, rate-limit, permission overwrites, bitrate, user limit) with the in-process bot token. **Sort `permission_overwrites` by id before hashing** — Discord returns them in a non-deterministic order, so a raw capture is not byte-stable and cannot be pinned; re-capture twice and require identical hashes before trusting the pin.
2. Build the plan from that preimage, one entry per live channel. Derive every classification label from the numeric `type` (`4`=category, `0`=text, `5`=news, `15`=forum, `2`=voice, `13`=stage) instead of hand-writing one: a coarse label that disagrees with the source field is a defect a reviewer will reject.
3. Gate the plan before any write: plan ids exactly equal live ids; `old_name` byte-equals the preimage; exactly one `U+2503` separator per name with no ASCII `|`, `U+2223`, `U+FF5C`, or `U+01C0`; one pictograph before the separator; length ≤100; no two names sharing a parent; and no field beyond `name` that a PATCH could carry.
4. Dry-run the eligibility check with a fresh per-channel GET, failing closed per channel on guild mismatch, name drift, or type mismatch. Then present the itemized mapping grouped by parent and **wait for explicit apply authority** — a clean dry-run is not approval to execute.
5. Apply `PATCH /channels/:id {name}` only, with an audit-log reason. Guard the non-name fields by snapshotting them before and re-reading after each PATCH; then reconcile the whole guild and report the name delta, any guarded-field delta, and any missing channel. The pinned preimage doubles as the one-pass revert.

Name-based config resolution is the real break risk, so search deployed config, `discord_settings`, and admin surfaces for each old name first; ID-based references (including guild `rules_channel_id` / `public_updates_channel_id` / `system_channel_id` and category ids) survive a rename untouched. Full recipe and pitfall list: `references/guild-channel-naming-standardization.md`.
