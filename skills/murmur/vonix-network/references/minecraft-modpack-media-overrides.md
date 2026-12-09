# Minecraft modpack media overrides

Use this when a `/minecraft` server listing on `vonix.network` renders the generated accent/pattern background instead of the expected modpack art.

## Source of truth

- Source tree: `/var/www/VonixNetworkHome-v13-work`
- Build-time endpoint: `src/pages/data/servers-with-media.json.ts`
- Resolver: `src/lib/modpackMedia.ts`
- Manual overrides: `src/data/servers-media.json`
- Deployed JSON artifact: `dist/data/servers-with-media.json`

`modpackMedia.ts` fetches CurseForge metadata through `api.cfwidget.com`, then augments missing media through `api.curse.tools` by project ID. It now automatically maps:

- project logo: `cfwidget.thumbnail` / `cfwidget.logo.url` / `api.curse.tools data.logo.url` → `thumbnail`
- hero/background: first usable CurseForge description `<img>` (badges/social buttons filtered out), else first screenshot, else logo/thumbnail fallback → `hero`

## Common root cause

Some CurseForge projects return an empty top-level thumbnail from `api.cfwidget.com` even though CurseForge itself has a project logo and/or the project description contains usable images. Example observed with Linggango:

- `thumbnail: ""` in `.cache/modpack-media/linggango.json`
- CurseForge/Core-API mirror project logo at `data.logo.url` from `https://api.curse.tools/v1/cf/mods/1343057`: `https://media.forgecdn.net/avatars/1898/308/639186447652047298.webp`
- valid description/background image: `https://i.ibb.co/CKjFgGdY/backgorund.png`

With the current automated resolver, those populate `media.thumbnail` and `media.hero` automatically. Use `src/data/servers-media.json` overrides only for curated author/accent/title/copy or when automatic media selection chooses the wrong image.

## Override pattern

Patch `src/data/servers-media.json`, keyed by CurseForge slug or server UUID, only when auto-selection needs correction. Prefer `thumbnail` for the project logo / right-side art card, and `hero` for the blurred full-row background. Only set both to the same image when the same image should be used in both roles:

```json
"linggango": {
  "thumbnail": "https://media.forgecdn.net/avatars/1898/308/639186447652047298.webp",
  "hero": "https://i.ibb.co/CKjFgGdY/backgorund.png",
  "author": "Linggango team",
  "accent": "#a78bfa"
}
```

To locate a missing CurseForge logo when the public CurseForge page is behind Cloudflare, use the community mirror/Core-API shape:

```bash
python3 - <<'PY'
import json, urllib.request
mod_id = '1343057'
req = urllib.request.Request(f'https://api.curse.tools/v1/cf/mods/{mod_id}', headers={'User-Agent':'VonixNetworkHome/1.0'})
with urllib.request.urlopen(req, timeout=20) as r:
    data = json.load(r)['data']
print(data.get('logo', {}).get('url'))
PY
```

Manual values win over cfwidget for every displayable field. Keep existing `author`, `accent`, categories, etc. unless intentionally changing them.

## Verification ladder

1. Validate JSON: `python3 -m json.tool src/data/servers-media.json >/tmp/servers-media-jsoncheck`.
2. Build from `/var/www/VonixNetworkHome-v13-work` with the project-local Astro CLI, e.g. `node node_modules/astro/astro.js build`; then `chmod -R a+rX dist` if the build path did not run `postbuild`.
3. Inspect `dist/data/servers-with-media.json` for the target server and confirm `media.hero` / `media.thumbnail` are non-empty.
4. Verify live JSON, saving curl output to a temp file before parsing (do not pipe curl directly into Python):
   ```bash
   tmp=$(mktemp)
   curl -sS -A 'Mozilla/5.0' -o "$tmp" 'https://vonix.network/data/servers-with-media.json?verify=media'
   python3 - "$tmp" <<'PY'
import json, sys
j = json.load(open(sys.argv[1]))
for s in j.get('servers', []):
    if s.get('name') == 'Linggango':
        print(s.get('media', {}))
PY
   rm -f "$tmp"
   ```
5. Browser-check the `/minecraft/` page: find the target article, scroll it into view, and verify `.mag-bg-img` / `.mag-art img` `src`, `complete`, and `naturalWidth`.

## Notes / pitfalls

- A `source: "override"` media object can still have auto-filled summary/categories/downloads; the source marker only means at least one manual override won.
- A cache file under `.cache/modpack-media/<slug>.json` may prove the top-level thumbnail is empty, but the durable fix belongs in `src/data/servers-media.json`, not the cache.
- Keep the spelling of upstream image URLs exactly as provided, even if they contain typos like `backgorund.png`.
