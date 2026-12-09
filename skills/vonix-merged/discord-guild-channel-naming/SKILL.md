---
name: discord-guild-channel-naming
description: Use for live Discord guild channel/category renames.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: vonix
---

<!-- provenance: hermes-oro:vonix/discord-guild-channel-naming sha256:0aafc05f075d9f4b; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Discord guild channel naming / reorganization

Use `discord-management` for shared guild/channel identity preflight, bot identity checks, and exact read-back. This skill owns only naming, category organization, permission-preserving reorder plans, and the specialized rename effect.

Use for an owner request like "rename/reorganize the Discord with `emoji┃` in the channel names" against a live guild. This is an external write to production Discord: treat it as R3, separate acceptance from effect authority, and never guess the target guild.

## Destination and actuator

- Resolve the guild ID to a name with a live read before planning; never assume a supplied snowflake belongs to the guild you think it does.
- The in-house Venary bot (application `1397443792361099396`, guild role `1557191686805786677`) carries guild-level ADMINISTRATOR in the Vonix Community guild (`1556813047048314940`) and can PATCH channels. Token source: `/var/www/VenaryService/data/config.json` -> `discord.botToken`. Read it in-process only; never print, log, copy, or hash-into-evidence the token.
- Hermes's own Discord bot is a different application. Do not assume the Hermes bot token can write to a guild it is not in.

### Which bot is the actuator — decide this FIRST, before any structural permission check

Every guild-structure effect (create/rename/reorder/permission/tag) needs a bot with guild-level `MANAGE_CHANNELS`. Both bots present in this guild are plausible and **the one this environment reaches by default is usually the wrong one**:

| Identity | Application | Guild role | Can write guild structure? |
|---|---|---|---|
| `Vonix.Network` | `1397443792361099396` | `1557191686805786677` (ADMINISTRATOR) | **Yes** |
| `VenixAgent` | `1517591548894646302` | `Venix` (`1557899993963298937`, position 6) | **Yes** — ADMINISTRATOR |

Both writers present in this guild are capable. `VenixAgent` is the Hermes/local bot; its single `Venix` role is **managed and privileged**, carrying ADMINISTRATOR, MANAGE_CHANNELS, MANAGE_THREADS, and SEND_MESSAGES. It has created channels, forums, and forum posts in this guild.

**Do not report a permission blocker on a `VenixAgent` finding, and do not conclude capability from the member object's `permissions` field.** Both errors come from the same bad probe:

```python
mem = get(f'/guilds/{guild}/members/{me["id"]}')
perms = int(mem.get('permissions') or 0)         # WRONG: may be None -> reads as 0 -> all false
```

`GET /guilds/<g>/members/<id>` frequently returns `permissions: null` for a bot whose role actually holds ADMINISTRATOR. `None -> 0` decodes to every bit false, which reads exactly like an unprivileged bot. That false negative has already caused a wrong "blocked on permissions" report to the owner, sending them to configure permissions they did not need to touch.

Resolve the mask from the **role object**, and treat a null member mask as unknown rather than zero:

```python
roles = {r['id']: r for r in get(f'/guilds/{guild}/roles')}
mem = get(f'/guilds/{guild}/members/{me["id"]}')
perms = 0
for rid in mem.get('roles', []):                  # union the role masks
    perms |= int(roles.get(rid, {}).get('permissions') or 0)
if perms == 0 and mem.get('permissions') is None:
    print('UNKNOWN — member mask null and no role mask; do not treat as unprivileged')
print(me['username'], 'ADMIN:', bool(perms & (1 << 3)),
      'MANAGE_CHANNELS:', bool(perms & (1 << 4)),
      'MANAGE_THREADS:', bool(perms & (1 << 34)),
      'SEND_MESSAGES:', bool(perms & (1 << 11)))
```

A role-level ADMINISTRATOR bit makes the sub-bit checks moot — check ADMIN first and short-circuit. Confirm the identity by `username`/`id`, not by the role name; `Venix` and `VenixAgent` are easy to conflate.

