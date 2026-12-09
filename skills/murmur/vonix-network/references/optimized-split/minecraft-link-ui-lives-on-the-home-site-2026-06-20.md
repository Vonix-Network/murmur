# Minecraft link UI lives on the home site (2026-06-20)

_Source: `vonix/vonix-network/SKILL.md` split from staged optimization 20260702T230816Z._

The MC link/unlink flow (`/account/link-minecraft/` on vonix.network) is the only place users link a Minecraft account. The page is auth-gated client-side via `ensureBoot()` + `$effect` — anonymous visitors get redirected to `/login?next=/account/link-minecraft`.

- Page: `/var/www/VonixNetworkHome-v13-work/src/pages/account/link-minecraft.astro` (BaseLayout, `noindex`).
- Island: `/var/www/VonixNetworkHome-v13-work/src/islands/account/LinkMinecraft.svelte` (`client:load`). Renders three states: loading, unlinked (form with `/link` instructions + code input), linked (mc-head + UUID + unlink confirmation).
- Client helpers: `linkMinecraft(code)` + `unlinkMinecraft()` in `src/lib/auth.ts`. They POST/DELETE `api.vonix.network/minecraft/link` (no `/api/` prefix — the unified API host strips it), then call `me()` to refresh `currentUser`.
- Dropdown entry: `src/islands/HeaderUser.svelte` desktop menu + mobile drawer, between Settings and Open Social. Label is "Link Minecraft" when unlinked, "Minecraft: <username>" when linked.
- Sitemap: `/account/*` is excluded in `astro.config.mjs` sitemap filter (joined to the existing auth-route exclusion regex).
- Backend enrichment: `enrichWithDonationRank()` in `server/modules/auth/index.js` now also attaches `minecraft_username` + `minecraft_uuid` from `linked_accounts` to the `/auth/me` response — single source of truth, no extra round-trip.

Legacy redirect: `social.vonix.network/minecraft/link*` is bounced to the new URL by the social SPA's router (`public/js/core/router.js`). The Venary `pages/minecraft-link.html` and `js/pages/minecraft-link.js` were deleted; the route entry in `router.js` was removed. Backend endpoints (`POST /api/minecraft/link`, `DELETE /api/minecraft/link`, the in-game `/link/generate`) stay where they are — only the UI moved.
