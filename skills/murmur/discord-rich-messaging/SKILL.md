---
name: discord-rich-messaging
description: Compose readable Discord replies and embeds; use for multiline lists, code fences, status cards, and structured operator messages.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: vonix
---

<!-- provenance: hermes-oro:vonix/discord-rich-messaging sha256:37ec6cb5cdf1192f; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Discord Rich Messaging

Compose only. Route all target-channel sends, edits, duplicate checks, and delivery read-backs through `discord-management`; use `discord-hybrid-embed-delivery` only for the current Hermes reply surface.

Use a native Discord embed whenever structured information is clearer as a card than a raw text dump. The objective is readable chat: short human context first, structured facts second. Do not use embeds merely to decorate a sentence.

## Trigger

Load this skill when sending or formatting Discord content that has any of:

- a status, result, health, readiness, or progress state;
- multiple fields, identifiers, metrics, or next actions;
- a need for pass/warn/fail color semantics;
- an explicit request to make Discord cleaner, clearer, or more professional.

For control-plane status copy, load `discord-status-cards` too. For an official Vonix announcement, load `venary-admin-api` too.

## Presentation contract

1. Prose first: one concise human sentence.
2. Card second when structure improves scanability; do not duplicate raw dumps.
3. No secrets: never include credentials, raw env, or sensitive traces.
4. Multiline rule: keep headings/prose outside; put related lines in one fenced `text` block. Use separate fences for separate logical entries. Do not use one inline code span per line.
4b. **A list answer opens with a LEAD sentence, and the heading is the list's TITLE — never its data.** A reply that begins `# Servers available on` and then lists rows is readable; one that begins `# tensura.vonix.network:25609` puts a row where the title belongs, and the reader has to infer what the list even is. Two rules follow from that:
   - Every list-producing surface takes a `lead` field rendered as the first line plus a blank separator: one short friendly sentence saying what follows ("Here's everything running right now:"). A bare heading makes the reader infer the subject.
   - State both constraints in the tool schema AND the system prompt, not just one. A schema with no guidance on what a heading should be leaves the model free to use the row's own subject matter as the title, which is exactly what it does.
