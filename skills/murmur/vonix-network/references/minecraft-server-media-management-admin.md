# Minecraft server media management admin

Use for Venary admin tasks around `/minecraft` full-page server editing, scraped/uploaded/manual media selection, and `server/modules/minecraft` media endpoints.

## Current admin surface

- List page: `public/admin-pages/minecraft.html` + `public/js/admin/pages/minecraft.js`.
- Full-page editor: `public/admin-pages/admin-minecraft-detail.html` + `public/js/admin/pages/admin-minecraft-detail.js`.
- Admin SPA router: `public/js/admin/router.js`.
- Backend module: `server/modules/minecraft/index.js`.
- Media migration: `server/db/migrations/032_mc_server_media.sql` adds `hero_url` and `image_sources`.

## Routing / modal dependency rules

- `/minecraft/new` must be an explicit route before `/minecraft/:serverId`; otherwise `new` is parsed as a server id.
- Normal add/edit flow is full-page, not modal:
  - Add link: `/minecraft/new`.
  - Row edit link: `/minecraft/${id}`.
  - `minecraft.js` should not contain `openModal`, `openServerModal`, `mc-add`, or `mc-edit` for normal add/edit.
- Keeping `modalConfirm` for destructive/secret actions (delete, API-key rotate) is fine; "remove modal dependency" means normal add/edit only.

## Media flow contract

- Admin can set icon and hero/background independently.
- Inputs support direct manual URLs (`https://...` or `/uploads/minecraft/...`).
- Scrape candidates come from live server icon, CurseForge, and Modrinth. Each candidate should have `{kind, source, label, url}`.
- Upload endpoint returns the same candidate shape so uploaded files can be rendered and selected like scraped candidates.
- Frontend should submit:
  - `icon`
  - `hero_url`
  - `image_sources`, e.g. `{ icon: {source,label,url,selected_at}, hero: {...} }`
- Backend should normalize `image_sources` in JSON responses. Do not leak raw JSON strings to the browser controller if the controller expects objects.

## Backend endpoint checklist

- `POST /api/minecraft/admin/servers` accepts and stores `hero_url` and `image_sources`.
- `PUT /api/minecraft/admin/servers/:id` updates `hero_url` and `image_sources`.
- `GET /api/minecraft/admin/servers` returns normalized booleans and parsed `image_sources`.
- `GET /api/minecraft/admin/servers/:id/media/candidates` returns `{ server, candidates }` and treats per-source scrape/ping failures as non-fatal.
- `POST /api/minecraft/admin/servers/media/upload` uses multer memory storage, MIME allowlist, size limit, generated filename, and writes under `public/uploads/minecraft/`.
- Optional save-only media endpoint (`POST /admin/servers/:id/media`) should merge existing and incoming `image_sources`, then return parsed `image_sources`.

## Pitfalls

- **Do not overwrite persisted edit data with live ping data.** `GET /api/minecraft/servers/:id` may return transient `icon`, `version`, or `motd`. In the editor, use live status for status/stat display only. Keep the admin form object loaded from `/api/minecraft/admin/servers`.
- **Route order is a real bug source.** Put `/minecraft/new` before `/minecraft/([\w-]+)`.
- **ESM syntax checks need module mode.** This repo is not `type: module`, so `node --check file.js` will falsely fail on browser modules. Use `node --check --input-type=module < public/js/admin/pages/foo.js`.
- **Don't restart Venary for frontend-only admin SPA changes.** Admin HTML/JS/CSS are served directly on next request. Restart only for backend changes and only after syntax checks.

## Verification ladder

```bash
node --check server/modules/minecraft/index.js
node --check --input-type=module < public/js/admin/router.js
node --check --input-type=module < public/js/admin/pages/minecraft.js
node --check --input-type=module < public/js/admin/pages/admin-minecraft-detail.js
git diff --check -- public/admin-pages/minecraft.html public/admin-pages/admin-minecraft-detail.html public/js/admin/router.js public/js/admin/pages/minecraft.js public/js/admin/pages/admin-minecraft-detail.js server/modules/minecraft/index.js
```

Static wiring assertions that catch common regressions:

```js
const fs = require('fs');
function assert(cond, msg) { if (!cond) throw new Error(msg); console.log('OK:', msg); }
const router = fs.readFileSync('public/js/admin/router.js', 'utf8');
assert(router.indexOf('minecraft\\/new') < router.indexOf('minecraft\\/([\\w-]+)'), '/minecraft/new before /minecraft/:id');
const list = fs.readFileSync('public/js/admin/pages/minecraft.js', 'utf8');
assert(!/openModal|openServerModal|mc-add|mc-edit/.test(list), 'normal add/edit modal hooks removed');
const detail = fs.readFileSync('public/js/admin/pages/admin-minecraft-detail.js', 'utf8');
assert(/media\/upload/.test(detail), 'detail calls upload endpoint');
assert(/image_sources/.test(detail), 'detail submits image_sources');
assert(/data-set="icon"/.test(detail) && /data-set="hero"/.test(detail), 'separate icon and hero selection');
assert(!/server = \{ \.\.\.server, \.\.\.live \}/.test(detail), 'live payload does not overwrite persisted edit state');
const backend = fs.readFileSync('server/modules/minecraft/index.js', 'utf8');
assert(/admin\/servers\/media\/upload/.test(backend), 'backend has upload endpoint');
assert(/hero_url/.test(backend) && /image_sources/.test(backend), 'backend stores hero_url and image_sources');
```
