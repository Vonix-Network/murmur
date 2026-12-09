# VenaryAdminMUI — debugging lessons (from the live dashboard rebuild)

Project: `/var/www/VenaryAdminMUI` (Vite + React 19 + TS + MUI v9 + MUI X + TanStack Query v5).
Backend: `/var/www/VenaryService` (Express, served at `https://betaadmin.vonix.network` from `dist/`).
Deploy target is static `dist/`; nginx root = `/var/www/VenaryAdminMUI/dist` with SPA fallback.

These are cross-session, durable gotchas discovered while wiring the dashboard to the LIVE
backend. Reuse them when a dashboard bug looks mysterious.

## 1. MUI v9 DataGrid row-height `!important` overrides per-grid `rowHeight`
`src/components/ui.tsx` `useDataGridSx()` set `'& .MuiDataGrid-row': { minHeight: '52px !important' }`.
The `!important` BEATS any per-grid `rowHeight={N}` you set on a page. Symptom: two-line cells
(username + secondary display-name) clip top/bottom no matter what `rowHeight` you pass.
Fix: drop `!important` from the shared rule; set `rowHeight` (or `height: 'auto !important'` on the
row + `py` on the cell) per page. Same trap would bite EVERY grid in the app.

## 2. Postgres `COUNT(*)` returns a STRING → `fmtNum` shows "—"
`/admin/stats` returned counts as bigint strings (`"144"`). The Dashboard `fmtNum()` used
`Number.isFinite(n)`, which is `false` for strings → KPI cards rendered `—`. Only the cards that
used `fmtNum` (Total users, messages) broke; ones using `?? '—'` still showed. Fix: backend
`COUNT(*)::int` + `Number()` coercion, and frontend `fmtNum` coerces `typeof n === 'number' ? n : Number(n)`.
Lesson: when live numbers show `—` but mock works, suspect a type/shape mismatch, not missing data.

## 3. Vite minifies exports → fixture-grep is a FALSE NEGATIVE
Checking for mock leakage by grepping the built bundle for an exported fixture name (e.g. `FIX_USERS`)
FAILS because Vite renames the symbol. The fixture CONSTANTS are still bundled (imported at top level)
even in a non-mock build — they're just not USED unless `useMock()` is true. To prove a live build is
mock-free: grep the bundle for LITERAL fixture VALUES (`griefer99`, `nyx@vonix.network`, `weedmeister`),
and confirm the served bundle ref (`assets/index-*.js`) matches the bundle you just built.

## 4. `is_online` is SOCKET-DERIVED, not a column
`users` table has NO `is_online` column. "Online Now" KPI = `realtime.getOnlineUsers().length`
(live Socket.IO presence map). A user only appears online where a client opened that presence socket:
social.vonix.network did; vonix.network + betaadmin did NOT → admin showed them offline. Fix: add a
presence client (`src/lib/presence.ts`) on admin auth + add `betaadmin` to Socket.IO CORS.
Do NOT fake presence in the DB (the column is intentionally unused — drifts on restart).

## 5. Audit `actor_username` is NULL for token/PAT actions
`/admin/audit` returns `actor_username` but it's NULL whenever the action was done via a PAT
(`actor_token_id` set), because the writer stored `req.user.username` which is empty for token auth.
`actor_id` DOES resolve to a real user via `LEFT JOIN users`. Fix: join `users` in the audit SQL to
return `actor_user_username`/`actor_user_display`, and the Dashboard `auditToRow` prioritizes that.
Legacy admin rows from before the column existed simply have nulls — fall back to token name there.

## 6. Usernames vs display_name (the `onyx0000` confusion)
Users have BOTH `username` (login) and `display_name`. e.g. `username=jeremysowell18`,
`display_name=onyx0000`. The legacy admin shows `display_name || username` as primary with `@username`
secondary; an early MUI build showed `username` primary, so `onyx0000` "looked missing." Match the
legacy: primary = `display_name || username`, secondary = `@username` when display_name set.

## 7. Minecraft server list rows clip the two-line cell (same §1 root cause)
`MinecraftServers.tsx` DataGrid had NO `rowHeight` override and a fixed-height container
(`height: filtered.length * 56`), so the Name cell (server name + modpack subtitle) clipped.
Fix (mirror of §1): set `rowHeight={64}` on the grid + `sx` override
`'& .MuiDataGrid-row': { height: 'auto !important' }, '& .MuiDataGrid-cell': { py: 1 }`,
and grow the container at `~72px/row` (`height: Math.min(720, 140 + filtered.length * 72)`).
WARNING: when patching the DataGrid block, a bad `old_string` can NEST the `<DataGrid>` inside
itself (the earlier `Box` wrapper gets duplicated). If `tsc -b` reports "Identifier expected" /
"Unexpected token" / "Expected corresponding JSX closing tag", re-read the whole DataGrid region
and delete the orphaned duplicate `<Box><DataGrid>…</DataGrid></Box>` lines before rebuilding.

