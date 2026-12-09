<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## A private-conversation console view is a privileged read

Reading a ticket thread from the dashboard opens a member's private conversation,
so it carries the same gate as report review: require
`content.review_reports`, write an audit entry naming the actor and ticket, and
keep it separate from the reply path.

- **Reply through the bot's own credential**, read from the same env file the
  service uses (`/etc/vonix-bot.env`) — the webapp must not hold a second Discord
  token. Refuse to reply on a closed ticket rather than posting into a channel
  that may already have been deleted.
- **Record the send outcome, not just the attempt**: store the message row with
  `sent`/`failed` plus the error string, so a Discord rejection is visible in the
  console instead of vanishing into a 502.
- **The intake-answer shape is `[{label, value}]`, not `[[label, value]]`.**
  Destructuring an object as a pair yields `undefined` and throws inside the
  renderer, which surfaces to the user as a generic "couldn't reach the service"
  on every ticket while the API is fine. Accept both shapes, and prove the
  renderer against a real row's `intake_answers`, not a fixture.
- Guard `null` on legacy rows for every field the UI formats (`opened_at`,
  `created_at`, message author): calling `.slice()` on null aborts the whole
  thread render.
