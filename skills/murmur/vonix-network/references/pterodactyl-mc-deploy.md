# Pterodactyl / Minecraft server deploy — player-respect rules

WeedMeister-stated operational rule, 2026-06-21: **never restart a Pterodactyl-managed Minecraft server while players are online**. Required flow for any mod deploy, jar swap, config change, or maintenance restart:

1. **Always check player count first** via `pterodactyl-mcp` MCP tools (list_servers → per-server resource utilization includes player count via the panel API).
2. **If 0 players online → safe to restart now.** Proceed with deploy.
3. **If >0 players online:**
   - Broadcast in-game: `say [Vonix] Server restart in 30 minutes for mod update. Please reach a safe location.` (or appropriate variant).
   - Set a reminder T-30 (immediate), broadcast again at T-10, T-5, T-1, T-0.
   - At each milestone re-check player count. If everyone has logged off before the window elapses, you may restart early.
   - Only execute the restart when either (a) the 30-min window has fully elapsed, or (b) player count has dropped to 0.
4. **Never silently restart "because the player count was probably low".** Always verify with a fresh MCP call.

## Player-count source-of-truth: `list`, not log parsing

The console `list` command (`There are N of a max of M players online: ...`) is the **only authoritative** source for current online players. Heuristic log-parsers that count `joined the game` / `left the game` events drift fast — players time out, get kicked silently, the log rotates, the count goes wrong. Empirically observed 2026-06-22: log-parse `players` helper reported "1 player (T_RageMan)" when `list` showed 6. Always reach for `list`.

When using a ptero.py-style helper, the `players` subcommand MUST `send list` then poll the log for the response. Pseudocode:

```python
def players():
    send_command("list")
    # wait for log to flush
    for _ in range(8):
        time.sleep(0.5)
        log = tail_log(80)
        m = re.search(r"There are (\d+) of a max of (\d+) players online:\s*(.*?)$", log, re.M)
        if m: return int(m[1]), m[3].strip().split(", ") if m[3] else []
    raise TimeoutError("list response not seen")
```

Log-parsing join/leave counts is **only** acceptable as a fallback when `list` is unavailable (server console offline). Never as primary.

## Test on a local boot-test server BEFORE deploying to prod — and use the actual modpack

When the operator says "test before deploying," they mean: spin up a local server on `servercheap` that **mirrors the production modset and config exactly**, then verify the candidate jar loads cleanly against that environment. A 2-mod stub (AsyncLocator + Lootr alone) is NOT a valid test — it can't catch interactions with other mods in the pack that depend on the same Forge events, classloaders, or class-transformers.

Empirically observed 2026-06-22: a 2-mod stub test was attempted first and the operator corrected it twice ("You are to test with actual isle of berk modpack to make sure it doesnt have compatibility problems"). The correct workflow is below.

### Mirror prod mods + configs via Pterodactyl files API

The Pterodactyl client API has a `/files/download` endpoint that returns a signed one-time URL per file. Use it to mirror an entire prod directory tree:

```python
# /tmp/mirror_dir.py — walks a remote Pterodactyl directory, downloading every file
import os, sys, json, urllib.parse, urllib.request, subprocess
PANEL = os.environ["PTERODACTYL_PANEL_URL"].rstrip("/")
KEY = os.environ["PTERODACTYL_CLIENT_API_KEY"]
SID = os.environ.get("PTERO_SID")
HDR = {"Authorization": f"Bearer {KEY}", "Accept":"application/json",
       "User-Agent":"Mozilla/5.0 (Hermes mirror)"}
SRC, DST = sys.argv[1], sys.argv[2]

def get(path, params=""):
    url = f"{PANEL}/api/client/servers/{SID}{path}{params}"
    return urllib.request.urlopen(urllib.request.Request(url, headers=HDR), timeout=60).read()

def walk(remote, local):
    os.makedirs(local, exist_ok=True)
    data = json.loads(get("/files/list","?directory=" + urllib.parse.quote(remote)))
    for it in data["data"]:
        a = it["attributes"]; name=a["name"]
        rpath = remote.rstrip("/") + "/" + name
        lpath = os.path.join(local, name)
        if a.get("is_file"):
            if os.path.exists(lpath) and os.path.getsize(lpath)==a["size"]: continue
            resp = json.loads(get("/files/download","?file=" + urllib.parse.quote(rpath)))
            url = resp["attributes"]["url"]
            subprocess.run(["curl","-fsSL","-o",lpath,url], check=True, timeout=120)
            print(f"  {rpath}", file=sys.stderr)
        else:
            walk(rpath, lpath)

walk(SRC, DST)
```

Reusable across `/mods`, `/config`, `/defaultconfigs`, `/world/serverconfig`. **The full ready-to-run helper is at `scripts/mirror_ptero_dir.py` in this skill** — call it directly.

