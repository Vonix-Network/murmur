---
name: vonix-server-list-discord-post
description: Publish or refresh the Vonix Minecraft server-list Discord post (cards, thumbnails, player list) via the Rust publisher.
license: MIT
author: Oro / Vonix
version: 2.0.0
category: vonix
---

<!-- provenance: hermes-oro:vonix/vonix-server-list-discord-post sha256:96bedaa29e258c4b; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: when_to_use -->
# Vonix server-list Discord publisher

The server list is published by the **Rust** web app, not Venary. The Venary Node
publisher (`POST /api/admin/discord/server-list/publish`, `publishServerList()` in
`server/modules/discord/index.js`) is **retired** — do not use it, and do not read
its old behaviour as current.

| | |
|---|---|
| Code | `crates/api/src/discord_server_list.rs` |
| Channel | `1557174102794698773` |
| Source of truth | `registry.db` → `servers` table |
| Trigger | automatic: startup + every registry create/update/delete/reorder |

Publishing is fire-and-forget (`republish_server_list_safe`) so a Discord outage
never fails an admin save. Verify with `journalctl -u vonix-webapp | grep
"server-list republished"`.

## Card anatomy

One message per run, one **embed per card**, footer embed last:

```
content:  ## 🎮 Vonix Minecraft Servers   (first message only)
embeds:   one per server, plus a trailing footer embed
```

Each card carries, in order: `⛏️ <name>` title, inline `🌐 Address` and
`🧩 Version`, optional `📦 Modpack`, optional `🔗 Links`, then the full-width
`👥 Players` field. The thumbnail is the pack's square icon.

## `icon` is a thumbnail, `hero_url` is not

```rust
embed["thumbnail"] = json!({ "url": icon });   // right side, small
// NOT embed["image"]                            // full width, below the fields
```

- `image` renders a wide picture **under** the fields, which turns every card into
a screenshot with text stapled above it. `thumbnail` sits beside the text.
- **Never fall back from a square icon to wide hero art.** A landscape shot in a
  thumbnail slot crops to an unreadable strip; a card with no icon is better off
  with no thumbnail.
- The registry `icon` is the **manual override and always wins**. Only an empty
  one triggers the automatic pull.

### Automatic icon pull (CFWidget)

Rows with no `icon` resolve the pack avatar from
`https://api.cfwidget.com/minecraft/modpacks/<slug>`, slugged out of
`curseforge_url`. CurseForge's own pages answer a bot with a Cloudflare challenge,
so they cannot be read directly; CFWidget is the public key-free mirror of the
same project data.

The lookup must be **bounded and non-fatal**: short timeout, and a timeout, 404,
`{"error":…}` body or missing thumbnail all resolve to `None` so that card simply
renders text-only. **Publishing the server list must never fail because an avatar
did not load.** Fetch the rows that need one in parallel.

Slug extraction is a security boundary — a `curseforge_url` is operator-editable,
so strip query strings and trailing segments and reject anything that is not a
plain slug, or a crafted URL points the lookup at another host or path.

## The player list

One full-width field, below the inline row:

```
👥 Players — 3/20
- Alex_09
- Steve
- xDragonLord
```

- **The count lives in the field NAME**, so it stays exact when names are trimmed.
- Names **sorted case-insensitively**, one per line — an unsorted roster reshuffles
between refreshes and every republish looks like a different embed.
- Cap at **10 names**, then a single `- +N more` line.
- Empty server: `- No one online`.

**A count without names must admit the gap, and the gap is measured against the
server's own `online` figure — not the sample length.** A ping routinely reports
`online: 3` with a 2-name sample (servers hide or truncate the list). Computing
`names.len() - shown.len()` yields `0` there, so the card renders "3/20" above two
names with nothing indicating a third exists — the count and the list visibly
disagree, which is the exact defect an operator reports as "it says 3 but shows 2".

```rust
let unnamed = players.online.saturating_sub(shown.len());
let hidden  = unnamed.max(names.len().saturating_sub(shown.len()));  // >= 0 only
```

Never render `- +0 more` (guard on `hidden > 0`), and never render `- No one
online` when `online > 0`. Both are the same class of error as fabricating data,
just in the other direction.

Data comes from `crate::ping_entry` — the function the site's own picker calls —
resolved once per visible server at publish time. **No new data source, no new
polling.** Keep it that way; a second ping path will disagree with the site.

## Long lists split; they do not cap

Discord allows **10 embeds per message** and **6,000 characters per message**.

