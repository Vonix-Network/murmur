# Forum channels and forum posts

Forums are the right destination for a growing set of pages (guides, SOPs, per-topic records): each page is its own post, the forum stays listable by tag, and the set renders as a list rather than a wall of channel messages.

Type codes: **15 = forum**, 0 = text, 2 = voice, 4 = category, 5 = news, 13 = stage. A forum is created with `type: 15` and only `parent_id` (a **category** id, type 4) — not another forum.

## Gate the actuator before proposing a destination

Creating a forum needs guild-level `MANAGE_CHANNELS`; creating posts inside it needs `MANAGE_THREADS` and `SEND_MESSAGES`. Resolve the **role** masks, union them, and check ADMIN first:

```python
roles = {r['id']: r for r in get(f'/guilds/{guild}/roles')}
mem   = get(f'/guilds/{guild}/members/{me["id"]}')
perms = 0
for rid in mem.get('roles', []):
    perms |= int(roles.get(rid, {}).get('permissions') or 0)
```

Do **not** read `mem['permissions']` alone: it is frequently `null` for a bot whose role holds ADMINISTRATOR, and `int(None or 0)` decodes to all-false — a false "blocked on permissions" report. See `discord-guild-channel-naming` for the full actuator rule.

Present a destination plan only after the actuator is confirmed. A plan the owner will act on must not contain a late-discovered blocker.

## Create the forum

```python
POST /guilds/<guild>/channels
{
  "name": "📕┃staff-guides",
  "type": 15,
  "parent_id": "<category_id>",          # type 4 category, not a forum
  "topic": "Staff guides and SOPs.",
  "permission_overwrites": [...],
  "default_sort_order": 0,
  "available_tags": [{"name": "Topic A", "moderated": False}, ...]
}
```

- `available_tags` is set **at creation**. Tags cannot be added to an existing post by name alone — you need the tag **IDs** back from the forum object, so create the forum first, read back `available_tags`, then create posts.
- `default_sort_order`: `0` = latest activity. Keep it unless the owner wants manual ordering.
- Follow the guild's existing naming convention. Check sibling channels in the same category first; the Vonix convention is `<emoji>┃<lowercase-slug>` with **U+2503** as the separator.
- Prefer **staff-only** by default for internal guide sets: deny `VIEW_CHANNEL` (bit `1024`) to `@everyone` and allow it to the staff role. Read the target category's existing overwrites and mirror them rather than inventing a scheme.

## Create a post (thread) in the forum

```python
POST /channels/<forum_id>/threads
{
  "name": "<post title, <=100 chars>",
  "auto_archive_duration": 10080,
  "rate_limit_per_user": 0,
  "message": {
    "content": "<short lead line>",
    "embeds": [<normalized embed>],
    "allowed_mentions": {"parse": []}
  }
}
```

- A forum post is a **thread whose starter message carries the embed**. The embed goes under `message.embeds`, not at the top level.
- `auto_archive_duration` must be one of `60, 1440, 4320, 10080, 43260`; anything else is a `400`.
- Normalize the embed for native REST first — `color` as int, `footer` as `{"text": ...}`. See `discord-hybrid-embed-delivery` → `references/direct-rest-normalization.md`.
- `.threads` (public) is for **active** threads. `GET /channels/<forum>/threads/archived/public` returns an `empty` list until threads actually archive, so it is **not** a valid inventory check for a freshly populated forum — verify each post by its own thread ID instead.

## Edit a published post in place

To fix a post's title or body, PATCH both the thread and its starter message:

```
PATCH /channels/<thread_id>                     {"name": "<new title>"}
PATCH /channels/<thread_id>/messages/<msg_id>   {"content": ..., "embeds": [...], "allowed_mentions": {"parse": []}}
```

Never delete-and-repost to make a correction: the thread ID, its position in the forum, and any pins/replies are lost, and the set gains a duplicate. The PATCH body is the **full** replacement embed array — every field the post should keep must be present.

## Verification gate

`201`/`200` is transport only. Read each post back and compare:

```python
th = get(f'/channels/{thread_id}')
msgs = get(f'/channels/{thread_id}/messages?limit=5')
m = next((x for x in msgs if x.get('embeds')), None)
```

Then assert, per post: thread `name`, thread `parent_id == forum_id`, embed `title`, `description`, `footer.text`, `color` (as int), field **names**, field **values**, and `author.bot`. Compare fields per name/value — Discord appends `"inline": false` to every returned field, so a whole-array serialized compare reports a false mismatch.

For a staff-only forum, additionally assert the overwrite gate itself: `@everyone` has `VIEW_CHANNEL` denied and the staff role has it allowed. A forum that renders correctly but is world-readable is a failed effect.

Because the `.archived/public` inventory is unreliable for fresh posts, keep the returned `thread_id` per page and verify each explicitly; state the verified count rather than an inferred one.
