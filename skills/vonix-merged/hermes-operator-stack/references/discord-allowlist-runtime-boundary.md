# Discord user authorization: edit, read back, activation

Use for a bounded "authorize <user-id>" / "add user to the allowlist" request on a Hermes Discord gateway.

This is a one-line reversible config edit. Do the edit; do not open a source-reading investigation to rediscover where the gate lives. The carrying file is the `.env` line that already sets the key.

## Resolution order (where the gate actually is)

1. Per-profile `.env`: `~/.hermes/profiles/<profile>/.env` (the profile this session belongs to). The default profile's own `.env` is `~/.hermes/.env`.
2. Only if no `.env` value exists: the platform `extra.allowed_users` in that profile's `config.yaml`.

The adapter resolves env first, then `extra`, so an existing `.env` value wins and a `config.yaml` edit would be dead weight. Confirm with one grep for the key in the profile `config.yaml`; that grep is the whole config check.

Related but distinct keys: `DISCORD_ALLOWED_USERS` (user access), `DISCORD_ALLOWED_ROLES` (role access), `HERMES_DISCORD_OWNER_IDS` (owner identity/attribution — an allowlist entry alone does not grant it). Append to `HERMES_DISCORD_OWNER_IDS` only when owner-level status is what was asked for.

## Read-only Discord access audit

Use this branch when the owner asks who can actually reach a Discord Hermes profile; do not collapse it into an authorization edit.

1. Resolve the active profile with `hermes config path`, then confirm the serving multiplex with `hermes gateway list` and `hermes gateway status`. Inspect the active profile's `.env` first; never substitute the default profile's file for a secondary profile.
2. Read only the relevant policy keys, preserving secret secrecy: `DISCORD_ALLOWED_USERS`, `DISCORD_ALLOWED_ROLES`, `DISCORD_ALLOWED_CHANNELS`, `DISCORD_FREE_RESPONSE_CHANNELS`, `DISCORD_ALLOW_ALL_USERS`, `GATEWAY_ALLOW_ALL_USERS`, `DISCORD_REQUIRE_MENTION`, `DISCORD_THREAD_REQUIRE_MENTION`, `DISCORD_ALLOW_BOTS`, `DISCORD_BOTS_REQUIRE_INLINE_MENTION`, and `DISCORD_HOME_CHANNEL`. Report presence, counts, IDs, and non-secret values; never print the full `.env` or token.
3. Resolve each configured user ID through the Discord API and record `username`, `global_name`, and `bot` status before describing the principal. A human allowlist entry and `HERMES_DISCORD_OWNER_IDS` are different facts: access does not imply owner authority.
4. Evaluate human and bot ingress separately. With a non-empty `DISCORD_ALLOWED_USERS`/`DISCORD_ALLOWED_ROLES`, unlisted human users fail closed, including DMs and slash commands. `DISCORD_ALLOW_BOTS=mentions|all` is a separate bypass for bot-authored messages; it is not a Venix-only allowlist. `DISCORD_BOTS_REQUIRE_INLINE_MENTION` and thread continuation settings constrain that bot path but do not identify a trusted bot.
5. Do not treat `DISCORD_HOME_CHANNEL` as an inbound restriction. Only `DISCORD_ALLOWED_CHANNELS` scopes ingress by channel; `DISCORD_FREE_RESPONSE_CHANNELS` changes mention behavior, not identity authorization.
6. Verify activation separately with a fresh `hermes config check`, `hermes pairing list`, current connection/readiness log evidence, and a read-only gateway status. Do not restart the gateway or send a negative test message from inside the gateway without separate owner effect authority.

Report the result in three buckets: authorized human IDs and resolved principals; bot ingress mode and its exact bypass; absent/active open or channel gates. State any extra configured human ID as an owner decision, not as proof that it is intended.

## Procedure

1. **Confirm the principal.** Resolve the ID before granting access:

   ```bash
   set -a; . <profile>/.env; set +a
   curl -s -H "Authorization: Bot $DISCORD_BOT_TOKEN" \
     https://discord.com/api/v10/users/<id>
   ```

   Read `username`, `global_name`, `bot`. `bot` absent/false means a human account. This catches a wrong or mistyped ID before it becomes an authorization. Never echo the token; read only those fields.
2. **Read the current line**, do not `cat .env`:

   ```bash
   grep -n '^DISCORD_ALLOWED_USERS=' <profile>/.env
   ```
3. **Append, never rewrite from memory.** Preserve every existing ID, deduplicate:

   ```python
   from hermes_cli.config import save_env_value
   save_env_value("DISCORD_ALLOWED_USERS", "<existing-1>,<existing-2>,<new-id>")
   ```

   `save_env_value` targets the active `HERMES_HOME`; inside a secondary-profile session verify which `.env` receives the write. A targeted in-place edit of that exact line is equally correct and cannot land in the wrong profile — prefer it when the profile/home wiring is not obvious.
4. **Read back**: exact line, entry count, requested-ID membership, and file mode/owner (`-rw-------`). Persistent configuration stays a candidate until the exact value is confirmed; report other keys as present/absent only.
5. **Report**: absolute file path, line number, before → after, and whether a gateway reload is still required.

## Runtime activation boundary

- Discord gate variables are snapshotted at adapter `connect()` time, and multiplexed profiles read them through a scoped secret read. A file write does not prove the running gateway adopted it.
- The `.env` is hot-reloaded per turn for some paths, so the new entry may take effect without a restart — but do not assert that. Verify with log evidence: an inbound message from that user ID admitted rather than denied.
- A gateway reload/restart is a separate owner-authorized service effect. Never bounce the gateway from inside the gateway session.

## Multiplex note

One gateway process can serve the default profile plus secondary profiles (`hermes gateway status` / `hermes gateway list` show one PID across several profiles). Each profile's gate read is scoped to its own `.env`; authorizing in a secondary profile by editing the default `.env` does not grant that profile's access.

## Pitfalls

- **A static allowlist suppresses pairing.** With a non-empty `DISCORD_ALLOWED_USERS`, `hermes pairing list` reports no data and pairing is not the authorization path — the allowlist is. Do not offer pairing codes as the fix.
- **Do not read adapter/gateway source to answer "where does this setting live".** The env-first/`extra` fallback order above is the answer; re-deriving `_gate_raw` from `adapter.py` burns the turn the owner wanted spent on the edit.
- **When the owner says they will make the edit themselves, stop working and hand over the handoff block** — absolute path, line number, exact old value, exact new value, and which keys are optional. Do not continue probing, and do not repeat the handoff at greater length.
- **Never print, copy, or log the bot token or the full `.env`.** Grep single keys.
