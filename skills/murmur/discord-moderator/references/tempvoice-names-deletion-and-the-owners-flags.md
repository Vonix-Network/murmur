<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## TempVoice: names, deletion, and the owner's flags

A `VOICE_STATE_UPDATE` payload carries the user **id only** — no username, no nick.
Passing it straight into the name template produces `1078426236147204219's channel`.

- Resolve the display name from the guild member before creating the channel, in
  preference order `nick` → `global_name` → `username`.
- Cache the result per process with a size bound — a voice-event storm otherwise
  costs one rate-limited member fetch per join.
- Keep a last-resort short suffix for when the lookup fails, so a failed fetch
  never produces a channel whose name is a raw snowflake.

### Deleting the room needs state the event does not carry

On leave, the gateway sends `channel_id: null`. The room therefore **cannot be
identified from the leave event at all**, and a handler that only reads
`vs.channel_id` will silently do nothing — rooms accumulate forever with no error.

Create-and-track is a two-system transaction. Discord may create the room before
Postgres accepts the tracking INSERT; if persistence fails, delete the newly created
channel (or retain a durable retry record) and surface the database error. Otherwise
boot reconciliation cannot find the orphan because it only knows tracked rows, and
an apparently healthy cleanup loop will leave stale channels forever. Before changing
this path, query the live `discord_tempvoice_channels` column types and inspect every
`Room` read/write, not only the INSERT.

- Keep a per-user `current_channel` map in the process, updated on **every**
  transition (join creator, move into a room, leave). The room to clean up is the
  one at the user's **previous** channel, captured before the map is updated.
- Decide emptiness from **live voice states** (`GET /guilds/{id}/voice-states`),
  not a local count: the gateway can drop a state during a reconnect and a local
  counter then never reaches zero, so the room is never deleted.
- Debounce the delete (~1.5s) and re-check occupancy at fire time. Without it, a
  member who hops out and back in loses their room to a delete already in flight.
- Keep the keep/delete/drop-row decision a **pure function** with unit tests, and
  have the handler call it rather than restating the rule. A room with occupants
  must never be deleted; a room whose channel already vanished only needs its
tracking row dropped, with no API call.

### Read the owner's flags before acting on either path

Live `discord_settings.tempvoice` is **camelCase** and carries switches a port
silently ignores at its peril:

```json
{"enabled": false, "autoRemove": true, "interfaceChannel": null,
 "creator_channel_ids": ["…"], "name_template": "{user}'s channel"}
```

- `enabled: false` means the module must do nothing at all. Ignoring it runs
  tempvoice while the owner has it switched off.
- `autoRemove: false` means empty rooms are **kept**. Ignoring it deletes channels
  the owner asked to preserve — the worst kind of bug, because it destroys state
  deliberately chosen.
- Accept both `autoRemove`/`auto_remove` and `interfaceChannel`/`interface_channel_id`,
  and parse the live shape in a test. Do not flip `enabled` as a "fix" for a code
  defect: it is an owner config decision, so report it and ask.

### Settings JSON keys are as assume-prone as column names

A settings blob is read by KEY, so a key that does not exist yields the struct
default **with no error** — the module runs on invented values while the owner's
configured ones sit unread. Measured on `xp_settings`: the live row stores a
RANGE and SECONDS

```json
{"enabled": true, "voice_enabled": true, "xp_min": 15, "xp_max": 25,
 "message_cooldown_seconds": 60, "voice_xp_per_min": 5,
 "announce_level_up": true, "announce_channel": "…",
 "announce_template": "🎉 {user} reached level **{level}**!"}
```

and the port read `xp_per_message` / `cooldown_ms`, which do not exist — so it
silently awarded a fixed default instead of rolling inside the owner's range, and
used a cooldown the owner never set. Levelling pace is player-visible, so this is a
behaviour regression with no failure signal at all.

- **Dump the live value before writing the parser**: `SELECT value FROM
discord_settings WHERE key='<feature>'` and parse *that exact string* in a test.
- **Default to the live values, not plausible ones.** A default that differs from
  production makes an unread key indistinguishable from a configured one.
- **A range means roll, not pick.** `xp_min`/`xp_max` is a random award per message;
  collapsing it to a constant changes the pace even though the average may match.
- This is the settings-path twin of the invented-column rule below: same silent
  class, different store.
