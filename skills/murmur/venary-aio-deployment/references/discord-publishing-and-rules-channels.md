# Publishing policy posts: rules and help channels

Use when the owner asks to write, reformat, or replace a Discord policy post —
server rules, a help/onboarding channel, a "how to apply" post. The channel that
governs behaviour is a policy artifact, not decoration, so treat it like a doc
change: read every existing source first, reconcile them explicitly, and never
destroy the previous version before the owner has seen the replacement.

## The destination is a locked file, not a one-off message

This is the single most important framing. On Vonix, a rules channel is rendered
into a **published page that the AGENTS.md lockfile protects**
(`vonix.network/legal/rules/`, built from `src/pages/legal/rules.mdx` in the
separate home-site project). Editing the Astro source is gated. So:

- **Publishing the Discord post and editing the website rules are two separate
authorizations.** Do the Discord half on a clear request; report the site-page
delta and let the owner authorize it separately. Do not treat "redo the rules
channel" as authority to break the page lockfile.
- The published page carries `effective: "TODO: owner — set effective date"` and
  has no language rule beyond `## 4. Keep chat readable`. A new rule invented in
  a Discord post therefore creates a **rules split** — say so and offer to
  reconcile, rather than silently diverging.

## Read every source before drafting

The rules exist in at least two places that disagree, plus possibly more:

| Source | Where |
|---|---|
| Owner/staff hand-written channel post | the rules channel itself, via `fetch_messages` |
| Published rules page | the home-site Astro project on the server — read the file over ssh |
| Any linked rules URL | posted in the same channel; resolve it to the actual source file |
| Owner's staff-requirements post | often a **different** channel or the same post |

The published page is a **built/foreign surface** — read the source file on the
server rather than fetching the rendered URL. Fetching `vonix.network/legal/rules/`
returned nginx-interstitial HTML (a challenge page), and re-fetching the same URL
is idempotent and will be refused as no-progress. Extract the MDX instead:

```bash
# note: this file uses em-dashes and apostrophes — keep the sed script in a FILE
# and rsync it over; inline heredocs inside an ssh single-quoted command hit
# quoting hell on the unicode/quote characters.
sed -n '6,48p' /var/www/VonixNetworkHome-v13-work/src/pages/legal/rules.mdx \
  | sed 's/&nbsp;/ /g; s/&amp;/\&/g; s/&mdash;/-/g' | grep -v '^[[:space:]]*$'
```

## Reconcile, and ask only about what is genuinely undecidable

Build a per-rule mapping, channel rule → page rule, and identify:

1. rules present in both (fold them, do not duplicate them);
2. rules **only** in the channel post — these are the real decisions;
3. rules **only** on the page (the page may have been updated since the post).

Ask about the deltas, not the whole design. Batch the questions into ONE `clarify`
call with the recommended option first. Then, critically: **if the clarify comes
back partly answered, do not re-ask the remainder** — proceed on the scope the
owner did answer and state the assumption in the report. See the blast-radius rule
in SKILL.md.

## Keep the old post until the owner confirms

When replacing an existing rules post: **post the new embed, then stop.** Do not
delete the old message, and do not blanket-replace the channel. The owner may want
to diff, copy text, or veto wording. Sequence:

1. Post the new embed as a **new message** (never by editing the old one).
2. Read it back and name it as a draft in the report.
3. List exactly which message ids would be removed on confirm.
4. Wait. Delete + pin only on an explicit "confirmed".

Then on confirm: pin the new one first, re-read the pin list, and only then delete
the superseded messages. Deleting the only copy of a rules post with nothing pinned
leaves the channel empty.

## Polling for a revision: marker in, marker out

The verified sender **refuses to post an identical embed** (that is the duplicate
guard). After an owner correction, the revision must differ or it is rejected. Keep
whatever carries the correction plus one trivial token that forces a hash change in
*both* copies of the text the sender compares — usually `description` (it does not
compare `color`, so changing colour alone will NOT clear the guard):

- a one-word header line, e.g. `Draft 2` or the added routing line;
- a footer suffix;
- the extra field itself.

Re-run `--dry-run` and confirm a **new** `candidate_sha256` before the real POST.
That digest changing is the proof you are posting a revision and not a duplicate —
which otherwise fails with `BLOCKED: an identical bot-authored embed already exists`.

## Folding an owner's post without rewriting his words

The hand-written rules post is the owner's own prose and is exempt from any copy
standard he sets (see SKILL.md — "this owner's own prose is exempt"). When folding
it into a formatted embed:

- **Fold, do not paraphrase.** Merging 11 loose numbered items into 10 numbered
  sections is consolidation, not editing — each rule keeps its substance.
- **Fixing spelling that the merge would otherwise preserve is defensible**
  (`boundries` → `boundaries`), but the overwritten text is now unrecoverable, so
  the corrected words must appear **in the report** as well as the embed. Say
  explicitly which spellings you changed.
- Moving an enforcement statement out of the rule list ("we enforce the spirit
  rather than the word") into the header/footer is legitimate — it is not a rule a
  member can break — but say that you moved it and why.
- Do not touch the website page's own text unasked; report it as a delta instead.

## Route support and appeals to the ticket channel

A rules post that tells members to "contact staff" is the failure mode — it sends
people to DMs. End it with explicit routing: open a ticket in the open-ticket
channel for reports, appeals, and questions; do not DM staff for support; do not
post reports or appeals in public channels.

One resolution to watch: if a rule text names a website appeals path ("Vonix Social
→ Appeals") **and** the footer routes appeals to a ticket channel, that is a visible
contradiction. Pick one primary route, make both mentions agree, and flag the
choice so the owner can overrule it.

## Verify the link targets, not just the id

Cross-checks worth running before claiming a post is correct:

- Every `<#id>` you embed resolves to the channel you think it is — the
  announcements destination (`discord_settings`), the ticket channel, the rules
  channel. Probe via a fresh read, never from the hand-written text.
- Topic names in a channel can be **unicode lookalikes** (`#hoոeypot…` with an
  Armenian `ո`). Key by snowflake, never by name.
- Mentioning a forum channel or a channel the bot cannot see renders as inert text
  rather than a clickable route — confirm the target exists and is readable.
