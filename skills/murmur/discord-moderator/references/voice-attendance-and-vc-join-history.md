<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Voice attendance and VC join history

When the owner asks who was in a voice channel while they were away, answer from
state this bot actually persists — never imply a join log exists because the code
names one. Full recipe: `references/voice-attendance-forensics.md`; live occupancy
probe: `scripts/voice_occupancy_probe.py`.

1. **Prove whether logging is configured before describing any log.**
   `logging.js` defines `messages|members|voice|server|joins` categories, but the
   dispatch is gated on rows in `discord_log_config`; on a fresh host that table can
   be empty, which means *no* voice (or any) event was ever posted anywhere. Check
   `SELECT count(*) FROM discord_log_config` first and say plainly that no log exists
   instead of hunting for a channel that never received the events.
2. **The Discord audit log cannot answer self-initiated joins.** It records only
   `MEMBER_MOVE` (26), `MEMBER_DISCONNECT` (27), `MEMBER_VOICE_MOVE` (72), and
   `MEMBER_VOICE_DISCONNECT` (73) — actions a moderator/bot performed. A member
   joining or leaving a channel on their own leaves no audit entry, so absence there
   is not evidence nobody was present.
3. **Hermes gateway logs are not a source either.** Its `on_voice_state_update`
   handler returns early unless the bot itself is joined to a voice channel, so
   `grep 'Voice state' gateway.log` only ever shows activity during a `/voice join`
   session. Do not report its silence as evidence.
4. **Reconstruct from `discord_levels`.** `leveling.js` flushes on voice leave:
   `voice_seconds` accumulates and `updated_at` is stamped, awarding
   `floor(seconds/60) * voice_xp_per_min`. Rows whose `voice_seconds > 0` and whose
   `updated_at` moved in the window are your candidate sessions.
5. **Exclude message-XP writes before reporting.** Message XP also bumps `updated_at`
   on the same row, so a row update is not proof of voice. Cross-check each candidate
   `updated_at` against that user's message timestamps in the window: an exact
   second-level match, or any recent message plus new `xp`, is a message write. A user
   with **zero** messages whose row still updated, and whose recorded XP equals
   `floor(voice_seconds/60)*voice_xp_per_min`, was in voice and nothing else.
6. **State the ceiling of the evidence.** The flush proves *a* voice session, not
   *which* channel, and joining time is derived (leave minus duration), not observed.
   Pair it with TempVoice rows (`discord_tempvoice_channels.created_at`, owner, plus
   `tempvoice_created` in `data/logs/combined-<date>.log`) only when the room itself is
   part of the question, and present derived times as derived.
7. Offering to enable the `voice` log category is a separate live config effect
   (row insert into `discord_log_config` + a target channel + a service restart); do
   not perform it as a side effect of answering a read-only question.

Snowflake columns in the Venary schema are `TEXT`. Compare them to quoted strings
(`channel_id = '1571…'`) — a bare number yields
`operator does not exist: text = bigint` and can look like a missing table.
