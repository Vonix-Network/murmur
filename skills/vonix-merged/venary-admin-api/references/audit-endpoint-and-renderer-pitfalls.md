# `/api/admin/audit` — response shape and renderer pitfalls

The Venary admin dashboard panel **"Recent admin activity"** is wired to
`GET /api/admin/audit?limit=20` from
`/var/www/VenaryService/public/js/admin/pages/dashboard.js::loadRecentActivity`.

This file documents the endpoint's actual response shape, the rendering
contract on the dashboard side, and the class of pitfall that produces
"the UUID is showing instead of the username" symptoms.

## Endpoint

- Route: `GET /api/admin/audit?limit=N&page=P` (also accepts `actor_id`,
  `action`, `target_type`, `since`, `until` filters).
- Source: `/var/www/VenaryService/server/modules/admin/audit.js`.
- Scope gate: `requireAdminScoped('infra.audit_read')`.
- Returns: `{ rows, total, page, limit }` where each row has columns:

```
id, actor_id, actor_username, actor_token_id, actor_token_name,
action, target_type, target_id,
before_json, after_json, ip, user_agent,
impersonator_id, hash, created_at
```

Note: there is **no `actor_name` field** and **no `target_name` field**.
The display name for the human actor is `actor_username`. The display
name for an API-key actor is `actor_token_name` (joined from
`admin_api_keys.name` via `actor_token_id`).

## Dashboard rendering contract

`dashboard.js::loadRecentActivity` builds rows as
`[time] [actor] [action → target]`:

```js
const actor  = e.actor_username || e.actor_name || e.actor || e.actor_id || '?';
const action = e.action || e.kind || 'action';
const target = e.target_name || e.target_id || '';
```

The fallback chain has two failure modes worth knowing:

1. **`actor_username` missing the chain** — historically the chain was
   `actor_name || actor || actor_id`. None of those keys exist in the
   audit response, so every row fell through to `actor_id` (a UUID).
   Visually: every entry shows the same `e6457457-…` UUID and the panel
   looks like one admin spamming actions. **Fix is one line**: put
   `e.actor_username` first in the fallback chain. Verified 2026-06-28.
2. **API-key actions look like human actions** — when `actor_token_id`
   is set, the action was performed by a PAT, not a logged-in human.
   The token's display name is in `actor_token_name`. Without surfacing
   that, the row reads "Doc6221 minted an api_key" when it should read
   "Doc6221 via 'cron-runner' minted an api_key". Optional polish but
   recommended for any panel that shows audit events to humans.

## The class-level pitfall

**Venary admin endpoints return database-shaped column names
(`actor_username`, `target_id`); dashboard renderers tend to be written
against intuitive UI-shaped names (`actor_name`, `target_name`).** The
graceful-fallback chain hides the mismatch — the row still renders, it
just renders the UUID. Every panel that consumes a Venary admin endpoint
should be checked against the route's actual `SELECT` list, not against
what the field "ought to be called".

Quick audit for similar bugs in the admin dashboard:

```bash
grep -nE "\.actor_name|\.target_name|\.author_name" \
  /var/www/VenaryService/public/js/admin/
```

Any hit on a key that the corresponding `server/modules/admin/*.js`
route does NOT return is the same class of bug.

## Vision-tool caveat when triaging dashboard screenshots

When the user sends a low-res / webp-compressed screenshot of the
dashboard, the vision model frequently reads aliased text as "blurred"
or "redacted". Before chasing a "CSS blur leak" or "skeleton stuck on"
hypothesis, grep the admin CSS for `filter: blur(` on the row class —
the actual `.admin-activity-row` rule does NOT apply a blur filter.
If there's no `filter: blur(` on the row class, the "blur" is almost
certainly screenshot compression, not a real rendering bug. Real
defects in this panel are almost always data-shape mismatches
(see above), not CSS.

## Repair

```bash
# After patching dashboard.js, no build step — Venary serves the file
# statically. Hard-refresh the dashboard.
systemctl restart venary && \
  systemctl is-active venary && \
  journalctl -u venary -n20 --no-pager
```

(Restart is only needed if you also touched server-side code; for a
pure `public/js/admin/*` edit a hard-refresh in the browser is enough.
The 3-line systemd report is still cheap and worth running.)
