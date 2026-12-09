<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## A no-effect action still has a success state, and identifiers are namespaced

Routing console moderation through the bot's own `apply_action` is right — a console
ban and an automod ban then produce identical cases, Discord effects and DM
notifications. Four defects surfaced while proving it against the live guild:

- **Never report `ok: true` for an action you did not apply.** `apply_action` already
  returned an `EffectStatus`; the handler discarded it and answered success
  unconditionally, so a Discord refusal read as a completed ban. Return the status,
  and use a non-200 for "case recorded, effect did not apply" so the caller can tell
  the two apart.
- **`Warn` and `Note` succeed by writing the case row.** Their status is
  `NotRequested` by design; treating any non-`Applied` result as failure returned a
  conflict for every successful warning. Decide success per action, not globally.
- **A guard comparing identifiers from two namespaces is inert.** The self-action
  check compared a Discord snowflake to a website account hash — different
  namespaces, never equal, so it never fired. Validate the target's FORMAT
  (snowflake = all digits, length >= 15) and compare against an id from the same
  namespace.
- **Resolve config the way the service does.** The action read
  `settings."guild_id"`, which is unset in production; the bot gets its guild from
  `DISCORD_GUILD_ID` with a compiled default. Every console action therefore
  reported "no guild configured". Share one resolver between the binary and the web
  process instead of re-deriving it.
- Prove hierarchy guards against the live guild before trusting them: the
  owner-immune path must refuse a ban of the guild owner with an explicit reason,
  not a generic permission error.
