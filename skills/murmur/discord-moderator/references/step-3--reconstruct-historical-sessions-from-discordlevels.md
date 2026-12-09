<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Step 3 — reconstruct historical sessions from `discord_levels`

`leveling.js` `onVoiceState`:

- join (`!wasIn && nowIn`) → records `voiceJoinedAt[userId] = Date.now()` in memory
- leave (`wasIn && !nowIn`) → `seconds = now - joinedAt`; if `>= 60` it awards
  `floor(seconds / 60) * voice_xp_per_min` (default 5) and runs
  `UPDATE discord_levels SET voice_seconds = voice_seconds + ?, updated_at = now`
- channel switch → flushes the old channel like a leave, then restarts the timer

So one row-update per voice *departure* (or switch), and `voice_seconds` is a
durable total. In-memory `voiceJoinedAt` means a service restart mid-session loses
that segment — sessions spanning a restart under-report.

```sql
SELECT user_id, username, xp, voice_seconds, updated_at, last_message_at
FROM discord_levels
WHERE updated_at >= '<window start>'
ORDER BY updated_at;
```

Then per candidate:

- `joined ≈ updated_at - voice_seconds` only if that was their first/last segment; for
  a returning member use `updated_at - (voice_seconds_delta)`. When `voice_seconds`
  was previously 0 or small, the whole value is that session.
- Cross-check the XP delta: a pure voice flush satisfies
  `xp_delta == floor(voice_seconds/60) * voice_xp_per_min`. If the recorded XP matches
  that formula exactly, there was no message XP mixed into the write.