5. For a request explicitly described as a “small single forwardable message,” return exactly one self-contained plain-text message: no preamble, no analysis, no bullets unless they materially improve forwarding, and no extra evidence section. Include only the exact product/release, verified user-visible changes, the release URL, and at most one concise caveat.
6. When the owner asks for the fullest platform-change announcement, preserve all material architecture, reasons, scope, rollout, and current-status details; if delivery limits require it, split only at logical section boundaries and label the parts.
7. Truthful status: process exit/self-report is not acceptance.
8. Build the card from embed-native structure rather than markup. `#`/`##`/`###` headings, `-` bullets, and `>` blockquotes do **not** render inside a Discord embed field — they survive in `content` only. The renderable set is `**bold**`, `*italic*`, `` `inline code` ``, and fenced ` ``` ` blocks. Map each section of a long document onto its own **field** (`name` = the heading), body re-expressed as plain lines or inside a single fence, and report the adaptation — the owner wrote those headings and needs to know they became field names.
9. When the owner asks to rewrite an existing page **professionally**, restructure rather than retitle: repair heading-vs-field mapping, sentence-case every line, and give every section a terminal period. "Professional" means clean structure and consistent punctuation, not colder tone and not less content.
10. **Discord renders markdown in message content, but a NARROW subset — and it is not the same subset as an embed field.** Renders: `**bold**`, `*italic*`, `__underline__`, `~~strike~~`, `` `inline code` ``, fenced triple-backtick blocks (a language tag on the same line as the opening fence enables highlighting), `>` blockquote, `>>>` quote-rest-of-message, `||spoiler||`, `#`/`##`/`###` **headings (Discord has supported these since 2023)**, `-#` **subtext (small grey line, added 2024 — needs the space)**, `-`/`*` bullets, `1.` numbered lists, `<#channel>`/`<@user>` mentions, `[label](url)` masked links, and `<t:epoch:R>` timestamps. Does NOT render: **markdown pipe tables** (the highest-frequency mistake — a `| col |` table arrives as literal pipes and `|---|` dashes), **`####` or deeper** (renders as plain text with visible hashes), **`---`/`***` as a horizontal rule** (renders literally — there is no divider syntax; use a blank line or a `###` heading), **`- [ ]` task lists** (bullet with literal brackets), **nested quotes** (`>>` does not stack; `>>>` quotes everything after it), HTML tags, `![alt](url)` (paste the bare URL so Discord embeds it), setext underlines, and nested bullet indent past one level.

    **Keep any persona or prompt's description of this subset ACCURATE — an understated list silently forbids good formatting.** A bot persona that stated "Discord does not render `#` headings" (true when headings did not exist) suppressed every heading the model could have written; measured over 200 turns it emitted bold and hyphen bullets and nothing else — zero headers, zero subtext, zero paragraphs, zero numbered lists — which reads as one dense monochrome wall. The renderable set changes with the platform, so state it from the current docs, not from memory, and prefer giving the model explicit *structure* vocabulary (heading, subtext, numbered steps, blank-line paragraphs) over a list of prohibitions.

    **A message that splits must not split inside any span.** Every Discord message renders independently, so an unbalanced pair shows the markers literally in BOTH halves. Fences, `**`, backtick, `__`, `~~`, `||` and single-asterisk `*italic*` all count — a splitter that checks only the first three passes every test written against bold and fails silently on underline, strike, spoiler and italic. The complementary trap: a recovery path that searches *backwards* from the cut finds the OPENING marker and truncates the chunk immediately after it, reproducing the exact unbalanced split the parity check just refused. Search FORWARD from the cut for the closer, and gate every candidate boundary on the parity of all seven markers.

    For tabular facts — a list of servers, versions, prices — write each entry as a **bold name on its own line with indented plain detail lines under it**, never a table:

    ```
    **Linggango**
      - Address: `linggango.vonix.network` (port `25722`)
      - Version: Forge 1.20.1 – V6.6.54b
    ```

    When the text comes from a model rather than from you, a policy instruction is not enough — the model defaults to tables for tabular facts. Convert deterministically in the output path (`nyx/discord_fmt.py` for the Nyx bot), leaving fenced blocks and prose untouched.

    **Tables are not the only shape that arrives broken.** The second failure is inline-bullet collapse: the model writes several bullets onto ONE line separated by ` - `, so Discord renders a paragraph full of literal dashes —

    ```
    ...portal option: - **Elythia** — ride a Brown Ant. - **Cavaryn** — ride a Termite.
    ```

    A system-prompt section that says "put each fact on its own line" does not prevent this; it was present verbatim in the deployed SOUL and still failed. Enforce it in the output path. Split before a bullet marker only when it is preceded by sentence-ending punctuation (`. : ) ! ? ;`) AND followed by a space then a capital or `**`. That guard is what keeps `well-being`, `e-mail` and `1.21.1` intact — a naive `split(" - ")` corrupts all three. Skip fenced blocks entirely, and assert an already-formatted reply is byte-stable so the pass is idempotent and safe to run on every turn.

    Generalise the pattern: when a reply SHAPE matters, a prompt rule is a wish and the output stage is the contract. Verify a formatter by feeding it the exact malformed string the model actually produced, not a hand-written sample of the malformed idea.

    **Runaway emphasis markers render literally, and they defeat your own detectors.** A model asked for a "label: detail" list emits `****Flame Dragon****` — four asterisks, not two — and Discord shows that as bold-wrapped asterisks. Normalise before anything else inspects the text: collapse an even run of four or more asterisks around a single span to `**span**`, and convert an ATX `##` heading (including one glued to the end of a sentence, `grouped by species. ## Flame Dragon`) to bold, because Discord does not render headings inside a one-line paragraph context the way a document does. Do this in the same output pass and *before* any pattern match that counts `**` pairs — a detector that counts two-asterisk pairs silently skips every four-asterisk label, so the fix appears not to fire.

    **A bold label on its own line is a list item missing its marker.** `**Flame Dragon**` followed by indented `- Dragon: …` lines renders as floating bold text with no bullet, which reads as broken structure. Line by line this is identical to a single `**Pick one**` heading above a set of options, so the decision cannot be made per line — decide over the whole reply: two or more `**label**`-then-bullet groups means a roster and every label gets a `- ` marker; one group stays a heading. A detected roster's FIRST label has nothing above it, so include the start-of-output case or the list opens with floating bold anyway.

    **Implement that output stage in-process, NOT as a tool the model calls.** A tool call is a full model round-trip — measured on a live bot at 2–3 s per extra round — so routing formatting through one makes every formatted answer slower than the malformed version it replaces, in a service whose whole cost is already ~44% tool time. A deterministic pass over the reply costs tens of microseconds. Expose a *shape* tool only for layouts the model genuinely must choose (a card vs steps), and let the always-on renderer handle lists, headings, tables and bullet collapse.

    **The model can and will skip an optional formatting tool entirely.** Measured on an 11-tool turn: not one call to the shape/format helper, so the reply shipped with four-asterisk labels and a bulletless roster despite the tool being available and described. A renderer the model may decline to call is not a guarantee; only the always-on output pass is. When a formatting defect survives a schema-and-prompt fix, this is the reason — move the rule into the renderer.

