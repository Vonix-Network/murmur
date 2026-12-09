# Audience and platform curation

Decision rules for turning one approved master concept into audience- and
location-specific variants. Load this when a request says "curate for X
audience" or "target these platforms/regions", or when a campaign needs more
than one destination.

## 1. The five axes (define all five before writing a word)

Every variant is pinned to a tuple. If any axis is blank, the variant is a
draft, not a candidate.

| Axis | Values | Why it changes the copy |
|---|---|---|
| Audience | prospect, returning-player, paying-customer, creator, staff, press | Vocabulary, proof needed, CTA strength, tolerance for jargon |
| Platform | Discord, YouTube, X, Instagram, TikTok, Reddit, CurseForge, Modrinth, Venary feed, site | Format, length, media type, link behavior, moderation norms |
| Location | guild/channel, subreddit, project page, country/region | Who is in the room and what is already pinned/normative there |
| Locale | BCP-47 tag (`en-US`, `pt-BR`, `de-DE`) | Language, date/number format, formality register |
| Timezone | IANA zone (`America/New_York`), never `EST`/`UTC-4` | Scheduling and "opens Friday" claims |

Locales are tags, not countries. One country can carry several locales; never
derive locale from a country guess.

## 2. Audience segmentation that actually changes output

Segment by **relationship to the thing being announced**, not demographics:

- **prospect** — needs what/why/when in the first line, proof, and a low-friction
  next step. Never open with internal names or patch abbreviations.
- **returning-player** — needs *what changed for me*: carry-over, wipe status,
  breaking changes, migration steps. Skip the pitch.
- **paying-customer** — needs entitlement, price/tier effect, and refund/support
  path. Any claim here is a commercial claim; verify it or drop it.
- **creator** — needs assets, embargo, credit rules, and a hook they can reuse.
  Give a clip-able moment, not a paragraph.
- **staff** — needs the operational fact, the boundary, and what to do when a
  user pushes back. No marketing voice.
- **press** — needs dates, numbers, quote-attributable facts, contact. No emoji.

Rule: if two audiences receive the same text, one of them is wrong. The master
concept is shared; the copy is not.

## 3. Platform profile (per destination, recorded before authoring)

For each platform record: format slot (short post / long post / title+body /
thread / video metadata), hard limits with a source URL and retrieval date,
media aspect ratio, link behavior (inline, first-comment, bio-only, none),
hashtag convention, emoji density, CTA that actually exists in that
environment, and moderation sensitivities.

### Verified limits (read from official docs 2026-10-23)

- Discord message `content`: **up to 2000 characters** —
  <https://docs.discord.com/developers/resources/message>
- Discord embeds: **up to 10 rich embeds**; combined `title` + `description` +
  `field.name` + `field.value` + `footer.text` + `author.name` text across all
  embeds **must not exceed 6000 characters**; `field.name` 256, `field.value`
  1024 — same page.
- YouTube `snippet.title`: **maximum 100 characters**, all valid UTF-8 except
  `<` and `>` — <https://developers.google.com/youtube/v3/docs/videos>
- YouTube `snippet.tags[]`: each tag **maximum 500 characters** — same page.

Everything else (X, Instagram, TikTok, Reddit, Bluesky, CurseForge, Modrinth,
Twitch, Venary feed) is **UNVERIFIED** in this skill. Do not quote a number
from memory. Either fetch the current limit with `web_extract` into the
project's platform profile and record URL + retrieval date, or run the gate
with `--allow-unverified` and label the limit `UNVERIFIED` in the candidate.

## 4. Location targeting rules

- A platform is a location only at the *surface* level. Curate to the exact
  surface: a specific Discord channel, a specific subreddit, a specific project
  page, a specific Venary feed surface.
- Read the destination before writing: pinned messages, last 20 posts, channel
  topic, subreddit rules. Those are the local norms and they outrank generic
  platform advice.
- Geographic targeting must state its mechanism: which language, which
  timezone, which service region. "Global" is not a target; it is an absence of
  one and usually produces en-US for everyone.
- Never geo-restrict a claim you cannot enforce (regional pricing, regional
  server availability) — verify from the live system or omit.
- Localize, do not translate word-for-word: keep brand terms, product names,
  and command syntax fixed; translate connective prose only.

## 5. Adaptation ladder (one master, N variants)

1. Freeze the **master concept**: single claim, single CTA, single date/time with
   an explicit timezone.
2. Derive per-audience copy — this is where wording forks.
3. Derive per-platform framing — length, format slot, link placement, hashtags.
4. Derive per-locale text — only after 2 and 3 are settled.
5. Keep the master in the candidate bundle, separate from the variants, so a
   later review can see what was intentionally changed.

Changing audience or platform invalidates the old variant; produce a successor
variant, do not patch the approved text in place.

## 6. Anti-patterns (each is a gate failure, not a style note)

- One caption blasted to every platform with the links stripped.
- "Link in bio" on Discord, "react below" on a blog, "comment to enter" where
  comments are disabled.
- Hashtag stuffing on a platform whose discovery is not hashtag-driven.
- Emoji density copied across audiences (staff and press get none by default).
- Character limits recalled from memory instead of the pinned profile.
- A single 16:9 asset reused for vertical surfaces without a re-cut.
- Assumed-global English for a community with a declared non-English locale.
- Machine-translated brand or command tokens.

## 7. Deterministic gates

Run the bundled gate through the `terminal` tool:

```bash
python scripts/copy_gate.py <plan.json> [--allow-unverified]
```

It fails closed on: missing required fields, unverified platform limits (unless
overridden), body/title/tag over-limit, malformed BCP-47 locale, non-IANA
region/city timezone, unknown audience outside the plan, hashtag over-count,
links outside the allowlist, missing disclosure, forbidden claim patterns,
zero-width/bidi/tag characters, duplicate variant IDs, and duplicate copy after
normalization. Exit 0 = PASS.

The plan shape is documented by `templates/curation-plan.example.json`. Copy
that file per campaign; it is the machine-readable contract for the gate.

Gate PASS is a copy-correctness result only. It is not approval, not
publication, and not proof that a link resolves.

## 8. Verification

- Copy: gate exit 0 on the exact plan file, plus a human read of each variant's
  first line (the only line most audiences see).
- Links: read back each URL in the allowlist with `web_extract`; a 404 or a
  redirect to an unrelated page fails the variant.
- Published text: after an owner-authorized publish, re-read the live post and
  confirm expected length, truncation point, and link rendering. A successful
  send is not proof the text rendered as intended.
- Locale/timezone: confirm the scheduled send time renders as the intended
  local time in the destination's own display.

## 9. Return shape

Report per variant: `id`, audience, platform, locale, timezone, limit status
(`VERIFIED` with source / `UNVERIFIED`), gate result, and any owner action
still required. Counts come from the plan file, not from memory.
