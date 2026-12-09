<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Admin console: settings belong in the UI, and navigation belongs in groups

This owner's standing requirement, stated twice: **every operational setting must be
controllable and settable from the admin dashboard, organised.** A settings JSON blob
that exists only in Postgres and requires a shell on the box is, to him, an
unfinished feature — not a deployment detail.

- **Ship a settings surface with the feature, not after it.** Read the live
  `discord_settings` keys first, then expose them schema-driven: booleans as toggles,
  numbers as number inputs, id lists as comma-separated fields, scalars plainly.
  Never make an operator hand-type JSON into a text box — that is a shell with extra
  steps and it invites malformed writes.
- **Allowlist the writable keys server-side** and reject anything else. The same
  table holds channel/role ids the bot depends on; letting the console rewrite those
  bricks a module. Audit every write.
- **Organise the rail into named groups** — Overview / Community / Support /
  Moderation / Server / Assistant — not a flat list of accumulating tabs. Group by
  what the operator is trying to do.
- **Survey the incumbent surface before declaring parity.**
  `grep -oE '/discord[a-z/-]*' <old bundle>/*.js | sort -u` enumerated 32 routes on
  the dashboard this replaced; the new console covered about five. Name the
  uncovered routes explicitly in the report rather than implying parity — silence
  reads as complete.
- **A `rail-label` group header is invisible on mobile.** The mobile rail becomes a
  horizontal scrolling strip; keep labels out of that layout and let the tab icons
  carry the grouping.
