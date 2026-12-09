# Resolving CurseForge modpacks for parity testing

When the user shares a CurseForge modpack URL (e.g.
`https://www.curseforge.com/minecraft/modpacks/<slug>`) and you want the actual
download URLs for every mod, CurseForge's official API requires a key. Bypass
that with **api.curse.tools** — a community mirror that proxies the CF API
without needing a key. (Verified working as of mid-2026; if it goes down, the
fallback is to ask the user for a CurseForge API key or scrape the page.)

## Lookup recipe

```python
import json, urllib.request

UA = {"User-Agent": "Mozilla/5.0"}

# 1. Resolve slug → modpack id + latest file.
slug = "new-berks-dawn"
r = urllib.request.Request(f"https://api.curse.tools/v1/cf/mods/search?gameId=432&slug={slug}", headers=UA)
hit = json.loads(urllib.request.urlopen(r, timeout=30).read())["data"][0]
print(hit["id"], hit["name"])
for f in hit.get("latestFiles", [])[:5]:
    print("  ", f["id"], f["fileName"])

# 2. List all files for a project (paged).
r = urllib.request.Request(f"https://api.curse.tools/v1/cf/mods/{hit['id']}/files?pageSize=10", headers=UA)
files = json.loads(urllib.request.urlopen(r, timeout=30).read())["data"]
for f in files:
    print(f["id"], f["fileName"], f.get("downloadUrl"))
```

## Resolving the modpack's manifest.json

Inside `<pack>.zip` there is `manifest.json` with the full mod list as
`projectID` / `fileID` pairs. CF doesn't always populate `downloadUrl` in the
search response, so use the dedicated endpoint:

```python
url = f"https://api.curse.tools/v1/cf/mods/{pid}/files/{fid}/download-url"
dl = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=15).read())["data"]
```

129 mods resolved cleanly in this pattern with no missing entries. Then
`xargs -n1 -P8 curl -fsSL -A "Mozilla/5.0" -O` for parallel download.

## Pitfall: modpack ZIP ≠ deployed server mod set

The CurseForge pack contains the **client-facing** set: shaders, resource
packs, client-only mods (BHMenu, Iceberg, Visuality), and embedded textures.
The **deployed Pterodactyl server** has server-only additions (vonix_server_utilities,
viscord-forge, openpartiesandclaims server build, fullstackwatchdog) that
**aren't in the pack**.

For parity testing, prefer mirroring `/mods` from the live server (see
`scripts/mirror_prod.py`) rather than reconstructing from the modpack ZIP.
Only fall back to the pack ZIP when prod isn't reachable.

## Other CF API tricks

- `gameId=432` is Minecraft. Other games have different ids (look it up via
  `/v1/cf/games`).
- `classId=4471` is "Modpacks". `classId=6` is "Mods". Useful for filtering
  search results to one category.
- `categoryIds=<id>` filter narrows to a specific modloader/version category
  set if you need to disambiguate slugs.