### Staff- and policy-facing page register

A staff guidelines page, rules page, or any copy that will be quoted back during enforcement is not a chat message. Write it so a stranger could apply it on day one:

- **Professional register, always:** full sentences, sentence case, no lowercase-fragment lines, no slash-shorthand unless it is a literal command (`/co i`, `/invsee`). Lowercase fragments are the owner's composition style, never the published register.
- **Match every rule to a real capability.** Confirm each referenced command, permission level, and content area exists in live config before it goes in. A plausible-sounding `/command` trains staff to use something that does not exist, and an invented punishment tier contradicts the real policy.
- **Write unverifiable specifics qualitatively, then say so.** When the request implies details you cannot confirm (ban durations, appeal windows, ranked tiers), keep the rule qualitative and tell the owner plainly which detail you softened and why — then offer to PATCH the exact values in once he supplies them. Do not block on it and do not invent it.

### Owner-facing inventory mode

When the owner asks to "list everything carefully," make it easy to scan in Discord, or explicitly requests `#` separators:

- Prefer plain Markdown over an embed unless an embed is separately requested.
- Separate logical sections with visible separators such as `# ==================== SECTION ====================`.
- Put related path, size, timestamp, status, and rationale lines together in a fenced `text` block; do not scatter one path per inline code span.
- Separate `LIVE/PROTECTED`, `HOT`, `CANDIDATE`, `UNKNOWN`, and `NOT INCLUDED` sections. Show exact absolute paths and exact bytes plus a human-readable size.
- For duplicate artifacts, show the retained copy and the manifest/hash evidence that makes the deletion candidate safe to distinguish.
- End with an explicit mutation status (`nothing deleted` or exact effect), the proposed allowlist tiers, and the owner decision still required. Do not turn a list-only request into a mutation.
- If the message would exceed the delivery surface limit, split at section boundaries without omitting paths; keep each section independently understandable.

## Progress and review reports are PROSE, not dumps

For a status, progress, or "what did you find" report the owner wants **plain prose
with real line breaks**: a short paragraph per item, saying where it stands, what the
evidence showed, and what is blocking. He will say so directly — *"plain prose, no raw
tool dumps"*, *"plain prose with proper line breaks"* — and asking twice means it was
not honoured the first time.

- **Never paste tool output, JSON blobs, log lines, or command transcripts into a
  report.** Translate them: "`cargo test` — api 261, bot 175, discord-mcp 170, 0
  failed" is a sentence; the raw `test result: ok.` block is a dump.
