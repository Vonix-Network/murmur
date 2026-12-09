# Server-card artwork and the player list

Use this when the operator asks for artwork on a specific card, or asks where a
card's image/roster comes from.

> **The Venary Node publisher is retired.** `server/modules/discord/index.js`,
> `publishServerList()`, `POST /api/admin/discord/server-list/publish` and the
> `SERVER_LIST_IMAGES` map are all out of the live path. Everything here applies to
> the Rust publisher in `crates/api/src/discord_server_list.rs`. If a document or a
> memory says otherwise, that source is stale.

## Artwork: thumbnail, never image

```rust
embed["thumbnail"] = json!({ "url": icon });   // right side, small
// NOT embed["image"]                           // full width, below the fields
```

`image` renders a wide picture **under** the fields, turning every card into a
screenshot with text stapled above it. `thumbnail` sits beside the text.

**Never promote wide hero art into the thumbnail slot.** A landscape shot crops to
an unreadable strip; a card with no icon is better off with none. That is why there
is no hero fallback.

### Where the icon comes from

1. **`servers.icon` in `registry.db` — the manual override, always wins.**
2. Only when it is empty: **CFWidget**, `https://api.cfwidget.com/minecraft/modpacks/<slug>`,
   slugged out of `curseforge_url`.

CurseForge's own pages answer a bot with a Cloudflare challenge (`403`,
"Just a moment…"), so they cannot be scraped and there is normally no CF API key on
the box. CFWidget is the public key-free mirror of the same project data.

Rules that make the automatic pull safe:

- **Bounded and non-fatal.** Short timeout; a timeout, 404, `{"error":…}` body or
  missing thumbnail all resolve to `None`. Publishing must never fail because an
  avatar did not load.
- **Fetch in parallel**, one request per row that needs one.
- **Slug extraction is a security boundary** — `curseforge_url` is operator-editable.
  Strip query strings and trailing path segments, and reject anything that is not a
  plain `[a-z0-9_-]+` slug, or a crafted URL points the lookup at another host or
  path. Test traversal shapes (`.../modpacks/../../etc/passwd`) and non-modpack URLs.

Verify a resolved URL really serves an image before trusting it: expect `200` and
`image/*`. Forge CDN avatars can be animated GIFs (megabytes) — they render fine as
thumbnails, but flag it if a uniform still is wanted.

## Player list provenance

Names come from `crate::ping_entry` — the same function the site's picker calls —
resolved once per visible server at publish time. **No new data source, no new
polling:** a second ping path will disagree with the site.

The SLP sample is **not guaranteed complete**. Servers may truncate it, or replace
names with placeholders like `Anonymous Player`. That is the server's choice, not a
fetch failure, and it is why the count/name gap must be admitted rather than hidden
(see the `+N more` rule in SKILL.md).

If a complete roster becomes a hard requirement, the options are ranked by cost in
SKILL.md under "Player data: Pterodactyl's REST API does not have it" — RCON first,
console `list` polling last.

### RCON configuration (the preferred source)

Three optional columns on `servers`: `rcon_host`, `rcon_port`, `rcon_password`
(default port 25575; empty host means "use the server's own address"). All three
unset = behave exactly as SLP-only, so the feature is additive.

- **Seal the password with the panel-key envelope** (`encrypt_envelope` /
  `decrypt_envelope`, `PTERODACTYL_SETTINGS_KEK`). Do not introduce a second key.
- **`skip_serializing` on the row field.** No read path may return it, and a test
  should assert the plaintext never appears in a serialised row.
- **`COALESCE` the UPDATE.** A form cannot round-trip the secret, so `None` must
  mean *keep the stored value*; only an explicit empty string clears it. A plain
  assignment silently wipes a working config on every unrelated edit.
- Do not carry the sealed value back into the edit form (`to_input` passes `None`).
- Log the failure with the **host and port only** — never the password, and never
  the whole reply.

The reply parser is a whitelist (see SKILL.md): a `None` result is correct and
makes the caller keep the ping's counts.

## Verification ladder

1. Resolve the icon and confirm the URL returns `200` with an `image/*` type.
2. `cargo test -p api` — the module has tests for the thumbnail/no-image rule, the
   manual-override rule, slug hardening, the sort/count/cap/`+N` shapes and the
   message-chunking behaviour.
3. Build the release binary and prove the marker is in the artifact
   (`nm -C <binary> | grep -c player_field`). `strings` will **not** find markers
   containing non-ASCII characters such as the 👥 prefix or an em-dash.
4. Read the live message back through the Discord API and assert per card: has
   `thumbnail`, has **no** `image`, `👥` count matches the live ping, `+N more`
   present only when names were actually withheld.

## Pitfalls

- **Do not verify card images through an admin messages serializer that drops
  `image`** — `image.url: null` there proves nothing. Read the Discord API directly.
- **Never put the bot token in an ad-hoc script or a transcript.** Read it from
  `/etc/discord-mcp-admin.env` into a shell variable inside the command.
- **Do not grep `data/config.json` or its backups** while hunting Discord
  credentials; they hold live or stale secrets. If one leaks into output, redact
  the backup on disk and tell the operator to rotate — do not paste the value again.