## 8. Secondary MC-list text invisible / truncated (dark-theme contrast trap)
Three spots in `MinecraftServers.tsx`:
- Modpack subtitle used `color="text.secondary"` + `noWrap` → too faint + clipped.
  Fix: `sx={{ color: 'text.primary', opacity: 0.72 }}` with ellipsis `nowrap`.
- Address used an unstyled `body2` (inherits faint secondary grey) → low contrast.
  Fix: wrap in `<Tooltip title={fullAddr}>` + `sx={{ color:'text.primary', opacity:0.8, fontFamily:mono }}`.
- Version column was `width:110` with hard clipping ("NeoForge 1..."). Fix: widen to 150 + add
  `<Tooltip>` with full version; the cell uses `color:'text.primary', opacity:0.8`.
Verify contrast at 390px. (SKILL.md §8 also documents this recipe.)

## 9. "Concurrent players online" analytics graph is broken + must show network-wide presence
Symptom (screenshot): line only renders the first ~20 min, then a vertical line shooting off the
top (null/NaN in the series → chart draws straight up), rest of the 24h window is empty; Y-axis
maxes at ~1.5 (should be real player counts); X-axis doesn't span the selected range.
Root cause: the chart endpoint `GET /admin/analytics/online?range=1d` (in
`server/modules/admin/index.js`) queried the old `presence_samples` table (socket-count only,
sparse/short) instead of the new `mc_player_minutes` table. The frontend `LineChart` with
`scaleType: 'point'` was fine — the data was wrong.
Fix applied (2026-07-16): rewired the SQL to aggregate network-wide from `mc_player_minutes`:
```sql
SELECT minute_ts AS sampled_at, COUNT(DISTINCT username) AS online_count
  FROM mc_player_minutes
 WHERE minute_ts >= ?
 GROUP BY minute_ts
 ORDER BY minute_ts ASC
```
This counts distinct players across ALL Minecraft servers per minute (network-wide aggregation).
The existing bucket-loop code (sums/counts/maxes per time bucket, emitting zeros for empty
buckets) works unchanged on the result — just the data source and aggregation changed.
Also fixed: `MinecraftServers.tsx` name column span missing `whiteSpace: 'nowrap'` (text wrapped
instead of ellipsizing), and address column's Tooltip wrapper not constraining width (text clipped
without ellipsis). Both fixes wrap overflow with `textOverflow: 'ellipsis'` + `whiteSpace: 'nowrap'`.
Drop nulls/NaN from the series (connect the line, don't draw verticals). Likely render target:
the Minecraft overview / dashboard analytics panel.

## 10. Forum + Discord permission controls — UI was gated but backend scope NOT enforced
The MUI Forum page already hid actions behind `can('forum.crud')`; Discord pages behind
`can('discord.configure')`/`can('discord.moderate')`. But the OLD admin showed a visible access
indicator, and — more importantly — the backend `/forum/*` mutation routes lacked
`requireAdminScoped('forum.crud')`, so a low-role admin could still call the API directly (UI gating
was cosmetic). Fix: added `requireAdminScoped('forum.crud')` to POST/PUT/DELETE `/forum/categories`,
`PUT /forum/threads/:id/{pin,lock,move,restore}`, `DELETE /forum/threads/:id/hard` (+admin), and
`POST /forum/admin/threads/bulk`; Discord mutations were already fully scoped. Added a shared
`AccessChip` to `src/components/ui.tsx` (Full access / Read-only per section scope) shown on the
Forum header + all 13 Discord pages, so permission state is VISIBLE (not silently hidden).

## MC per-minute player presence logging (built this session)
- Table `mc_player_minutes` (migration `037_*`, unique `(server_id, minute_ts, username)`, 90-day
  retention): `id, server_id, minute_ts, username, minecraft_uuid, user_id, source, created_at`.
- Writer: `services/mc-presence-sampler.js` samples VSU `mc_player_presence` every 60s + prunes;
  `_pingAll` writes SLP player samples each minute; VSU `POST /presence` records the current minute
  on join/heartbeat.
- Endpoint: `GET /api/minecraft/admin/servers/:id/presence?from=&to=` → per-minute player lists +
  summary (unique / peak / peak_at). Auth: admin.
- Frontend: "Player presence over time" section on `MinecraftServerEditor.tsx` (`/minecraft/:id`),
  range 1h/6h/24h/7d, unique-player chips + minute timeline. This is the data source §9's graph
  should aggregate network-wide.

## 11. Correct project paths — do NOT confuse these two directories
- **`/var/www/VenaryAdminMUI`** — the LIVE VonixAdminMUI (React + MUI v9 + Vite, deploys to
  `betaadmin.vonix.network`). This is the one WeedMeister means when he says "VonixAdminMUI".
  Source: `src/pages/Dashboard.tsx`, `src/pages/MinecraftServers.tsx`, etc.
- **`/var/www/VenaryService/admin-mui/`** — a SEPARATE throwaway Astro + MUI preview prototype
  inside VenaryService. It is NOT betaadmin. Do not confuse them. If a path doesn't exist under
  `/var/www/VonixAdminMUI` (which also doesn't exist), the correct path is `/var/www/VenaryAdminMUI`.

## 12. `mc_player_minutes` has `server_id` — per-server analytics are possible
The `mc_player_minutes` table (migration `037_mc_player_minutes.sql`) has columns:
`id, server_id, minute_ts, username, minecraft_uuid, user_id, source, created_at`
with a unique constraint on `(server_id, minute_ts, username)` and an index on
`(server_id, minute_ts)`. This means per-server player-count timeseries can be derived
by grouping on `server_id`:
```sql
SELECT server_id, minute_ts, COUNT(DISTINCT username) AS cnt
  FROM mc_player_minutes
 WHERE minute_ts >= ?
 GROUP BY server_id, minute_ts
 ORDER BY server_id, minute_ts ASC
```
The existing `/admin/analytics/online` endpoint only does the network-wide aggregation.
A `/admin/analytics/online/per-server` endpoint returns one series per active server.
`presence_samples` (migration `005`) only has `(sampled_at, online_count)` — web presence
only, no server breakdown possible from it. Use it for "website users online" charts.

## GridRowSelectionModel — MUI X v8 breaking change (2026-07-17)

MUI X v8 changed `GridRowSelectionModel` from `GridRowId[]` to `{ type: 'include'|'exclude', ids: Set<GridRowId> }`.

**Symptom:** White screen on any page using DataGrid row selection. Error: `Cannot read properties of undefined (reading 'size')`.

**Fix pattern:**
- Init state: `{ type: 'include', ids: new Set() }` (not `[] as unknown as GridRowSelectionModel`)
- Reset: `setRowSelectionModel({ type: 'include', ids: new Set() })`
- `selectionIds()` helper must check for both shapes:
  ```ts
  function selectionIds(model: GridRowSelectionModel): string[] {
    if (model && typeof model === 'object' && !Array.isArray(model)) {
      const m = model as { ids?: Set<unknown> };
      if (m.ids instanceof Set) return Array.from(m.ids).map(String);
    }
    if (Array.isArray(model)) return model.map(String);
    return [];
  }
  ```
- Scan ALL pages using DataGrid when fixing one — same bug can appear in Users, Reports, etc.

## ErrorBoundary — none exists by default (2026-07-17)

VenaryAdminMUI ships with NO `ErrorBoundary`. Any uncaught page error → entire React tree crashes → full white screen, sidebar gone, hard refresh required.

Fix: `src/components/PageErrorBoundary.tsx` (class component, `getDerivedStateFromError`) wrapped **inside** `AppShell.tsx` content slot — sidebar stays alive on page errors.

## Verification recipe (reuse)
```
export PATH="/root/.nvm/versions/node/v22.22.2/bin:$PATH"
cd /var/www/VenaryAdminMUI
npm run build && chmod -R a+rX dist
# confirm live bundle matches what you built
curl -sk https://betaadmin.vonix.network/ | grep -oE 'assets/index-[A-Za-z0-9_-]+\.js'
# probe live API (401 unauth is expected without cookie)
curl -sk https://betaadmin.vonix.network/api/admin/stats
# DB shape checks (no secrets; structures only)
sudo -u postgres psql -d venary_beta -tAc "SELECT ... FROM users LIMIT 5;"
```
Auth: cookie session via `/api/auth/me`. Admin perms: `useAuth().can('scope')` (e.g. `forum.crud`,
`discord.configure`, `discord.moderate`). Mock gate: `useMock()` only when `VITE_USE_MOCK==='1'`
— never leave a mock build in `dist/` for deploy (rebuild without the flag).
