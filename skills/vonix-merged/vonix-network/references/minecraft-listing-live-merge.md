# /minecraft listing — build-time snapshot + live API merge

The public `/minecraft` server listing on `vonix.network` is a Svelte
island (`ServersMagazine.svelte`) that reads a build-time JSON snapshot
at `/data/servers-with-media.json` for the initial render, then merges
fresh admin-controlled fields from `api.vonix.network/minecraft/servers`
so admin edits take effect **without waiting for a rebuild**.

The individual server detail page (`ServerDetail.svelte` on
`/minecraft/server?id=<uuid>`) reads `mc.detail(id)` for server data +
status and also pulls `media` from the same build-time JSON for the
hero/thumbnail/summary.

## The trap (before the merge existed)

Admin toggles like `hide_port`, address changes, or version bumps saved
correctly to Postgres (`sudo -u postgres psql -d venary_beta -tAc
"SELECT name, hide_port, port FROM mc_servers ORDER BY sort_order,name;"`)
and were returned by the public API, but the public listing kept showing
the stale value until the site was rebuilt. Fingerprint: user toggles
"Hide Port" in admin → API confirms it saved → listing on
vonix.network/minecraft still shows the port.

Root cause: the listing was rendering `s.port`, `s.hide_port`,
`s.address` directly from the build-time snapshot, and the static build
freezes those values at build time.

## The fix (already applied, do not undo)

In `ServersMagazine.svelte`, after the initial snapshot is loaded, the island now treats the live Server Manager API as authoritative for both **field freshness** and **membership**:

1. Load/sort `/data/servers-with-media.json` for the enriched initial render.
2. Fetch `${API_BASE}/servers`.
3. Merge live fields over matching snapshot IDs.
4. Append live-only rows (new Server Manager entries such as Liminal Industries / The Backrooms) with lightweight media built from `hero_url`, `icon`, `description`, and `modpack_name`.
5. Start status polling for both snapshot and appended rows, guarding against duplicate timers via a `polledIds` set.
6. If the static snapshot fails, fall back to rendering the live Server Manager list rather than blanking the page.

Rules:

- **Admin-controlled fields** (address, port, hide_port, is_bedrock,
  version, modpack_name, curseforge_url, bluemap_url, description,
  `hero_url`) — MUST be merged from live API. If you add a new
  admin-editable column to `mc_servers`, extend the merge here or admin
  edits will silently regress to the build-time value.
- **Direct admin media overrides**: `hero_url` is the exception to the
  old "media stays build-time" rule. It is a direct URL chosen in the
  dashboard, so `ServersMagazine.svelte` should merge it into
  `media.hero` live; `src/pages/data/servers-with-media.json.ts` should
  also apply it during builds. Normalize `/uploads/...` values to
  `https://api.vonix.network/uploads/...` before emitting them to the
  public home site.
- **Expensive/enriched media** (CurseForge scrape-derived categories/accent/author/downloads and richer hero/summary when no `hero_url` exists) intentionally stays build-time for snapshot rows. For **live-only appended rows**, build a lightweight `media` object from the live row (`hero_url`, `icon`, `description`, `modpack_name`) so brand-new servers are visible immediately; the next Astro build can enrich them later. Do NOT move the scraper into a runtime fetch unless you also move/cache the scraper as a runtime service.
- Failure of the live-merge fetch is silent by design — the user still
  sees the (slightly stale) static snapshot, better than a blank page.

## Also: server detail page `smartPing` fragility

`GET /minecraft/servers/:id` on Venary calls `smartPing(address, port,
is_bedrock)` inline and used to let a thrown error 500 the whole
response. When `smartPing` threw (network hiccup, game server offline
with a specific error class), the detail page showed the generic
"Server not found or unreachable" — even though the row exists in
`mc_servers` and the API had no reason to fail.

Fix in `server/modules/minecraft/index.js`:

```js
let status = { online: false, players: null, motd: null, version: null, icon: null, responseTimeMs: null };
try {
    const s = await smartPing(server.address, server.port, !!server.is_bedrock);
    if (s) status = s;
} catch (pingErr) {
    console.warn('[MC] Server detail smartPing failed for', server.id, pingErr && pingErr.message);
}
```

Always ship server row + zero-status fallback on ping failure, never a
500. The client polls `/servers/:id/status` on its own timer anyway.

## Verification recipe

After changing admin fields or the merge logic:

1. Change a field in admin.vonix.network (e.g. toggle Stone Block 4's
   Hide Port).
2. `sudo -u postgres psql -d venary_beta -tAc "SELECT name, hide_port
   FROM mc_servers WHERE name = 'Stone Block 4';"` — DB actually
   changed.
3. `curl -sS https://api.vonix.network/minecraft/servers | python3 -c
   "import json,sys; a=json.load(sys.stdin); [print(s['name'], s.get('hide_port')) for s in a]"` —
   API returns the fresh value.
4. Load `https://vonix.network/minecraft/` in incognito (bypasses the
   SW cache — see `home-site-service-worker-cache.md`). Confirm the
   listing reflects the new value without a rebuild.
5. If it doesn't: check the browser console for the `${API_BASE}/servers`
   fetch — CORS misconfiguration on `api.vonix.network` will silently
   drop the merge (the `.catch()` swallows it).

## Related

- `references/home-site-service-worker-cache.md` — if the merge landed
  but old HTML is still being served, the SW cache is the culprit; bump
  `SW_VERSION`.
- `references/minecraft-modpack-media-overrides.md` — for the media
  side of the snapshot (which intentionally does NOT participate in
  the live merge).
- `references/minecraft-public-showcase-layout.md` — layout conventions
  for the `/minecraft` page hero + full-bleed rows.
