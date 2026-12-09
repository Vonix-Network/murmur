# Discord ticket module (server/modules/discord/tickets.js)

_Source: `vonix/vonix-network/SKILL.md` split from staged optimization 20260702T230816Z._

Architecture for the "ticket panel with category buttons" feature:
- One row in `discord_ticket_panels` per panel. `buttons` is a **JSON array** of category-button configs (up to 25 = Discord 5×5 limit).
- Each button: `{ label, emoji, color, category_id, staff_role_ids, open_message, form }`.
- `form` is an optional array (≤5 = Discord modal limit) of `{ label, placeholder, style: 'short'|'paragraph', required, min_length, max_length }`. When present, clicking the button opens an intake modal **before** creating the channel; answers are stored on `discord_tickets.intake_answers` (JSON) and rendered both in the channel opening embed and in the HTML transcript.
- customId namespace: `vtkt:open:<panelId>:<buttonIdx>`, `vtkt:intake:<panelId>:<buttonIdx>`, `vtkt:close:<ticketNo>`, `vtkt:closemodal:<ticketNo>`.
- Admin API validates/normalizes button config via `normalizeButtonsForStorage` in `server/modules/discord/index.js`.

When adding new per-button knobs: extend `normalizeButtonsForStorage` (admin write path), extend the consumer in `tickets.js` (read path), and pass through in `panelButtonList`/`buttonForm`. Don't forget Discord's caps: button label ≤80, modal title ≤45, input label ≤45, placeholder ≤100, embed field name ≤256, embed field value ≤1024.

### Transcript log channel (per-panel, migration 021)

Closed tickets fire an Appy-style "Ticket Closed" embed into a per-panel staff log channel. Wired 2026-06-22.

- Column: `discord_ticket_panels.transcript_channel_id TEXT` (nullable — empty = logging disabled).
- Column: `discord_tickets.closed_by_id TEXT` (so embeds render `<@id>` mentions for the closer, not just `user.tag`).
- Admin UI: disadmin Tickets page → panel editor drawer has a "Transcript log channel" ChannelPicker right under the Panel channel / Default category row.
- Server: `postTranscriptLogEmbed()` in `tickets.js` posts after the DB UPDATE in `performClose`. Vonix-purple `0x7C3AED`, 6 inline fields (Ticket Id / Category / Opened at `<t:..:R>` / Closed at / Opened by mention / Closed by mention), `Open Reason` code block built from `intake_answers`, `Close Reason` code block (skipped when blank — matches operator's "reasons are optional" policy).
- Link in description points to `admin.vonix.network/api/admin/discord/tickets/<n>/transcript` (admin-auth gated — fine because the log channel itself is staff-only). Uses `process.env.SITE_URL` for the base.
- **Fail-soft**: wrapped in try/catch with `logger.warn('transcript_log_post_failed')`. Close path succeeds regardless of log-channel health (channel deleted, bot unreachable, permission gone, etc.).
- Category label = `panel.buttons[0].label` (best-effort — we don't store `button_idx` on the ticket row; single-button panels render exactly, multi-button panels render the first label).

**Storage-shape gotcha:** `discord_tickets.intake_answers` is `[{label, value}, ...]` (matches `renderTranscriptHtml` reader at tickets.js:559 + `openTicketWithIntake` writer at tickets.js:269). NOT `{fields: [{question, answer}]}` — don't assume Appy's shape when reading our own column.

**Pattern is reusable** for any other module that wants an Appy-style staff log embed (appeals, mod actions, donation events): per-row `*_log_channel_id`, fetch-then-`channel.send({embeds})`, fail-soft try/catch, Vonix purple `0x7C3AED`, `<t:unix:R>` for relative timestamps. Don't reinvent.

**Config-only changes to a panel do NOT require republishing.** `openTicket` reads `discord_ticket_panels` fresh from the DB on every button click, so editing `buttons` JSON (forms, category overrides, staff roles, open_message) takes effect on the next user interaction — no `/ticket-panels/:id/publish` call needed. Only republish when the on-message layout changes (label/emoji/color/order of the panel buttons themselves, or the panel title/description embed).

**Debugging pattern — "all tickets go to the same category":** this is almost always config, not code. The panel's per-button `category_id` defaults to `null`, and `tickets.js:185` falls back to the panel-level `category_id` when null. If every button has `"category_id": null` in the `buttons` JSON, every ticket lands in the panel default category — that's working as designed. Fix by setting per-button overrides in the dashboard (or by updating `discord_ticket_panels.buttons` directly — see `references/discord-tickets.md` § "Updating buttons JSON directly via psql"). Don't touch `tickets.js` for this.

See `references/discord-tickets.md` for the full per-button JSON schema, `vtkt:*` customId map, override precedence, Discord platform caps, the psql JSON-update recipe, and the close-flow contract.