Mirror sequence for a Forge MC boot test:
1. `python3 mirror_ptero_dir.py /mods /root/test-<slug>/mods` — every mod jar (don't rely on local cache; cache drift is real)
2. `python3 mirror_ptero_dir.py /config /root/test-<slug>/config` — global mod configs
3. `python3 mirror_ptero_dir.py /defaultconfigs /root/test-<slug>/defaultconfigs` — Forge default config tree
4. `python3 mirror_ptero_dir.py /world/serverconfig /root/test-<slug>/world/serverconfig` — per-world serverconfig (asynclocator-server.toml etc. live here, NOT in `/config`)
5. Swap the candidate jar: `rm mods/<old>.jar && curl -fsSL -o mods/<new>.jar <github-release-url>`

### Boot test envelope

```sh
mkdir -p /root/test-<slug> && cd /root/test-<slug>
curl -fsSL -o forge-installer.jar "https://maven.minecraftforge.net/net/minecraftforge/forge/<MCVER>-<FORGEVER>/forge-<MCVER>-<FORGEVER>-installer.jar"
echo eula=true > eula.txt
java -jar forge-installer.jar --installServer
echo "-Xmx6G -Xms2G -XX:+UseG1GC" > user_jvm_args.txt
cat > server.properties <<EOF
server-port=25700
online-mode=false
motd=Compat Test
max-players=2
spawn-protection=0
EOF
# ... mirror mods+configs into the dir per recipe above ...
./run.sh nogui
```

Forge 1.18.2-40.3.0 boots to "Done" in ~75-90s against a 97-mod pack on servercheap (6 vCPU Cascadelake, no GPU needed, peaks at ~3.8 GB RSS during worldgen).

### Success markers (what "Done" looks like)

- `Done (XX.Xs)! For help, type "help"` from DedicatedServer — primary signal
- `Starting async-locator executor with N thread(s)` from `br.as.AsyncLocatorMod/AsyncLocator` — proves the mod's lifecycle hooks ran
- Server listening on the configured port (`ss -tlnp | grep <port>`)
- On clean shutdown: `Shutting down async-locator executor` — lifecycle teardown also working
- **`Configuration file ./world/serverconfig/asynclocator-server.toml is not correct. Correcting` is EXPECTED, not an error.** This is the v1.18.2-1.3.0+ Refined fork adding new `Features.*` keys with default values while preserving existing flat top-level keys. Operators sometimes panic at "is not correct" — it's the config migration path doing its job.

### Pre-existing data-pack errors to ignore

Modded Minecraft logs at startup are noisy. Treat these as pre-existing — they're the same on prod, not caused by your candidate jar:
- `dragon_wars` tag-list JSON: `Unterminated array at line N column M path $.values[N]`, `Use JsonReader.setLenient(true)`
- `quark:*_chest` advancement parse errors from sophisticatedstorage (quark isn't in the pack)
- `hybridsplus:*_scales`, `off_the_grid:*_scales` unknown-item recipe errors
- `dred_dragons:deleted_mod_element` recipe errors
- `LEAA Datapack.zip` tag references to non-existent `additions:tick`, `additions:load`

If your candidate jar's package shows up in a fresh stack trace post-init that wasn't there pre-deploy, **that's** the signal. Filter ERROR/FATAL lines by mod package:

```sh
grep -nE "brightspark|<your_mod_package>" /root/test-<slug>/logs/latest.log | grep -iE "error|exception|fail"
```

### Cleanup

When the test passes:
```sh
kill <java-pid>  # or send /stop via console
# Wait for "ThreadedAnvilChunkStorage: All dimensions are saved" and "Shutting down async-locator executor"
# Then preserve test-berk/ for next iteration OR rm -rf if disk-tight (1-2 GB)
```

## CurseForge manifest → mod URL resolution (headless, no API key)

When a modpack ZIP is needed for compatibility check but you don't want to wait for an operator to provision a CurseForge Core API key, use the **`api.curse.tools`** community mirror:

```sh
# 1) Resolve modpack slug → project id + latest file id
curl -fsSL -A "Mozilla/5.0" "https://api.curse.tools/v1/cf/mods/search?gameId=432&slug=<modpack-slug>"

# 2) List modpack files
curl -fsSL -A "Mozilla/5.0" "https://api.curse.tools/v1/cf/mods/<projectID>/files?pageSize=5"

# 3) Each file in the manifest's "files" array (projectID + fileID) resolves to a CDN URL via:
curl -fsSL -A "Mozilla/5.0" "https://api.curse.tools/v1/cf/mods/<projectID>/files/<fileID>/download-url"
# → { "data": "https://edge.forgecdn.net/files/.../mod.jar" }
```

Bulk-resolution loop for all mods in a modpack:

```python
import json, urllib.request, sys
m = json.load(open('manifest.json'))   # extracted from the modpack ZIP
urls = []
for f in m['files']:
    pid, fid = f['projectID'], f['fileID']
    req = urllib.request.Request(
        f"https://api.curse.tools/v1/cf/mods/{pid}/files/{fid}/download-url",
        headers={'User-Agent':'Mozilla/5.0'})
    d = json.loads(urllib.request.urlopen(req, timeout=20).read())
    if d.get('data'): urls.append(d['data'])
open('urls.txt','w').write('\n'.join(urls))
# Then: xargs -n1 -P8 -a urls.txt curl -fsSL -A "Mozilla/5.0" -O
```

This works **without** any CF API key. The mirror has a rate limit but 129 mods resolved in ~30s in practice (2026-06-22 NewBerksDawn 3.1.7).

**Caveat:** modpack ZIPs include client-side cruft (shaders, resource packs, FastLoad client jars) that aren't on the prod server. For a server-side compat test, **prefer mirroring prod's actual `/mods` directory** (recipe above) over expanding the modpack ZIP. Use the modpack ZIP path only when prod is unreachable or you need the operator-facing modlist for documentation.

## Other deploy hygiene (same incident)

- **Move-not-delete for old jars.** When swapping in a new mod jar, move the displaced jar to `mods/disabled-<YYYY-MM-DD>/` rather than deleting it. One move = instant rollback if the new jar misbehaves.
- **Filenames to retire when deploying VonixServerUtilities:** `vonix-site-connect*.jar` (deprecated 2026-06-21), `VonixCore*.jar` (legacy precursor), prior `vonix-server-utilities-*.jar` builds.
- **Pilot first, fan out second.** Deploy to one server, verify clean boot end-to-end (look for `[VonixSU] Database ready at <path>` in console + absence of fatal errors), get operator go-ahead, THEN fan out to the rest sequentially. Sequential, not parallel — if jar has a latent bug you want to catch it before all 6 packs are broken.

## Trust panel reality over mc_servers DB

The `mc_servers` Postgres table holds operator-curated metadata (modpack_name, version string, CurseForge URL). It can be **stale or wrong** for loader info. Example: `mc_servers."Protocol Zero".version = 'Neoforge 1.21.1'` but if the DB drifted, the actual server might be on a different loader. Always sanity-check loader via Pterodactyl panel (egg/docker image) before picking which VonixSU jar to ship.

When DB and panel disagree, panel wins. Update the DB row afterwards if convenient.

## CurseForge server-pack downloading (headless)

The CurseForge web surface is behind Cloudflare interactive challenge — `curl` against `curseforge.com` returns HTTP 403 with `cf-mitigated: challenge`. Cannot scrape headlessly.

Two viable paths for getting server packs onto servercheap for local boot tests:

1. **CurseForge Core API key** — operator mints one at `console.curseforge.com` (free, 2 min). Set as `CURSEFORGE_API_KEY=...` in `/etc/venary.env`. Then API calls to `api.curseforge.com/v1/mods/<id>/files/<fileid>/download-url` return a redirect to `edge.forgecdn.net`, which serves the file without auth. One key works across all packs.
2. **Direct edge.forgecdn.net URLs** — operator grabs the server-files button URL from each pack's CurseForge page (browser-side, JS interaction needed) and pastes them. `curl -fLO` works once you have the resolved URL.

`packwiz` is an authoring tool not a downloader. `ftb-app-cli` is FTB-only. `mrpack-install` is Modrinth-only. None of those fit the typical CurseForge-modpack workflow.

## Resource envelope on servercheap for local boot tests

24 GB total RAM with Venary + Postgres + Tradurai + Wiki.js etc. holding ~8 GB resident → ~15 GB available. One modded server at a time with these flags is safe:

```
-Xms2G -Xmx5G -XX:MaxMetaspaceSize=512M -XX:MaxDirectMemorySize=1G
```

Avoid fixed `-Xmx6G` or `MaxRAMPercentage=40` — both can land at ~7.5 GB RSS due to direct buffers + native lib + GC overhead, colliding with the Venary 8 GB reserve and risking OOM-kill of production.

Sequential testing only. Cleanup pattern per pack: `mkdir /tmp/mc-test-<slug>`, download, unzip, drop jar in `mods/`, boot, capture last 200 log lines, `/stop`, `rm -rf /tmp/mc-test-<slug>`. Disk usage stays under 8 GB at any moment.

Boot success criteria:
- Log line `Done (XX.Xs)! For help, type "help"` from vanilla MC
- Log line `[VonixSU] Database ready at <path>`
- `/vonixsu version` console command returns expected version string
- `/vonixsu feature list` returns the 12 feature keys
- No `Caused by:` stacktraces between mod load start and "Done"

## pterodactyl-mcp MCP server (already wired in Hermes config)

The `pterodactyl-mcp` MCP server is registered in `~/.hermes/config.yaml` under `mcp_servers`. Source at `/opt/pterodactyl-mcp/`. Tools include `list_servers`, `get_account`, file/power/console operations. **No additional credentials needed** — the MCP server holds its own panel API key. Use these tools for any production-server enumeration, status checks, jar deploys, or console interactions. Do NOT ask the operator to mint or paste API keys when the MCP can do the call directly.

Pterodactyl tool calls go over HTTPS to the panel; no SSH needed. Modpack servers may run on a different host than servercheap — irrelevant for our purposes, the MCP handles the routing.
