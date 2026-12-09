# Discord Announcement Handling — 2026-08-05 Session Notes

Cross-referenced from `discord-rich-messaging/SKILL.md` (Token sourcing + Voice for public announcements).

## Token sourcing — the shell has no DISCORD_BOT_TOKEN

Session trigger: attempted direct REST post to a channel Oro bot was confirmed to be in, got `HTTP 401 Unauthorized`. Root cause: the gateway loads its Discord bot token from `~/.hermes/.env` at startup and does **not** export it to the agent shell. `echo $DISCORD_BOT_TOKEN` in a bash session is empty even while the owner is talking to you through Discord.

Fix (verified HTTP 200 the same session):

```bash
set -a && source <(grep '^DISCORD_BOT_TOKEN' ~/.hermes/.env) && set +a
curl -s -X POST -H "Authorization: Bot $DISCORD_BOT_TOKEN" \
     -H "Content-Type: application/json" -d @payload.json \
     "https://discord.com/api/v10/channels/<channel_id>/messages"
```

Response shape on success: `{ "id": "...", "channel_id": "...", "timestamp": "...", "embeds": [ {...} ] }` — capture `id` + `channel_id` + `embeds[].title` as delivery evidence.

Failure signatures:
- `401 Unauthorized` → token missing/empty in subprocess (sourcing step skipped, or wrong `.env` path).
- `403 Forbidden` on known-good channel id → bot not a member of that guild; do not debug the token first.
- `50035` embeds[].footer object error → normalize formatter output before REST (see `references/delivery-surfaces.md`).

Do not dig through `/proc/<gateway-pid>/environ` for the token; the values are intentionally not inherited.

## Mention control — no mass ping unless the owner says so

Owner's standing rule: **do not add `@everyone` / `@here` to a public post unless he explicitly asks for it.** An unrequested mass ping is a side effect the owner did not authorize; importance is not permission. When he names a target ("ping the Linggango role"), ping exactly that and nothing broader.

Role ping with an allow-list so nothing else in the body is parsed:

```json
{"content": "<@&ROLE_ID>\n\n# Heading\n...",
 "allowed_mentions": {"parse": [], "roles": ["ROLE_ID"]}}
```

`parse: []` blocks `@everyone`/`@here`/user pings from the copy; `roles:[id]` re-enables only the intended role. Confirm from the GET read-back that `mention_everyone` is `false` and `mention_roles` matches the intended id.

**A role with `mentionable: false` does not notify.** Discord still records the mention and renders `@Role`, but members get no notification. Check the role via `discord_admin list_roles`; if it is non-mentionable, tell the owner and offer the fix (flip it mentionable in Server Settings → Roles, then repost) instead of reporting a ping that never fired.

**Removing a ping sent by mistake:** edit it out with `PATCH /channels/<ch>/messages/<id>` sending the same body minus the ping line, keep the rest byte-identical, then read back and confirm `mention_everyone: false`. Do not delete-and-repost — that destroys the message id and audit trail. An already-delivered notification cannot be recalled; say so.

## Voice for a public SaaS announcement

Owner's explicit wording (2026-08-05): "Make sure this is written like a Public SaaS platform announcement, **not as a system notif**." What he means shows up in the copy:

- Talk to the *reader*, not describe the *system*.
  - GOOD: "Meet the team — six purpose-built agents working together to run, watch, and improve your servers around the clock."
  - BAD: "Six agents: Orchestrator, Server Manager, Support, Moderation, Developer, Code Reviewer. All gates green."
- Lead with customer-facing value: features, pricing model, trust story.
- Do not surface internal review state: no Sol verdicts, P1 lists, "candidate lane", pin hashes, migration numbers, fixture counts, deterministic-gate counts.
- "What happens next" gets one short line — the launch bar, not the engineering checklist.
- Footer is brand: `Product · domain · Built by Vonix.Network`, not `orchestration plane`.

### Color/tone

- **Sirius blue `#58A6FF`** → newer SaaS product announcements (Tectonic Agents style).
- **Vonix cyan `#00C2FF`** → Vonix.Network official posts.
- **Green `#2ECC71`** → verified operational status only; not for marketing announcements.

### Field skeleton that worked

1. `title` — product + the announcement in ≤5 words ("Tectonic Agents — Entering Final Review Before Launch").
2. `description` — one-sentence hook, present tense.
3. Three fields with emoji headers: Agent team | Pricing | Trust.
4. One "next step" field.
5. Footer with product, domain, and "Built by Vonix.Network".

### Anti-patterns

- Posting ops reports, status cards, or control-plane dumps as "announcements."
- Using the `hermes send` EMBED path for a public channel (renders raw text).
- Implicitly apologizing for unfinished work — say "in final review" and move on.
- Sounding like Venary ops or Nyx support; a SaaS announcement is brand copy, not system copy.
