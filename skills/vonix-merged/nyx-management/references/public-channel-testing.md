# Publicly testing Nyx in a live channel

**When:** the owner asks to "test Nyx where users can see it" or to demo a route/model
change in the real support channel. The test happens in `#ask-nyx`
(`1559462663715553361`), so it touches a PUBLIC surface — the window must be short,
reverted, and cleaned up.

## 1. Who posts the test message

The `discord` plugin tool is READ-ONLY (fetch/search/create-thread) — it cannot send.
Post as the owner bot `VenixAgent` over the REST API with its own token from the profile
env (`~/AppData/Local/hermes/profiles/venix/.env`, `DISCORD_BOT_TOKEN`), using the
channel ID from the session context.

**Cloudflare rejects a bare urllib default User-Agent.** Discord's edge returns
`403 error 1010` for it, which looks exactly like a permissions failure — it is not:
`VenixAgent` holds Administrator via the `Venix` role (verify with `list_roles` bitmask
`0x8` — `@everyone` already has SEND_MESSAGES). Send every API call with a real UA
(`DiscordBot (https://vonix.network, 1.0)`).

## 2. Let Nyx answer a bot-authored post

The pipeline ignores bots (`discord.ignore_bots: true`), so a Nyx test post is skipped
by default. Sequence:

1. Back up `/opt/nyx/etc/nyx.yaml` to a dated path.
2. Set `ignore_bots: false` (with a `# TEMPORARY` comment), restart `nyx` via
   `systemd-run --unit=… --collect --no-block`, wait for the FRESH `worker ready` line.
3. Post the test question(s), then poll for a NEW Nyx reply.
4. Revert `ignore_bots: true` from the backup, restart, confirm `worker ready` again.

**Poll by timestamp, never by "a Nyx message exists".** The channel holds old Nyx
replies; a first poll that grabs any `NyxChan` message matches a 9-hour-old answer in
15 s and reads as a pass. Require `msg.timestamp > posted.timestamp` (and a different
message id) before accepting the reply.

## 3. Clean up

Delete the test message right after the run (the bot's token can DELETE it and
`read_file`-style read-back returns 404 = gone), re-enable `ignore_bots`, restart, and
confirm the last channel message is no longer yours. A bot-authored question left in the
channel becomes a public artifact and pollutes the review lane's history.

## Pitfalls

- `ignore_bots: false` left live is a policy leak — any bot on the server can now get
  answers including (potentially) a public test artifact. Revert in the SAME operation
  that ends the test.
- The gateway's `worker ready` line persists across boots; verify freshness by mtime or
  by taking the newest match after the restart.
- If the exchange ends before the reply arrives (owner says "nevermind"), still revert
  `ignore_bots`, restart, and delete the test message — leaving the window open is not
  implied by stopping the test.
