# Mod discovery probe recipes

Copy-pasteable, read-only. All output goes to `/tmp` and gets parsed in code — long hit lists truncate if read by eye.

## Facet syntax

`facets` is a JSON array-of-arrays, URL-encoded. Inner array = OR group. Outer array = AND across groups.

```
[["versions:1.18.2"]]                                  -> only that MC version
[["versions:1.18.2"],["categories:forge"]]             -> that version AND forge
[["versions:1.18.2"],["project_type:mod"]]             -> mods only (excludes modpacks/datapacks/plugins)
```

`project_type` values: `mod`, `modpack`, `datapack`, `resourcepack`, `shader`, `plugin`.

Omit the version facet when you want to see what a project supports; include it when you want only installable candidates.

## Multi-query search + merge by slug

Run many narrow theme queries rather than one broad one, then merge. Merging by `slug` dedupes across queries.

```bash
cd /tmp && rm -f mr_*.json
for q in viking norse nordic valhalla longship rune odin draugr valkyrie fjord mead; do
  enc=$(python3 -c "import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1]))" "$q")
  curl -s -H "User-Agent: Research/1.0" -o "mr_$q.json" \
    "https://api.modrinth.com/v2/search?query=$enc&facets=%5B%5B%22versions%3A1.18.2%22%5D%2C%5B%22project_type%3Amod%22%5D%5D&limit=25"
  sleep 0.2
done
```

Merge and rank:

```bash
python3 - <<'EOF'
import json,glob
seen={}
for f in sorted(glob.glob('/tmp/mr_*.json')):
    try: d=json.load(open(f))
    except Exception: continue
    q=f.split('mr_')[1].replace('.json','')
    for h in d.get('hits',[]):
        if h['slug'] not in seen:
            h['_q']=q; seen[h['slug']]=h
for h in sorted(seen.values(), key=lambda x:-x['downloads']):
    print(f"{h['downloads']:>9} | {h['title'][:38]:<38} | {h['slug']:<38} | [{h['_q']}] {h['description'][:70]}")
print('total unique', len(seen))
EOF
```

The `[_q]` tag shows which theme query found each hit — useful for spotting which vocabulary pulled adjacent content.

## Atmosphere sweep (a themed list must be buildable, not just named)

Run these as their own query set and merge into the same pool, tagged so you can label literal-theme vs atmosphere in the report:

```text
building/decor : medieval furniture, decorative, rustic, log cabin, thatch, chimney
food/drink     : mead, ale, brewing, alcohol, cooking, crops
transport      : ships, small ships, boats, sailing, longship
worldgen       : biomes, nordic, tundra, fjord, forests, mountains
combat         : combat, weapons, shields, armor, knights
structures     : villages, structures, dungeons, camps
mobs           : dragons, creatures, fish, livestock
```

`index=downloads` biases toward mods the community actually uses; the default relevance index surfaces more literal-name matches. Run both when the pool is thin.

## The verification loop (the step that makes the list trustworthy)

For every candidate slug, pull its version list and check for a real published file on the target version:

```bash
for s in slug-one slug-two slug-three; do
  curl -s -H "User-Agent: Research/1.0" "https://api.modrinth.com/v2/project/$s/version" -o "/tmp/ver_$s.json"
  python3 - <<EOF
import json
try: vs=json.load(open('/tmp/ver_$s.json'))
except Exception: vs=[]
m=[v for v in vs if '1.18.2' in v.get('game_versions',[])]
print(f"$s: 1.18.2 files = {len(m)}")
if m:
    v=max(m,key=lambda x:x.get('date_published',''))
    print(f"    latest: {v['version_number']} | {v.get('loaders')} | {v.get('date_published','')[:10]} | {v['files'][0]['filename']}")
EOF
  sleep 0.15
done
```

Interpretation:

| Result | Verdict |
|---|---|
| `files = 0` | Not installable on this version. Cut it, or list under "does NOT work". |
| `files >= 1` | Verified. Report the newest matching entry. |
| Verified but much older than the project's latest | Stale branch — usable, label it. |
| Slug 404 / not returned | Not on this platform. Try the other catalog; otherwise mark unverified. |

Whole-project metadata (supported versions/loaders for a project):

```bash
curl -s "https://api.modrinth.com/v2/project/<slug>" -o /tmp/p.json
python3 -c "
import json;d=json.load(open('/tmp/p.json'))
print(d['title'],'| loaders:',d.get('loaders'),'| MC:',','.join(sorted(d.get('game_versions',[]))[:14]))
"
```

A project's `game_versions` list is a **superset** of what it currently ships, and does not encode which loader a given version was built for. Always descend to the version entries to confirm a file exists and for which loader.

## CurseForge

Use the `curseforge` MCP tool. The raw `api.curseforge.com/v1/...` endpoints use a different credential/endpoint path and can return `403 Forbidden: API Key missing or invalid` even while the MCP tool — which carries the operator-configured key in its own process env — answers normally. That 403 is a property of the raw endpoint path, **not** evidence about the mod or the catalog.

Consequences for the report:

- CurseForge project pages sit behind Cloudflare and commonly 403 automated fetches, so a CurseForge-only project's version list is often unverifiable from here.
- Search-engine snippets ("1.18.2 · Forge") are **not** file listings and prove nothing about installability.
- Keep CurseForge-only entries in a separate **"unverified — check manually"** group. Never blend them into the verified list.

## Cross-catalog sanity check

When a mod exists on both platforms, the Modrinth file list is the cheaper verification path and usually mirrors the CurseForge releases. Use it to promote a candidate to verified even when the CurseForge page itself is fetch-blocked.

## Adjacent skills

- `minecraft-mod-adoption-review` — verify one chosen artifact's mechanism, mixins, and world-write safety before it touches a live server.
- `minecraft-modpack-server` — host the pack once the mod set is decided.
