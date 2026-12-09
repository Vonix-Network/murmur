<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Ticket panel buttons — intake forms need a MODAL

A panel button can carry an intake form (`buttons[].form[]`). The handler must
answer the click with **response type 9 (MODAL)**, not defer-and-create: a handler
that defers opens a channel immediately and silently skips every question the
panel exists to ask, so tickets arrive with no details and nothing errors.

- Route the modal back with its own `custom_id` (`vtkt:form:<panel>:<button>`);
  answers return as `intake_0..N` and must be mapped back to their labels by index
  so the panel's own labels become the embed field names.
- Defer-and-create only when the button has **no** form.
- Parse the whole `custom_id` grammar in ONE function and test it — a mis-parse
  closes the wrong ticket.
- **Prove the panel query loads before blaming the interaction.** If a click
  produces `panel_not_found`, first run the panel SELECT by hand against the live
  DB: a bad column name in that query is the usual cause, not a missing row.
- **Prove the Discord call works before debugging the payload builder.** When a
  create/PATCH fails, replay the same request as a standalone script against the
  live API (identity, role permissions, category, then the create + delete). A
  create-and-delete probe answering `201`/`OK` isolates the fault to your handler
  instead of the bot's permissions or the guild — one request instead of several
  cycles reading source. Check `ADMINISTRATOR`/`MANAGE_CHANNELS` on the bot's
  managed role in the same probe; `ADMINISTRATOR: true` with
  `MANAGE_CHANNELS: false` is normal and not the bug.
