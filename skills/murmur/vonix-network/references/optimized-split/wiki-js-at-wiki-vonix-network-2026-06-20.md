# Wiki.js at wiki.vonix.network (2026-06-20)

_Source: `vonix/vonix-network/SKILL.md` split from staged optimization 20260702T230816Z._

The public knowledge base lives at `https://wiki.vonix.network`. **Wiki.js 2.5.314** running as `wikijs.service` (root, working dir `/var/www/Wiki`, port 3210 loopback). nginx vhost `/etc/nginx/sites-enabled/wiki.vonix.network` reverse-proxies to it; cert via certbot `--nginx -d wiki.vonix.network` (LE, autorenew).

**Credentials (all mode 600 — never `cat`):**
| Path | Contents |
|---|---|
| `/var/www/Wiki/.db-password` | Postgres `wikijs` role TCP password (peer auth is also available) |
| `/var/www/Wiki/.admin-credentials` | `email:`+`password:` for the local `admin@vonix.network` Wiki.js admin (one-shot setup credential — operator rotates on first login) |
| `/var/www/Wiki/.api-token-velt` | Long-lived Wiki.js API JWT used by Velt's `vonix_wiki_search`/`vonix_wiki_get` tools |
| `/var/www/Wiki/config.yml` | Mode 640; loads `db.pass` from disk on boot. Never edit by hand without re-reading via `yaml.safe_load`/`safe_dump` to avoid corrupting the pw field. |

**Postgres:** dedicated database `wiki` owned by role `wikijs` (separate from `venary_beta`). Inspect via `sudo -u postgres psql -d wiki -tAc '...'` (peer auth, no creds on argv).

**Editing wiki content:** there are TWO ways:

1. **Wiki.js admin UI** (operator-preferred for content): https://wiki.vonix.network/login, full WYSIWYG/Markdown editor, page history, tags, permissions, navigation tree, theming, search reindex.
2. **GraphQL API** (for bulk/programmatic ops): POST to `http://127.0.0.1:3210/graphql` with `Authorization: Bearer <token>`. Pages live under `pages { create, update, singleByPath(path,locale), search(query,locale) }`. Login mutation: `authentication.login(username,password,strategy)`. The "modpacks/<slug>" path convention is what Velt's tools expect.

**Theming:** dark by default. Custom Vonix CSS injected via the `theming.setConfig(injectCSS:...)` mutation — purple `#c084fc` accent, Vonix gradient on headings. Re-tune in admin UI → Theming → Inject CSS.

**Velt integration:** Velt's `vonix_wiki_search` and `vonix_wiki_get` tools query Wiki.js GraphQL (not Postgres). The previous `velt_wiki_articles` table + `/api/wiki/*` Venary module + `vonix.network/wiki/*` Astro pages are RETIRED. Old `/wiki/modpack-<slug>` URLs 301 to `wiki.vonix.network/modpacks/<slug>` via the `vonix.network` nginx vhost (single `^~` location block — see the file for the regex).

**Wiki.js theming CSS specificity gotcha (2026-06-20):** Wiki.js ships built-in rules like `#root .v-application .grey.darken-4-d3 { background: gray !important; }` with specificity 121. Any class-only override in `theming.setConfig(injectCSS:...)` LOSES. Must prefix every override with `#root .v-application ...` to win. Also: Wiki.js extends Vuetify's `.grey` scale with custom variants `.grey.darken-4-d1` through `-d5` (darker) and `.grey.darken-4-l1` through `-l5` (lighter) — must override each explicitly. `[class*="..."]` attribute selectors get stripped by Wiki.js's CSS sanitizer on save. Edit via GraphQL `theming.setConfig` mutation with token from `/var/www/Wiki/.api-token-velt`. Backups in `/var/www/Wiki/theme-backups/`. Service worker caches aggressively — append `?cb=vN` cache-buster when iterating. The current Discord-purple theme (v6) uses palette: rail/header `#14091F`, page-header band `#1A0E2E`, TOC `#241338`, main `#2D1947`, hover `#3A2358`, active `#4A2D72`, accent `#C77DFF`, links `#C084FC`.

**Retired-but-preserved artifacts (don't reinstate without cause):**
- `/var/www/VenaryService/server/modules/wizedeck/` — kept on disk for git history; its mount in `app.js` is commented out
- `velt_wiki_articles` Postgres table — preserved but unused. Could be repurposed as a "draft staging" table for future Wiki.js ingest pipeline.