- **Split into consecutive messages** rather than dropping servers. A card is one
embed and is **never divided** across messages.
- Header rides on the **first** message, footer on the **last** (give the footer
its own message if it will not fit).
- Trim the **player lists** first when over the character budget — they are the
only part that grows with live data — dropping from the widest list first, and
let `+N more` absorb it.
- **Recognise every part of a run when cleaning up.** A middle message carries
neither the header nor the footer, so matching only those leaves the middle parts
behind on the next republish and they appear **twice**. Match any server-card
title as well.

## Edit in place when the shape is stable; repost only when it must change size

An edit preserves the original message timestamp, so a run that spans several
messages would read as one post spread across different times. That argues for
reposting — but reposting on every refresh churns the channel, which is
unacceptable once the list updates on a timer.

So the rule is **by run shape**, not absolute:

| existing run vs new run | action | why |
|---|---|---|
| same number of messages | **edit each part in place** | stable block, no channel churn |
| different number of messages | **post the new run, then delete the old parts** | the parts must stay adjacent |

Only the shape-change path touches message count, which is exactly the overflow
case. Pair the existing parts oldest-first for editing — the Discord API returns
messages newest-first, so reverse before zipping or you rewrite them in the wrong
order.

**Post before deleting, on whichever path you take.** Deleting first means a
Discord failure part-way leaves the channel with **no server list at all**, and
nothing retries a failed republish automatically — the next attempt is the next
registry edit or a restart. Posting first keeps the old list visible on failure;
the cost is a brief window with both runs present, which the delete closes
immediately after. **Exclude the just-posted ids from the sweep** or you delete
your own new messages.

## Keep it refreshing on a timer

`/api/servers` pings live per request, but **a posted embed is static until
something rewrites it** — the Discord post is the one surface that does not update
itself. Editing only on registry writes leaves the player lists frozen at the last
admin edit or restart, which is the same staleness whether or not the site is
live.

```rust
// sequential, so a slow ping delays a refresh instead of stacking them
ticker.set_missed_tick_behavior(MissedTickBehavior::Skip);
loop { ticker.tick().await; publish().await; }
```

- **Sequential, never `tokio::spawn` per tick.** Overlapping publishes race each
  other's delete sweep and can delete the other's messages.
- **Skip missed ticks** rather than queueing them; a backlog of publishes after a
  stall is worse than one late refresh.
- **Never let the loop exit on error.** Log and continue — a Discord outage must
  not end the refresh permanently.
- Cadence via env var with a **floor** (default ~15s, minimum 5s); below that,
  Discord's per-message edit rate limit becomes the real constraint.
- **Log only shape changes.** An in-place edit every 15s would flood the journal
  with lines nobody reads and bury the ones that matter.

## Player data: Pterodactyl's REST API does not have it

Verified against live panels: `GET /api/client/servers/{id}/resources` (and
`/state`) returns **cpu, disk, memory, network, state, uptime — and no player
fields at all**. The admin board inherits the same payload. Do not design a player
count on the panel REST API; there is nothing there to read.

If a complete roster is ever required, the only source that carried real names was
the **panel console**: sending `list` and capturing the websocket reply returns
`There are 3 of a max of 20 players online: GoodieLOVE, stampothy, NKGX` — where
the SLP sample for the same server gave `Anonymous Player`. Treat that as an
expensive fallback and say so before building it:

- one server-console command injected per server per cycle (writes to the server's
  own log, and panels throttle)
- a persistent websocket per server to capture the reply
- plain text that differs by server software (vanilla / Paper / Forge all phrase it
  differently), so parsing is per-family

Cheaper options first: the same server's **RCON** (no console pollution, needs
RCON enabled and credentials), or making the server report a full sample (an
operator-side config/mod — the `Anonymous Player` is the server hiding its list,
not us failing to fetch it).

### Parsing a roster reply is a whitelist, never a scan

Whichever source supplies names, **accept only the documented reply shape**. A
parser that accepts "any text containing the word *players*" and then takes the
first two integers will match ordinary console output and publish garbage: log
lines and plugin banners produce counts pulled out of timestamps, so a card goes
out reading `32/15` with a log fragment as its value.

```rust
// 1. shape gate: the reply must LOOK like a reply
if !lower.starts_with("there are") || !lower.contains("players online") { return None; }
// 2. read counts NEXT TO the markers, never "first two integers in the string"
//    `N of a max of M`  |  `N/M`
// 3. sanity: online <= max, and max is a plausible slot count
if online > max || max == 0 || max > 1_000 { return None; }
```

