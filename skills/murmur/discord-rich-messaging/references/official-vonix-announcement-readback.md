# Official Vonix announcement delivery and read-back

Use this reference for owner-requested announcements in Vonix-owned Discord channels.

## Delivery

1. Preserve the exact channel snowflake from the request; do not substitute a channel name.
2. Use the approved Venary admin route with a scoped PAT. The current local route is:

```text
POST http://127.0.0.1:3199/api/admin/discord/send
Authorization: Bearer $VENARY_ADMIN_KEY
Content-Type: application/json
```

3. Send the route's current UI-shaped payload: `channel_id` plus either `content` or one `embed` object. Embed fields are `title`, `description`, `color`, `image`, `footer`, and `fields`; the server normalizes footer/image strings and color values.
4. Never print or persist the PAT, auth header, cookies, signed URLs, or environment contents.
5. Cron `no_agent` scripts do **not** inherit `$VENARY_ADMIN_KEY`. Hermes sanitizes script-child env. Those scripts MUST read the key by name from `/root/.hermes/.env` and never print it. Agent cron jobs (`--model …`) still receive session env.
6. When the owner names two channels, keep them split: player-facing human copy on the announcements snowflake; job IDs, internal ceilings, and prune mechanics on the progress snowflake.
7. Owner-accepted live player copy is frozen. Later advisory wording reviews patch queued/unsent payloads only. Do not retract or replace the live notice without a new owner ask.
8. Countdown scripts (`no_agent`) must load `VENARY_ADMIN_KEY` from `/root/.hermes/.env` by name; cron sanitizes child env. Never print the key.

## Evidence contract

- `HTTP 200` or `{ok:true}` proves only that the admin route accepted the request.
- The bulk-send route may return no message ID and may not create a row in the generic admin audit feed.
- Independently read the exact target channel through the live bot/gateway or another approved history surface.
- Match the exact channel ID, bot author, intended title/body (and footer/color when relevant), then retain the Discord message ID and timestamp as delivery evidence.
- Do not report an embed as delivered from transport status, service readiness, or a worker self-report alone.

## No-duplicate recovery

If the read-back finds no matching bot message but an equivalent owner-authored announcement is already in the target channel, do not resend a duplicate. Report the existing message ID/time and state that the transport attempt was not independently verified. If no equivalent announcement exists, retry only through the approved route or stop with the exact verification blocker.

If an announcement was sent prematurely and deletion is unavailable, publish a short retraction in the same channel rather than editing the original into a correction.

## Known capability correction

A generic platform note that the assistant lacks Discord-specific APIs does not override an approved local Venary route that is live and credentialed. Check the actual route before refusing an owner-requested announcement; if it is available, act within scope and apply the evidence contract above.