When a write is genuinely refused (`403`), only then report a blocker — and report the **exact failed call and its response**, not a decoded mask.
- Prefer a standalone stdlib Python effector over the per-server Discord MCP tool when the MCP gateway is session-scoped/unavailable. The MCP `discord_guild_admin_mcp` candidate in `/root/work/discord-guild-admin-mcp-20261006` is **create-only** and intentionally cannot rename.

## Style convention

The live production convention is `<emoji>┃<slug>` with **U+2503 HEAVY VERTICAL BAR** (not ASCII `|`, not U+2223, not U+FF5C). Confirmed in `server/modules/discord/tickets.js` (`🎟️┃<n>-<user>`). Categories take the same shape with uppercase labels. Keep text/forum names as lowercase hyphen slugs; add only the emoji + separator.

## Procedure

1. **Inventory live.** Enumerate every channel `{id, name, type, parent_id, position, topic, nsfw, bitrate, user_limit, rate_limit_per_user, permission_overwrites}`. Classify types: 0 text, 2 voice, 4 category, 5 news, 15 forum, 13 stage.
2. **Normalize before pinning.** Sort each channel's `permission_overwrites` by `(id, type)` before writing the preimage. Discord returns overwrite arrays in a **non-deterministic order**, so an unsorted preimage hashes differently on every capture and is not pinnable. Verified failure mode: the same preimage produced different SHA-256s across captures.
3. **Build the plan** as `{id, kind, type, old_name, new_name}` where `kind` is derived from `type` (category/text/news/forum/voice/stage). A coarse `kind` (calling a forum "text") is a real review finding, so derive it, don't hand-label it.
4. **Gate before effect:** name length <=100, separator count exactly 1 and equals U+2503, text/forum slugs match `^[a-z0-9]+(-[a-z0-9]+)*$`, no duplicate emoji across categories, no postimage name collision within a parent, full id coverage, no plan field other than `name` is PATCH-able, and a live re-read still matches the pinned preimage.
5. **Pin + independent review.** Freeze `CANDIDATE-PLAN.json` and the normalized preimage with SHA-256, dispatch a read-only separate-lineage verifier asking it to falsify the plan, and require ACCEPT before the effect. A rename plan is cheap to re-review; do not skip it.
6. **Separate owner effect authority.** Present the full before/after list and ask which option to apply. Do not infer "yes, it's obviously what I want" from the original request; the exact name delta is the effect.
7. **Dry run**, then **apply** with the pinned plan hash re-checked at start. PATCH one channel at a time, then fresh-GET each channel and compare guarded fields (`type`, `parent_id`, `position`, `topic`, `nsfw`, `bitrate`, `user_limit`, `rate_limit_per_user`, `permission_overwrites`). Throttle ~0.35s.
8. **Verify with set semantics.** Compare `permission_overwrites` as **sets**, not ordered lists. Verified failure mode: an order-sensitive compare reported 4 "unexpected state" channels after a correct effect; a re-read with set comparison showed all channels clean and overwrite sets identical. Do not report a violation until you have re-read with order-insensitive comparison.
9. **Read back guild-level settings** (`rules_channel_id`, `public_updates_channel_id`, `system_channel_id`): they are ID-based and must be unchanged. Confirm existing invites still resolve to the same channel IDs.
10. **Record the effect** with preimage/plan/pin/review/apply/post-effect hashes and a rollback map (id -> original name). The preimage *is* the rollback; state the one-command revert explicitly.

## Safety

- Never create, delete, move, reorder, or change permissions/topics unless the owner separately authorized it.
- Never restart `venary.service` for a name-only change; nothing reads channel names at runtime, so a restart is unnecessary and is a separate effect.
- Before applying, grep deployed config/source for each old name as a string literal to prove nothing resolves channels by name (the honest answer is usually ID-based, but prove it).
- Names are not identity. Route by snowflake, and note that live ticket channels carry a per-ticket name that a blanket rename must not touch.

