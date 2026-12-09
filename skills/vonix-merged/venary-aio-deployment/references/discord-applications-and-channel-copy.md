# Discord applications (`/apply`) and channel copy

The Venary bot's `/apply` flow is a DM questionnaire driven entirely by database
rows, and a channel that documents it must describe the flow that actually runs.
Depth on the bot subsystem itself lives in the server-side skill tree at
`/root/.hermes/skills/vonix/venary-discord-bot/` (`references/discord-applications.md`
and `references/discord-submission-embeds.md`) — read those over ssh. This file
covers the parts that are about the platform's own structures and the copy work.

## Where the copy actually lives

| Artifact | Storage | Reaches the applicant? |
|---|---|---|
| Intro text | `discord_applications.intro_message` (TEXT) | yes — prepended to the first DM |
| Completion text | `discord_applications.completion_message` (TEXT) | appended after the generic "has been submitted" line |
| Question prompts | `discord_application_questions.prompt` | yes — one DM per question |
| Per-question rule / framing | **code**, not data | one edit site renders every question in every lane |

Because the per-question framing is code, a rule that must appear on *every*
question belongs in the renderer (a shared template or constant), not duplicated
into each row or each lane. One edit site there beats N database rows.

### Read both bureaucracies before deciding a copy change is needed

Two separate gates decide whether applicant-facing copy is already compliant, and
they disagree often enough that reading only one wastes the change:

- **Submission machinery** — `src/services/notification-delivery.js` →
  `src/services/mailer.js` (`_adminApplicationTemplate`) →
  `buildSubmissionEmbed()` in `applications.js`. These render *staff-facing*
  metadata: application name, applicant, submission id, answer count, dashboard
  link. They contain no applicant prose, so a rule about *how applicants write*
  has nothing to bite on there. Confirm that before proposing an edit.
- **Applicant-facing rows** — `intro_message`, `completion_message`, `prompt`,
  plus the hardcoded renderer strings. This is where a writing standard lives.

A one-line read of each shows which side — if any — actually needs the change:

```bash
ssh root@<box> "sudo -u postgres psql -d venary_beta -At -F '|' \
  -c \"SELECT slug, intro_message, completion_message FROM discord_applications ORDER BY slug;\""
```

The intro rows already open with "use clear and concise language", so a new
complete-sentences standard is an **extension of an existing rule**, not a fresh
one — say that when reporting, or the owner reads it as an unexplained rewrite.


## The DM flow, as the runtime implements it

Do not describe a flow from memory — read `server/modules/discord/applications.js`
and match it. The mechanics that matter for copy and for advice:

- `/apply` has an **autocomplete** option; the lane is chosen by name or slug.
- The questionnaire runs in a **direct message**. The guild sees only an ephemeral
  "check your DMs". If DMs are closed the submission is marked `dm_failed`.
- Questions arrive **one per message**, numbered `Question N of M`.
- A question with `required = 0` renders an "(optional — reply `skip` to skip)"
  suffix; `skip`/`n/a`/`na` store an empty answer.
- `cancel`/`stop`/`quit` withdraws the session.
- An idle session **expires** on `discord_applications.timeout_minutes` (default 30),
  so advice to "finish in one sitting" is accurate but the number must be read from
  the row, not assumed.
- A user may hold only one in-progress application, and cannot reapply for a lane
  already `submitted`/`waitlisted`/`approved`.
- On completion, staff get a metadata-only embed in the configured channel via the
  `discord_settings` key `application_submissions` (`enabled`, `channel_id`,
  `dashboard_url`, `include_answers`), and a metadata-only email to accounts whose
  `users.role` is in `admin`/`superadmin`/`mod`/`moderator`. Decisions happen in the
  Admin Dashboard — there are deliberately no approve/deny buttons in Discord.
- **Onboarding policy is not in the database.** A probationary period, an age
  minimum, and similar requirements live in the owner's staff-requirements post.
  Pull them from there before writing any "what happens if you are accepted" copy;
  do not invent them from the code.

## Writing "how to apply" channel copy

- Describe the **real** command and lane names (they are resolvable and
  autocompletable), never a fictional form, web page, or DM-a-staff-member process.
- For every fact you assert, point at the artifact it came from — the runtime code,
  the `discord_applications` row, or the owner's requirements post. Copy that
  promises a different flow than the bot runs is the failure mode here.
- State the consequence of the rule you are publishing and where it is enforced,
  so members cannot read it as decoration.
- Include the "we will never ask you for a password/token/credential" line: these
  flows are a standing impersonation target.

## Publishing it

Send as the **Venary bot** (not the Hermes bot) with
`send_embed_venary_verified.py` — see `references/discord-announcements.md` in the
`pterodactyl-game-server-ops` skill for the two-sender rule, embed-vs-content
sizing, and the pinned-message read-back quirk. Pin it, then re-read the pin list.

A post that documents the flow is still a **replacement** of whatever was there:
publish it beside the existing copy and delete the old message only on an explicit
confirm (see `references/discord-publishing-and-rules-channels.md`). Same for a
correction round — the revision needs a changed string to clear the sender's
duplicate guard.

## Closing a copy task: name the enforcement boundary

A published rule with no enforcement is advice, and a channel post quietly
overstates it. When you apply a written standard (say, "complete sentences"), end
the report with the honest boundary and the options: a soft re-prompt that still
accepts, a hard reject, or no change. Naming the gap costs one paragraph and stops
a future session from claiming the rule is enforced when nothing enforces it.
