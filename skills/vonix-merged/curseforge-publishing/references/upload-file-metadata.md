# CurseForge upload-file metadata: version-ID resolution and dry-run gate

The `upload-files` route takes a flat list of **numeric game-version IDs**, not
names. Picking them wrong is the most common cause of a 400, and the error
messages name the problem only obliquely. Resolve IDs from the live version list
every time; do not carry IDs between sessions from memory.

> This file covers the **MCP / `upload_files` (numeric-ID) route**. For the
> owner-authorized direct site-token route, which takes `gameVersionNames` as names and
> has its own content-type trap, load `references/direct-multipart-upload-route.md`
> instead — the two packets are not interchangeable.

## Required version-ID groups

A Minecraft mod file needs entries from at least **three** groups, and the API
rejects an upload that is missing any of them:

| Group | Purpose | How to identify | Example (1.18.2 / Forge) |
|---|---|---|---|
| `gameVersionTypeID: 1` | Game version group | Has the MC release name | `9008` = "1.18.2" |
| `gameVersionTypeID: 68441` | Mod loader | Named `Forge`, `Fabric`, `NeoForge`, … | `7498` = "Forge" |
| `gameVersionTypeID: 2` | Java version | Named `Java 17`, `Java 21`, … | `8326` = "Java 17" |
| `gameVersionTypeID: 75208` | **Environment (client/server)** | Names are exactly `Client` / `Server` | `9639` = "Server" |

The environment group is the one most easily missed. There is no default — the
API will not infer it from the mod's `mods.toml` side declarations or from
whether the jar contains client `assets/`.

## Duplicate version names: pick the right one

CurseForge's version list contains **duplicate names across different
`gameVersionTypeID`s** (the `type 73250` group also carries MC release names and
is **not** the group the upload route accepts), so match on `gameVersionTypeID`
first and never on name alone when building IDs.

The IDs themselves are **not stable knowledge** — do not trust a hardcoded ID
table, including one written in this file. A resolution that looks correct by
group can still be rejected per project: building the packet from `type 1` gave
`1.18.2 → 9016`, and the API answered `1009 … belongs to an invalid dependency`
for a project that accepts 1.18.2 files. The reliable remedy is the name route,
not another ID hunt — see the `1009` entry below.

Resolution rule: filter the version list by `gameVersionTypeID`, build the IDs,
and treat **any** `1009` on the first file as the signal to switch that whole
matrix to `game_version_names` instead of re-deriving IDs.

```python
import json
versions = json.load(open("versions.json"))          # from list_game_versions
by_type = {}
for v in versions:
    by_type.setdefault(v["gameVersionTypeID"], []).append(v)

mc      = next(v["id"] for v in by_type[1]     if v["name"] == "1.18.2")
loader  = next(v["id"] for v in by_type[68441] if v["name"] == "Forge")
java    = next(v["id"] for v in by_type[2]     if v["name"] == "Java 17")
env     = next(v["id"] for v in by_type[75208] if v["name"] == "Server")
```

## What the 400 errors mean

- `errorCode 1009 — Invalid game version ID: N belongs to an invalid dependency.`
  The ID is a real entry but from the wrong group (classically the duplicate MC
  name). Re-resolve from the correct `gameVersionTypeID`.
- `errorCode 1021 — You must select at least one version from the environment
  group of versions.` The client/server tag is missing entirely. Add the
  environment ID; do not remove the other tags while doing so.

## Always dry-run first, then execute the identical packet

`upload_files` defaults to `dry_run: true`. Run it, read the echoed metadata, and
only then flip `dry_run` to `false` **without changing any other field**.

This is not ceremony: each 400 above was caught by a dry run, and a real upload
is an external effect that a validation error can still partially apply. The
dry-run echo also confirms the packet is what you intended — the changelog
string, the display name, `isMarkedForManualRelease`, and `releaseType`.

Cross-check the dry-run's `sha256` and `size_bytes` against the local artifact
before executing. A mismatch means the wrong file path is in the packet.

## Manual release

`manual_release: true` puts the file in the moderation queue instead of publishing
immediately. After a manual-release upload, the public Files page will legitimately
show **no results** and the file is not yet publicly verifiable — say so rather
than reporting the release as live.

## Read-back limits on an upload-scoped token

An upload-scoped CurseForge token typically **cannot read back** the file record:

- `GET /api/projects/<id>/files` → `403 errorCode 5100 — You do not have permission
  to access this method.`
- `GET /api/projects/<id>/files/<fileId>` on the same host → `404` (HTML error page).
- `api.curseforge.com` (the Eternity API) → `403` with a different key entirely.

Treat a 403/404 on read-back as **"this token is not authorized to read"**, not as
"the upload failed". The upload response's file `id` is the durable handle to quote.

## Telling "queued for moderation" apart from "upload failed"

Files are held from public view until review clears, whether or not
`manual_release` was set, so an upload can be fully accepted and still absent from
every public listing. Distinguish the two states with anonymous reads on the public
site API:

| Observation | Meaning |
|---|---|
| `GET /api/v1/mods/<project>/files/<fileId>` → **200**, body `{"data":null}` | record exists, not published yet |
| same URL → **404** | file id does not exist on this project |
| list `?sort=dateCreated&sortDescending=true` → same `pagination.totalCount` and same newest id as before the upload | nothing new is public yet |
| `api.cfwidget.com/<project>?files=true` → no token for the new version | consistent with "not public"; it is a cache, not the authority |

The correct report in that state: *uploaded and acknowledged, file ids listed,
publication pending review.* Do not re-upload to "fix" a file that is only in the
queue — it creates duplicates the token cannot delete.

## Verify a published file without a token (and without a stale cache)

The public site API answers anonymously and is not CDN-cached the way third-party
widgets are. Use it as the read-back of record after an authorized upload:

```text
GET https://www.curseforge.com/api/v1/mods/<projectId>/files?pageIndex=0&pageSize=10&sort=dateCreated&sortDescending=true
GET https://www.curseforge.com/api/v1/mods/<projectId>/files/<fileId>
```

Send a browser `User-Agent` and `Accept: application/json`; the response carries
`id`, `displayName`, `gameVersions`, and `releaseType` (`1` = release, `2` = beta,
`3` = alpha). Assert the file id you were given, its display name, and its version
list — that is publication evidence, unlike the upload acknowledgement.

**Do not use `api.cfwidget.com` as the freshness check.** Its cache can lag many
minutes past a successful upload, so a missing entry there means "widget cache is
cold", not "the upload failed". CFWidget remains fine for project-id → slug → file
*identity* lookups (the mapping does not change), not for confirming a new file.