- **Structure that helps:** one bold lead-in per item naming the outcome, then prose.
  A short bulleted list or a small key/value block is fine when the content is
  genuinely enumerable (a status per workstream, a set of changed paths) — the ban is
  on *machine output*, not on all structure.
- **Lead with the outcome and the evidence that proves it, then the caveat.** Name the
  measured number and how it was measured, and state plainly what was NOT verified
  rather than letting a green sentence imply coverage it does not have.
- **State findings you did not fix, and why.** "Recorded, not fixed" is a first-class
  section: an owner reading a security or correctness report needs the open items
  separated from the closed ones, with the reason each was held (changes deployment,
  needs his decision, out of scope).
- **Correct your own earlier claim in the same voice.** If a prior report attributed a
  cause that later evidence disproved, say so in prose and give the real mechanism;
  do not quietly restate the corrected version as if it was always the finding.

This applies to review/audit reports too: severity-graded prose ("must-fix before
public traffic / should-fix / notes") with the asset and mechanism named, not a
scanner transcript.

## Show the work in ONE self-editing message

For a slow assistant reply, a single message that is created once, edited as work
progresses, and finally replaced by the answer — rather than a stream of new messages
or token streaming. Ask for it when the owner wants "a view into its work" or a
progress indicator that stays up.

**Progress per ROUND, not per token.** Token streaming is the obvious answer and usually
the wrong one: measured on a live bot, answer generation was 1–4 s of a turn whose p50
was ~12 s and p90 ~57 s once tools were involved. The wait the reader notices is the
tool/integration work, so streaming text covers only the tail of it while spending the
whole edit budget on the fastest part. Stream the *work*, not the words.

**A typing indicator is not a progress mechanism.** Discord clears it after ~10 s, so a
POST made once at turn start leaves a 40 s turn showing a frozen indicator — and a
configured re-arm interval that nothing calls is the classic version of this bug (the
constant and its unit test can both be right while production posts exactly once). If
typing stays in use, run it in its own task re-arming on an interval under 10 s and
abort that task before delivering, so it does not flicker after the message lands.

Non-negotiable rules:

- **Create on the first update, EDIT every one after.** The finished answer `PATCH`es
the same message id. Posting a second message for the answer defeats the shape.
- **Throttle to Discord's edit budget (~5 edits / 5 s per channel)**, and coalesce
  updates inside the interval to the **latest** text — never a queue. A queue replays
  stale lines after the work already moved on. ~1.2 s between edits is the practical
  cadence.
- **If no message was ever created, POST the answer.** Never drop a reply because the
  cosmetic layer failed; and `finish` must report whether the edit actually LANDED,
  because returning success on a failed edit makes the caller skip delivery entirely.
- **The status line is bounded and short (~120 chars, one line).** It is a status, not a
  summary; long text makes the channel jump on every edit. Map internal tool ids to
  player-facing verbs ("checking who is online"), never print a raw `vonix_*` name.
- **Scope the progress sink to the TURN, not the process.** A shared service handling
  concurrent turns cannot hold one progress field — turn A's status lands in turn B's
  message. Use a per-turn task-local (or equivalent request scope) and set it before
  dispatch.

See `references/self-editing-progress-block.md` for the placement logic, the coalescing
state machine, and the simulation harness that proves one POST plus N edits.

## File and artifact delivery

To send files (jars, zips, PDFs, checksum lists) to the user, put one `MEDIA:/absolute/path/to/file` line per file directly in the reply text — they arrive as attachments. The MEDIA: token is reply-text content only: executing it through the shell yields `command not found` noise and sends nothing. Before sending, stage all files into one directory (copy from build/release dirs and drop stale or stray artifacts — filename similarity is not identity), write a `SHA256SUMS` next to them, group them under short bold headers, and tell the recipient to verify with `sha256sum -c SHA256SUMS` after download.

## Direct bot-token REST send (the always-available route)

The configured Discord connectors are not always authorized in a given session
(a send can fail with `CONNECTION_REQUIRED`), and the gateway's own plugin tools
may be read/admin-only. Do not report Discord posting as unavailable on that
basis. When the owner's bot token is present in the environment
(`DISCORD_BOT_TOKEN`), send straight to the REST API:

```python
import os, json, urllib.request
tok = next(l.split('=',1)[1].strip()
           for l in open(os.path.expanduser('PATH_TO_ENV'))
           if l.startswith('DISCORD_BOT_TOKEN='))
req = urllib.request.Request(
    f"https://discord.com/api/v10/channels/{CH}/messages",
    data=json.dumps({"content": msg}).encode(),
    headers={"Authorization": f"Bot {tok}", "Content-Type": "application/json",
             "User-Agent": "<AppName> (https://<site>, 1.0)"},
    method="POST")
```

- Send a real `User-Agent`; the default urllib UA is rejected by Discord.
- Never print or echo the token.
- **Read back on the returned message ID** (`GET .../channels/<ch>/messages/<id>`)
  and confirm `author.bot`, `channel_id`, content length, and the mention fields.
  HTTP 200 on the POST is transport, not delivery.
- **Message `content` is capped at 2000 characters; a hair over returns a bare
  `400 Bad Request` with no field detail.** Long announcements therefore go as an
  ordered sequence of chunks, not one body: split on blank-line / section
  boundaries, `assert len(chunk) <= 2000` *before* sending, keep the heading on
  chunk 0, and never split mid-sentence or mid-bullet. Embeds have their own
  bounds (see Verification) — do not confuse the two.
- Read back **every** chunk ID in the same pass and assert the returned `content`
  is byte-identical to what was composed. One successful POST per chunk proves
  transport per chunk, not that the sequence reads correctly or that Discord
  stored what was sent.
  **Compare after normalizing the trailing newline:** Discord strips a single
  trailing newline, so a composed 658-character body reads back as 657 with every
  character identical. An exact `back['content'] == body` assertion fails on that
  alone and reads like a corrupted post. Assert
  `back['content'].strip() == body.strip()` plus an equal non-whitespace character
  count, and report the one-character difference explicitly instead of calling the
  delivery mismatched or silently loosening the check.

### Mentions — never mass-mention without explicit owner authority

Default to **no ping**. `@everyone`/`@here` goes out only when the owner says so
in that request — an upgrade/maintenance post does not imply one, and adding it
unasked pings the whole guild. Ping a specific role only when asked.

- Always pass `allowed_mentions` explicitly, e.g. `{"parse": [], "roles": [ROLE]}`
  for a role mention or `{"parse": []}` for none; never rely on the default parse.
- **`allowed_mentions` only authorizes — the `<@&ROLE_ID>` token must be in `content`.**
  With `roles` passed and no token in the body the POST still returns 200, the stored
  content matches what you sent, and `mention_roles` reads `[]`: nobody is pinged. Read
  `mention_roles` on the returned message and treat `[]` as "the ping never happened".
- **Editing a message does NOT fire or clear a mention** — `mention_everyone` on a
  later GET reflects the message content, so to remove an unwanted ping you must
  `PATCH` the content *and* re-read `mention_everyone` to prove it cleared. A
  successful PATCH alone is not evidence. The same rule means a post that shipped
  without the role token cannot be fixed by an edit: delete the bot's own message
  (re-GET → 404) and repost with the token, then report the superseded id.
- A role with `mentionable: false` still renders and **still notifies** when the sender
  holds Administrator or Mention Everyone — the bot's own permissions decide, not the
  role flag. Probe it and prove with `mention_roles`; do not report "not mentionable, so
  no ping". Only when the sender lacks those permissions does the mention render silently.

Resolve role/channel IDs from live state (`list_roles`, `list_channels`) rather
than guessing; a wrong snowflake pings the wrong audience.

**Probe that the sending bot can post to the target before composing.** Reading a
channel is not permission to write to it: an announcement-type channel commonly
denies `SEND_MESSAGES` to `@everyone`, so a bot that can fetch history gets 403 on
send. `POST /channels/{id}/typing` is the cheapest probe (204 = can post, 403 =
cannot) and leaves no message behind. Then send from the bot that already posts
there — a message from an unfamiliar bot reads as phishing. If the usual poster
cannot post, say so and name who can, rather than silently sending as a different
identity.

### Toggling an existing message between ping and no-ping

To remove a mass mention from an already-sent message, `PATCH` the content with the
`@everyone` token wrapped in a spoiler (`|| @everyone ||`) or dropped entirely. An
edit **does not notify**, so a correction never pings anyone. Re-read the message and
report the live state rather than describing the edit.

Do not treat the read-back field as ambiguous: `mention_everyone` comes back `true`
whenever the `@everyone` token is present in the body, **whether or not it is
spoiler-wrapped and whether or not any notification fired**. A spoiler-wrapped
`@everyone` still never notifies. Read the convention from sibling posts in the same
channel and match it rather than inventing one; if the field and the notification
behavior disagree, report the *notification* result (which is what the owner means by
"no ping") and note the field value as the raw API reading.

A post intended as "no ping" is better written with **no `@everyone` token at all**.
Spoiler-wrapping only controls the notification, not the rendered audience line.

## Route by need

| Need | Load |
|---|---|
| Pass/fail, control-plane, or status card | `discord-status-cards` |
| Native embed, `EMBED:/path.json`, or plugin delivery | `discord-hybrid-embed-delivery` |
| Official Vonix announcement | `venary-admin-api` |
| Bot token storage, event-env quirks, cross-bot identity | `references/discord-events-env-and-token-sourcing.md` |

## On-demand references

- `references/message-components.md` — component types 1–23, the `1 << 15` Components V2 flag and its irreversible/`content`-disabled traps, the SDK support matrix (Twilight yes, Serenity dev-only), and the display-first phasing. Load when a reply should be a card, a select menu, or buttons rather than text.
- `references/delivery-surfaces.md` — target-channel routes, REST normalization, admin-update voice, and delivery verification.
- `references/private-repo-update-posting.md` — R3 source-pinning and read-back gate for target-channel updates.
- `references/discord-announcement-voice.md` — official/public announcement voice and secret-safe token sourcing.
- `references/option-legibility.md` — making options self-contained, and headline framing: the owner's stated framing is the headline; keep a dictated line verbatim.
- `references/discord-events-env-and-token-sourcing.md` — where a bot's token lives for the direct REST route, the `bytes`/double-encoding signature, config field-name-only scanning, and confirming the sending bot identity via `/users/@me`.
- `references/hermes-cli-discord-send-and-readback.md` — live CLI capability discovery, server/channel ID mapping, authorized fallback sending, message splitting, and exact Discord read-back.

Load a reference only after the route is selected.

## Official Vonix announcement execution

When an owner asks to announce in a Vonix-owned Discord channel, do not claim that Discord posting is unavailable if the approved Venary route and scoped credential are present. Resolve the exact channel snowflake, send through the official Vonix/Venary bot route, and verify the exact target by an independent channel-history read-back before reporting delivery. Player copy for maintenance: human, friendly, non-developer. No hashes, MCASelector, NFS, ticks, or Sol verdicts in the player channel. Put job IDs and internal ceilings in the named progress channel.

### Verify a Minecraft server's live status before announcing "live"

Never let one pinger decide whether a server is up. `api.mcsrvstat.us/3/<addr>` returns
`online:false` with `"Unknown problem with returned server data"` on plenty of live
NeoForge/modpack servers, and a raw Python handshake that pipelines the handshake+status
packets in one `sendall()` gets a 0-byte close on the same servers. Cross-check with
`api.mcstatus.io/v2/status/java/<addr>` (returns `online`, `version.name_clean`,
`players.online/max`, `motd.clean`, and the resolved `srv_record`). Two pingers disagreeing
means the server is up and the failing pinger is wrong — say so in the report instead of
telling the owner his server is down. The SRV record also resolves the address to the
node host:port, which confirms a "backup" direct IP:port belongs to the same server.

### Announcing a cause or a fix that is not shipped yet

A technical finding is not a deployment. When the owner asks to tell players about a "possible cause and
fix", the copy must carry the status honestly and must not read as "fixed":

- Describe the supported cause in plain player language; label an unresolved cause as suspected. State that data was unaffected only when preservation evidence supports it.
- Match the patch wording to completed evidence: use "built" for an artifact that exists, and qualify testing by its actual scope. Do not turn a reduced-stack test into "verified with the modpack," promise a quiet-window installation that is not scheduled, or imply the patch is live.
- IF publication or a role ping is conditional on a verified fix, THEN check that condition against the exact candidate before sending either. If required reproduction/compatibility or acceptance gates remain open, prepare a clearly labeled draft and hold both the post and ping; "a fix is on the way" is not a waiver of the condition.
- Keep a progress announcement separate from maintenance: say whether the patch is live, acknowledge symptoms may continue, and announce maintenance separately only when authorized. A progress-post request does not start a countdown.
- Include a fallback plan, client-install requirement, or no-wipe/no-reset assurance only when verified or explicitly decided; do not invent reassurance to complete the template.
- Keep internal gate vocabulary and hashes out of the player copy. Do not use "fixed" / "resolved" while the fix remains a candidate.

### Reconcile the requested version against live state before composing

An owner usually knows the version they *deployed*; the announcement must state the version the server *actually runs*. Before drafting, read the live `mc_servers` row and the public API for the named address and compare against the requested version. Three outcomes, and only one of them is a metadata edit:

- live row already shows the requested version → **version-only announcement, no database change, no server-list publish**; the live workflow already bumped the row and auto-republished the card. Do not write the same value again as "confirmation".
- live row shows an older version and the server is genuinely updated → bump via the modpack-meta endpoint, then confirm the auto-republish, then announce.
- live row and request disagree in a way that changes what players should do → stop and ask; a wrong version in a player channel sends people to a pack that cannot join.

Announce the version string exactly as the row renders it, and confirm the `#server-list` card too — it is rendered from the same row, so a matching card is independent evidence the site and Discord agree. When the row was already current, record the database effect as `NONE_PERFORMED` rather than claiming a bump you did not make.

Announcing a *newer* version than a public modpack index visibly offers is normal (the author uploads and indexes lag); do not assert the file is already downloadable if you could not confirm it, and surface the uncertainty to the owner as a one-line choice instead of silently picking a wording.

### Credential sourcing for the Venary admin route

The admin PAT is the `VENARY_ADMIN_KEY` entry in `/root/.hermes/.env`; read it by name and never print it. Do not load `/root/.hermes/config.yaml` looking for a `venary` MCP-server block — the MCP roster on this host is pterodactyl and curseforge only, so `cfg['mcp_servers']['venary']['env'][...]` raises `KeyError`.

Reference read-back and no-duplicate recovery: `references/official-vonix-announcement-readback.md`.

### The owner's prompt is a SPEC, not the copy

The owner writes in clipped fragments (often one-handed, mobile, or mid-task) and
expects the agent to supply register. Treat his words as the **facts to convey**,
not the **wording to send**. Never ask him to rephrase, and never mirror his
compressed syntax into a player-facing post.

- Expand fragments into full, warm sentences; add greeting, thanks, and sign-off
  where the channel warrants it.
- Keep every fact he supplied, drop nothing, and add no new claim he did not make.
- When his phrasing would state something you cannot verify, keep the *community*
  meaning and soften the *technical* assertion rather than repeating it — e.g.
  "mod meant for the other server" instead of a specific version claim you did not
  confirm. Say plainly in the report which detail you softened and why.
- Ask for clarification only when an ambiguity changes the effect (wrong channel,
  wrong audience, wrong claim). Register is never a reason to ask.
- **Fix his typos in product/perk names; never publish them verbatim, and never silently.**
  A clipped or dictation-mangled name ("Particals") goes out in correct form ("Particles") and
  the report names the correction in one line so he can reverse it. Copying the typo into a
  player channel is the worse error: it becomes the name the community repeats.

### Direct owner announcement mode

When the owner supplies the exact target channel and release identity, then says “just announce it” or equivalent, treat that as a request for immediate execution—not a request for another planning or approval turn. Keep the required safety gates compact: validate the bounded candidate, check for an equivalent recent announcement to avoid duplicates, send through the official route, and perform the exact channel-history read-back. Do not burden the owner with optional diagnostics, implementation detail, or a draft-review loop unless a gate fails or the requested copy is materially ambiguous. Report only the delivery result, message ID, and any concrete blocker; do not claim delivery from transport success alone.

IF the owner already accepted a live player announcement (`it was good` / do not worry about it), THEN do not edit, retract, or replace it because a later Sol wording review is `CONDITIONAL`. Apply wording fixes only to **unsent** countdown payloads. A follow-up correction in the player channel requires a separate explicit owner ask.

Do not call a hours-long prune “briefly,” “same night,” or “a few hours” when the pinned floor is many hours. Player copy may stay qualitative; do not smuggle engineering duration claims that Sol already rejected into later auto-posts.

Treat the transport response as provisional: the bulk-send route may return only `{ok: true}` and may not write a usable entry to the generic admin audit feed. Delivery requires a fresh history match on channel ID, bot author, intended title/body, and message ID. If an equivalent owner announcement is already present, do not create a duplicate; report the existing message and the unverified transport attempt honestly.

See `references/official-vonix-announcement-readback.md` for the route shape, evidence contract, frozen live-copy rule, and no-duplicate recovery rule.

For owner-authorized fallback delivery through the live Hermes CLI, see `references/hermes-cli-discord-send-and-readback.md`. Verify `hermes send --help` and `hermes send --list discord` before refusing delivery; preserve the exact server/channel mapping and independently read back every returned message ID.

## Sequenced shutdown / backup / release announcements

For an owner-authorized Minecraft shutdown workflow with a later world release, treat announcements as separate milestones:

1. After the server is independently confirmed offline and backup work has actually started, send the shutdown + backup-start embed immediately to the pinned target channel. Say that release is planned/pending; do not wait for archive acceptance.
2. After the release candidate passes fresh integrity, content, and publication gates, send a separate release/download embed.
3. Verify each send with both the API response and a fresh channel-history read-back matching the intended embed. A successful POST alone is not delivery proof.
4. If an explicitly requested first milestone was omitted, correct it as soon as detected through the official Vonix/Venary embed route. Do not claim it was sent without the message ID and read-back evidence; do not substitute a plain Hermes message.

**Execution-order pitfall:** treat a direct owner request for the first milestone as an immediate side effect. Do not defer it behind long-running transfer/hash/trim work or merely note it in a todo list. Draft → send → read back the shutdown/backup-start embed before continuing the artifact workflow.

## Verification

Before calling an embed delivered:

- validate Discord embed bounds (title ≤256; description ≤4096; ≤25 fields; field name ≤256; field value ≤1024; total text ≤6000);
- verify the intended delivery surface rather than assuming all Discord tools share the gateway plugin;
- capture status and message id;
- for direct REST delivery, require HTTP 200 and returned `embeds` length ≥1;
- visually inspect a new or changed route, or obtain operator confirmation;
- preserve a failed raw-tag test unless deletion is explicitly authorized; it is audit evidence.

## References

- `references/delivery-surfaces.md` — known delivery paths, API-shape normalization, and failure signatures.
- `references/discord-announcement-voice.md` — token sourcing shell recipe + public SaaS announcement voice vs system-notif voice.

For converting a supplied markdown document or playbook into an embed, load `discord-hybrid-embed-delivery` and its `skill_view(name='discord-hybrid-embed-delivery', file_path='references/markdown-doc-to-embed-mapping.md')` — embeds render a narrow markdown subset, so headings, blockquotes, and nested lists need explicit re-expression and the adaptations must be reported to the owner.
