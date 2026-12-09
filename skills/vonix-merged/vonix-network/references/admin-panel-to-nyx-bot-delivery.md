# Admin-panel Discord delivery to Nyx: bot-to-bot diagnostic

Use when an operator sends a prompt through Vonix-Network's `admin.vonix.network` Discord panel to the Nyx/VeltSupport bot and the message appears in Discord but Nyx does not answer.

## Verified production path

The admin panel's broadcast action calls the Venary backend endpoint:

```text
POST https://api.vonix.network/api/admin/discord/send
{
  "channel_id": "<channel snowflake>",
  "content": "<prompt>"
}
```

The endpoint authenticates the operator, applies the `discord.send` permission, and dispatches through Venary's Discord bot service. A `200 {"ok":true}` proves only that the Vonix sender accepted/posted the message; it does not prove Nyx admitted or processed it.

## Bot-message admission gates

Hermes Discord adapter behavior is separate from the Vonix sender:

- `DISCORD_ALLOW_BOTS=none`: ignore other bots.
- `DISCORD_ALLOW_BOTS=mentions`: admit bot messages only when Nyx is explicitly mentioned.
- `DISCORD_ALLOW_BOTS=all`: admit other bot messages, subject to later filters.
- `discord.bots_require_inline_mention: true` (or its environment override) can still require a literal inline `<@nyx-id>` even when bot messages are allowed.
- `discord.require_mention` and `discord.free_response_channels` govern ordinary channel admission and must be checked separately.
- Nyx always ignores its own messages.

For a controlled operator test, send a short message containing the actual Nyx user mention, not merely a reply chip:

```text
<@1517994451694260428> Nyx — reply with exactly: ACK
```

## Verification ladder

1. Confirm the admin send response is HTTP 200 and `ok=true`.
2. Fetch the target channel and verify the message author is the Vonix sender bot and the message ID/timestamp are current.
3. Inspect the running service environment without printing secret values; verify the bot-admission mode is present and non-secret config is loaded.
4. Check `agent.log`/`gateway.log` for a new `inbound message` line after the exact Discord message timestamp.
5. If there is no inbound line, debug Discord gateway delivery/admission: bot-to-bot delivery, message type, mention gate, channel allow/free-response mapping, and process restart/config freshness.
6. If there is an inbound line but no conversation turn, inspect trust-gate filtering and adapter errors.
7. If there is a conversation turn but no `response ready`, inspect provider/model failures and fallback logs.
8. Only after the above is proven should you classify it as a poisoned Nyx session or model problem.

## Important distinction

Do not conclude "bot messages are blocked" from a silent panel prompt alone. Check the live `DISCORD_ALLOW_BOTS` value and the adapter's actual `inbound message` log first. Conversely, do not claim the prompt reached the model merely because the Vonix admin API returned success.

## Config ownership and restart

If config was edited during a migration, verify the running service can read it and that the process loaded it after restart. A root-owned mode-600 config can cause Hermes to keep an old config or fall back silently. For VeltSupport, touched runtime files must remain owned by `veltsupport:veltsupport`; run the service's verification gate before restarting.