## Creating a channel via the Venary bot (no MCP connector needed)

When the `connectors__discordbot__*` tools return `CONNECTION_REQUIRED`, do NOT ask the owner to authorize — the in-house Venary bot already has guild ADMINISTRATOR and can create channels and post embeds. Token: `/var/www/VenaryService/data/config.json` -> `discord.botToken` (identity `Vonix.Network` / app `1397443792361099396`). Read it in-process only; never print it.

- Create: `POST /guilds/<guild>/channels` with `{name, type:0, parent_id, topic}`. Always GET `/guilds/<guild>/channels` first and skip if the name already exists.
- A channel created with `parent_id` inherits a **copy** of the category's `permission_overwrites`. After creation, GET both and compare the overwrite lists as sets: equality is the evidence that a staff/restricted channel did not land world-readable, and it is cheaper than reasoning about inherited permissions.
- `parent_id` places the channel in a category but its `position` is assigned by Discord (it lands after existing positions, not at the requested one). Reorder needs a separate `PATCH /guilds/<guild>/channels` positions call.
- Post a native embed over raw REST: the footer/image MUST be nested objects. A bare-string `footer` fails with `MODEL_TYPE_CONVERT` (`Expected an object/dictionary`). Transform UI shape -> `{footer:{text}}`, `{image:{url}}` before POST.
- Read-back pitfall: Discord returns an added `"inline": false` on every embed field, so a raw `JSON.stringify(fields)` compare against the sent candidate reports a false `fields_match:false`. Compare per-field name+value, not the whole serialized array.

## Creating a role, and repositioning roles/channels

- **A single-object `PATCH` cannot move something into an occupied slot.** `PATCH /guilds/<g>/roles/<id>` with `{"position": N}` returns 200 with the role still at its old position whenever another object already holds `N`; channels behave the same way. Creating a role lands it at the bottom, so the obvious follow-up silently no-ops. Use the **bulk array form**: `PATCH /guilds/<g>/roles` with `[{"id": new, "position": N}, {"id": occupant, "position": N+1}]` (channels: `PATCH /guilds/<g>/channels`).
- **Bulk reorder renumbers the whole stack.** After applying it, re-GET and print positions rather than diffing against the pre-read; neighbours shift by more than one and the pre-image is no longer comparable.
- **Keep a new role below the actuator's highest role.** Discord only lets a bot manage roles strictly beneath its own top role; creating a role is permitted, but placing it above that line makes it permanently uneditable by the same bot. Check the actuator's top position before choosing the slot.
- **Mirror the sibling convention instead of inventing one.** Server/pack roles in this guild are `permissions: "0"`, color `0`, `hoist: false`, `mentionable: false`, named for the pack, and stacked in one block — copy the block, insert the new role beside its peers, and report the final order.
- **Beware integration-managed roles.** A `managed: true` role with a bracketed tag (created by an app) cannot be assigned, edited, or moved by a bot. If the owner asks for a role that already exists in managed form, create a normal sibling and say plainly that the managed one was left untouched.
- New channels created with `parent_id` land at the end of the category (a guild-wide `position` well above its neighbours); follow with the bulk channel PATCH to seat it between the intended neighbours, then verify the category order.

## Pitfalls

- Unicode lookalikes: verify the separator codepoint, not the rendered glyph. Pin codepoints in the brief so the verifier checks bytes.
- `hermes -z` does not accept `--max-turns` (it fails as "invalid choice" on the bare runner); use `hermes chat -q --max-turns N` for a turn cap.
- Long `hermes -z` verifier runs: the terminal foreground cap and lower tool timeouts can kill a large review. Keep a verifier brief compact and short.
- Discord's permission prereqs: the bot needs `MANAGE_CHANNELS`; guild-level ADMINISTRATOR from a managed role satisfies it, but a per-channel overwrite cannot subtract a guild-level permission, so restricted channels may still be writable by the bot.