Returning `None` is correct and safe: the caller keeps the ping's counts instead
of overwriting them with nonsense. Test the *negative* space explicitly — feed it a
real log line, a plugin's own roster banner, and impossible counts (`32/15`,
`3/2004`). Testing only the four reply shapes you expect proves nothing about the
text that actually reaches the parser.

## Source of truth: the `servers` table

Never invent a version, modpack name or address.

```bash
# on the VPS; the DB is a backup-API snapshot, not a live file copy
python3 - <<'PY'
import sqlite3
c = sqlite3.connect("/opt/vonix-webapp/data/registry.db")
cols = [r[1] for r in c.execute("pragma table_info(servers)")]
for r in c.execute("select * from servers order by sort_order"):
    d = dict(zip(cols, r))
    print(d["name"], "|", d["version"], "|", d["icon"], "|", d["curseforge_url"])
c.close()
PY
```

`hide_port` → bare address vs `address:port`. `hidden` rows never publish.

### A stale version is a data bug, not a code bug

`version` is a **plain operator-entered text field** — nothing derives it from the
pack. A card showing an old version means the registry row was never bumped, and
the publish still succeeds, so it looks correct while being wrong.

**Before "refreshing the list" after a pack update, verify each affected row's
`version` against reality.** Editing the row is an owner/content decision on a
live field — if sources disagree (pack page vs registry vs the server's own MOTD),
report the discrepancy and ask rather than overwriting. The **server's MOTD is the
best authority** for what is actually running.

## Verification

The publish returns a report, but read the live message back through Discord's
API — an `isError: false` from a tool is not proof a card renders correctly:

```bash
BOT=$(grep -oP '(?<=^MCP_ADMIN_BOT_TOKEN=).*' /etc/discord-mcp-admin.env | tr -d '"')
curl -s -m 20 -H "Authorization: Bot $BOT" \
  "https://discord.com/api/v10/channels/1557174102794698773/messages?limit=25" \
  | python3 -c "
import json,sys
msgs=json.load(sys.stdin)
for m in [x for x in msgs if any((e.get('title') or '').startswith('⛏️') for e in x.get('embeds',[]))]:
    print(m['id'], m['timestamp'][11:19], 'cards=', len([e for e in m['embeds'] if (e.get('title') or '').startswith('⛏️')]))
    for e in m['embeds']:
        for f in e.get('fields',[]):
            if f['name'].startswith('👥'): print('   ', f['name'], '->', f['value'].replace(chr(10),' | ')[:60])
"
```

Assert against `servers.list`, not against what you remember posting:

- card count matches visible registry rows
- every card has a thumbnail **and no `image`**
- each `👥` count matches the live ping; `- No one online` only where the count is 0
- **every card satisfies `online <= max`, and `max` is a plausible slot count** — a
  pair like `32/15` or `3/2004` means digits were scraped from somewhere that is not
  a roster reply, and the field value will contain log text rather than names
- the run is contiguous in time (one block), with no duplicate parts

## Pitfalls

- **The Discord admin tool takes flat `content`/`embed_title`/`embed_body`, not an
embed object.** `discord.announcements.send` rejects raw embed JSON deliberately
(so a caller cannot smuggle colour/images/footers through it); a `fields` array
will fail with `INVALID_ARGUMENTS: provide content, embed_title, or embed_body`.
- **Never put the bot token in an ad-hoc script or a transcript.** Read it from
`/etc/discord-mcp-admin.env` into a shell variable inside the command.
- Do not use the legacy Venary publisher or its `SERVER_LIST_IMAGES` map — both
are gone from the live path.
- Do not verify card images through the old admin messages serializer: it drops
`image`, so `image.url: null` there proved nothing. Read the Discord API directly.
- `strings <binary>` will not find a marker that has non-ASCII characters (an
em-dash, an emoji) — it defaults to ASCII runs. Grep raw bytes or check for the
symbol instead before concluding a change is missing from the artifact.

## References

- `references/server-card-images.md` — card artwork provenance (CFWidget vs the
manual `icon` override), why there is no hero fallback, and the player-data source
ranking (SLP → RCON → console `list`).

## Gates

```text
[ ] built from merged master, marker/symbol present in the artifact
[ ] cargo test -p api green
[ ] CHANGELOG entry written
[ ] live post read back: card count, thumbnails, no image, player counts
[ ] rollback = previous release symlink
```
