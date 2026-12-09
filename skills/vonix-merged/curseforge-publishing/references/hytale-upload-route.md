# Hytale on CurseForge — route, labels, metadata, read-back

Everything here is verified against live CurseForge responses for project `1760229`
(`curseforge.com/hytale/mods/viscord`, game `hytale`).

## The one thing people get wrong

**A Hytale project uploads fine with the ordinary site token.** No official API key is required. The
blocker is the game-version *label*, not the credential. Do not escalate for a key until the correct
label has actually been rejected.

## The label is `Early Access`

Hytale has a single CurseForge game version, named exactly **`Early Access`**. Evidence: a live Hytale
project page (`curseforge.com/hytale/worlds/dungeon-of-wolves/files`, project `1432193`) prints
`### Game Versions` → `Early Access`, and the file row is tagged `Early Access`.

```json
{ "game_version_names": ["Early Access"] }
```

Any build number (`0.7.4`, `0.7`, `1.0`) is rejected with `1020`.

## Where labels can and cannot be read

| Source | Result |
|---|---|
| `minecraft.curseforge.com/api/game/versions` (site token) | ~7,623 entries, **all Minecraft** |
| `hytale.curseforge.com/api/game/versions` | **404** — no Hytale catalog exists on the legacy API |
| `www.curseforge.com/api/game/versions` | a different game's 29 entries (not Hytale) |
| `api.curseforge.com/v1/games/<id>/versions` | correct, but needs an official API key |
| `web_extract` on any Hytale project's `/files` page | **works** — prints the Game Versions block |
| curl / headless browser on curseforge.com HTML | `403` / `_cf-lb_`; do not bother |

So: to discover a label, run the extractor against a live Hytale project's `/files` page. Hytale game id
is `70216` per third-party docs (Minecraft is `432`), unverified against `/v1/games` without a key.

## Metadata shape depends on the route — never send both

| Route | Key | Type |
|---|---|---|
| legacy site (`/api/projects/<id>/upload-file`) | `gameVersionNames` | list of **strings** |
| official v1 (`/v1/projects/<id>/upload-file`) | `gameVersions` | list of **names** (strings) |
| either route, ID form (Minecraft) | `gameVersions` | list of **integers** |

Sending `gameVersionNames` and `gameVersions` in the same packet makes the legacy validator read
`gameVersions` as integers:

```
HTTP 400 errorCode 1002: Error in field `metadata`: Invalid type. Expected Integer but got String.
Path 'gameVersions[0]'
```

That is a packet-shape bug, not a version bug — fix the metadata builder, not the label.

## Error codes, and what each actually means

- `1020 No valid game version recieved` (their spelling) — the **label** is wrong for this project's game.
  Creates no file, so it is a free probe.
- `1002 Invalid type. Expected Integer but got String. Path 'gameVersions[0]'` — you sent name strings on
  the legacy route, or both keys at once.
- `1009 Invalid game version ID ... belongs to an invalid dependency` — the ID is real but not valid for
  *this* project's version set; switch that file to `game_version_names`.
- `403 Forbidden resource` on `api/v1/mods/<id>` and `api/v1/games` — those need the official API key.
  `api/v1/mods/<id>/files` is the public exception (send a browser User-Agent).

## Read-back, and the moderation signature

Anonymous, with a browser UA:

```bash
curl -sS -A '<browser UA>' "https://www.curseforge.com/api/v1/mods/<project>/files?sort=dateCreated&sortDescending=true"
curl -sS -A '<browser UA>' "https://www.curseforge.com/api/v1/mods/<project>/files/<fileId>"
```

- Upload accepted → `{"id": <fileId>}`.
- Still in moderation → list answers `{"data":[],"pagination":{}}` **and** the record answers
  `{"data":null}` (HTTP 200, not 404). `api.cfwidget.com/<project>?files=true` stays empty too.
- Never call that "published". Report the file id as acknowledged-pending-review, and do not re-upload —
  a retry creates a duplicate file.

## The MCP already knows this

`mcp-source/curseforge-mcp`:

1. `PROJECT_GAMES` in `server.py` maps project id → game. Minecraft ids keep the legacy route; `1760229`
   is `hytale`.
2. `curseforge/api.py` carries an optional v1 client (`list_games_v1`, `list_game_versions_v1`,
   `get_mod_v1`, `upload_file_v1`) that activates only when `CURSEFORGE_API_KEY` is configured.
3. `_metadata(item, v1=...)` emits the route-correct key. Route is decided **before** the packet is
   built; do not "send both to be safe".
4. `list_game_versions` accepts `game` / `game_id` / `slug`; with no key it returns a plain message
   saying the key is missing rather than a misleading version error.
5. Stale MCP processes keep old code — kill every `python.exe .../curseforge-mcp/server.py` before
   retesting.

## Working recipe for the next Hytale release

```json
{
  "project_id": 1760229,
  "dry_run": true,
  "files": [{
    "file_path": "C:/Users/Pargon/DEV/<repo>/build/libs/<mod>-hytale-<ver>.jar",
    "display_name": "<jar name>.jar",
    "changelog": "<markdown>",
    "changelog_type": "markdown",
    "release_type": "release",
    "manual_release": false,
    "game_version_names": ["Early Access"]
  }]
}
```

Check the dry-run `sha256`/`size_bytes` against the local jar (and against the GitHub release asset),
then repeat with `dry_run: false`, then read back as above.

## Description conventions for a Hytale page

The CurseForge description is a **blurb, not a manual** — the owner will say so. Target ~1.5k characters:
intro paragraph, `## What it does` bullets, `## Install` with the config block, `## Requirements`,
`## Notes`, `## Support`. Every deep reference (all keys, troubleshooting, FAQ) belongs in the repo as
`docs/GUIDE.md`, linked from the description. Shipping a 300-line manual as the description is a
correction waiting to happen.
