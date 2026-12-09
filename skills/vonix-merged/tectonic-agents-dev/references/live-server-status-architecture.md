# Live server-status architecture (Vonix-informed, clean-room)

## The problem it fixes

`game_servers` carries `health` / `players_online` / `players_max` columns that
were only ever written at create/edit time. The dashboard read those static
columns, so server status was **stale** — it never reflected the live server.
The owner flagged this and pointed at how Vonix.Network does it.

## How Vonix.Network does it (studied, not forked)

Files (Venary stack, for reference): `VenaryService/server/modules/minecraft/index.js`
+ `services/minecraft/pinger.js`.

1. **Central server-side poller** (`router._pingAll`, `setInterval(..., 60_000)`
   + a boot sweep): pings every registered server, writes one row per sample to
   `uptime_history` (online, players, max, response_time_ms, checked_at), 30-day
   retention, offline-alert after N consecutive strikes.
2. **Cheap live endpoint** `GET /servers/:id/status`: single `smartPing`, returns
   normalized `{online, players, motd, version, icon, responseTimeMs}`.
3. **History endpoint** `GET /servers/:id/history?range=...`: aggregates
   `uptime_history` into uptime %, avg/peak players, latency, chart points.
4. **Frontend**: loads the server list immediately, then **polls each server's
   status every 30s** (staggered), caches history separately.

Vonix pings over the public MC TCP protocol. **Tecton is panel-native instead**:
it owns the panel connection, so it pulls live utilization through panel-MCP
(`get_server_utilization` → Pterodactyl `/resources`, giving `current_state` +
cpu/mem), which also yields lifecycle/resource data a public ping can't.

## The Tecton implementation (this is the shape to keep)

- **Migration** `0011_server_status.sql` → `server_status_history` (RLS-scoped,
  same 0007 pattern: ENABLE+FORCE RLS + `tenant_isolation` policy on
  `app.current_tenant` GUC + `GRANT ... TO tecton_app` + composite index
  `(tenant_id, server_id, checked_at DESC)`). RLS proven live (see the PG
  test-container recipe reference).
- **`control-plane/src/status/mod.rs`** owns the READ path + normalization +
  the sampler SEAM:
  - `normalize_state()` — Pterodactyl `current_state` → `Health` enum
    (`running|online`→Online, `offline|stopped`→Offline, starting/stopping,
    else **Unknown — fail SAFE, never falsely "online"**). PURE + unit-tested.
  - `GET /me/servers/:id/status` — latest sample, or a `stale:true`/`unknown`
    placeholder when none exists yet ("awaiting first check").
  - `GET /me/servers/:id/status/history?range=6h..30d` — `compute_uptime()`
    (PURE) → uptime %, avg/peak players, avg latency, points.
  - `sample::parse_utilization()` (PURE, unwraps `{attributes:{...}}`,
    tolerates missing) + `sample::insert_sample()` (RLS-scoped INSERT). The
    **panel-MCP call inside the sampler is the ONE stubbed piece** — same
    posture as the existing power/console stubs. Everything else (schema, RLS,
    endpoints, aggregation, normalization) is real and unit-tested NOW.
- **Dashboard** (`app/app/servers/[id]/page.tsx`): `serverStatus()` +
  `serverStatusHistory()` in `api.ts` (+ mock derivations), types
  `ServerStatus`/`ServerStatusPoint`/`ServerUptime` mirroring the Rust DTOs
  (snake_case). Poll **every 30s while mounted AND `document.visibilityState`
  === 'visible'`** (pause when hidden; re-tick on `visibilitychange`). Render
  live health/players/CPU/memory with "live · updated {time}" / "awaiting first
  check" states; **fall back to the static `server.*` columns when the sample is
  stale/absent** so a fresh server still renders.

## Key design rule

Separate the **read path** (schema + endpoints + normalization + polling —
build and PROVE this fully now) from the **effector sampler seam** (the actual
panel-MCP `get_server_utilization` call — stub it like power/console until the
panel-MCP effector lands). This lets you ship a real, testable, RLS-proven
system without fabricating an effector you can't verify against a live panel.

## Adding `stopping` to `ServerHealth` — the ripple

Adding a variant to `ServerHealth` (`'online'|'offline'|'starting'|'stopping'|
'unknown'`) breaks every `Record<ServerHealth,string>` / `Record<GameServer['health'],string>`
map (exhaustiveness). `tsc --noEmit` names them precisely — fix each HEALTH_COLOR
map (`app/app/page.tsx`, `app/app/servers/page.tsx`) and the `StatusPill`
STATUS_TONE map. `stopping` = amber (transitional), same as `starting`.
