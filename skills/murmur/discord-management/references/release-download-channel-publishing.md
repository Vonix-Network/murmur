# Release / downloads channel publishing (one pinned embed per product)

Use when the owner asks for a channel that lists downloadable Vonix software — "create X under <category> with separate embeds for A and B". The deliverable is a live channel with one pinned, self-contained embed per product, and version facts that match the release list at the moment of sending.

## Ground truth before composing

Never write version numbers, build matrices, or download URLs from memory, from a repo README banner, or from an earlier session. Read them live:

```bash
# release list: tag, stable/pre-release flag, publish date, asset count
gh api repos/<owner>/<repo>/releases --jq '.[] | "\(.tag_name)|\(.prerelease)|\(.published_at)|\(.assets|length)"'

# assets: the filename carries the MC version and loader — read it, do not infer the naming pattern
gh api repos/<owner>/<repo>/releases --jq '.[] | .tag_name as $t | .assets[] | "\($t)|\(.name)|\(.size)|\(.browser_download_url)"'

# default branch, needed for any docs/ link
gh api repos/<owner>/<repo> --jq .default_branch
```

- Use the `prerelease` flag as the stable/pre-release boundary. Decide from the flag, not from the version number, and not from a README's "Current release" / "Published stable" line — those banners drift behind the release list. If they disagree, trust the release list and report the drift to the owner as a repo-doc issue.
- Resolve docs paths against the repo's actual default branch (`master` and `main` both occur in this account).
- Check that every link you are about to publish resolves (mod-wiki pages, docs files, SHA256SUMS) before sending, not after.
- Where the software is distributed from a **different** host than the one you reached for source, gather the facts where the auth lives (see `project-locations` for the Vonix GitHub route) rather than inferring from a stale checkout.

## Message shape

- **One message per product, each pinned.** Separate embeds are the point of the request: each product can then be edited or replaced independently. Never merge two products into one embed or one multi-embed message.
- Bare embed JSON candidate (no `channel_id`/`embeds` envelope), sha256'd immediately before the send.
- Field shape that makes a downloads post actually usable, in this order:
  1. `Latest release` — version, publish date, link to the release page.
  2. `Supported builds` — a fenced `text` block mapping MC version → loaders; this is the field staff actually read.
  3. a separately named field for any pre-release/beta lane, labelled as pre-release rather than presented as another stable option.
  4. `Install` — numbered steps plus the config file the first start generates.
  5. `Verify your download` — link to the release's `SHA256SUMS`.
  6. `Documentation` — mod wiki and the key docs files.
- Link the release page and the checksums; **do not attach the jars.** Release assets run 13–20 MB each with up to ten per product: attachments flood the channel, go stale, and can only be replaced by re-uploading.
- State server-side-only vs client-required explicitly — it is the first question a staff member has.
- Sentence-case field names, one idea per field, period-terminated lines. Do not dump the feature list: link the wiki instead.

## Effect order

1. Resolve the parent category by live snowflake; read the guild's channel set from direct REST and skip creation if the slug already exists.
2. Create the channel and read it back (`name`, `type`, `parent_id`, `topic`), confirming the parent's overwrites came with it.
3. Send each embed, then GET each message by its returned id and compare the embed by field name+value (Discord adds `inline: false`).
4. Pin each message and confirm the ids appear in `GET /channels/<channel>/pins`.
5. Report per-message ids, candidate hashes, and the exact read-back evidence; distinguish what is verified from what is merely intended.

## Later requests

When the owner says "add product C" or "update the version", reproduce the same field shape and re-read the release list for the fresh numbers — do not copy the previous post's version or build matrix forward.
