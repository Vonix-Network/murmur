# Direct multipart upload-file route (owner-authorized, no MCP)

Use when the `curseforge` MCP is configured but its command path does not exist on
this host, the owner has explicitly authorized a direct upload, and a site token
(`CURSEFORGE_API_TOKEN`) is present in the active profile env.

This is the legacy site route, not the official Eternity API. It authenticates with
`X-Api-Token` against `https://minecraft.curseforge.com` and permits only
`/api/game/versions` and `/api/projects/<id>/upload-file`.

## The content-type trap that costs the first attempt

The endpoint takes **`multipart/form-data`** with `metadata` as a **form field**. A
JSON body is rejected with a message that looks like a missing field rather than a
wrong content type:

```json
{"errorCode":1001,"errorMessage":"Missing field `metadata`."}
```

That error means "I did not parse a multipart body", not "your metadata is
incomplete". Do not go looking for a missing key — change the encoding.

## Working sender

```python
import json, pathlib, urllib.request, urllib.error, uuid

def upload(jar, versions, changelog, project, token, release_type="release"):
    meta = {"changelog": changelog, "changelogType": "markdown",
            "displayName": jar.stem, "releaseType": release_type,
            "gameVersionNames": versions}
    b = '----cf' + uuid.uuid4().hex
    body = b''.join([
        f'--{b}\r\nContent-Disposition: form-data; name="metadata"\r\n'
        f'Content-Type: application/json\r\n\r\n{json.dumps(meta)}\r\n'.encode(),
        f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="{jar.name}"\r\n'
        f'Content-Type: application/java-archive\r\n\r\n'.encode()
        + jar.read_bytes() + b'\r\n',
        f'--{b}--\r\n'.encode(),
    ])
    req = urllib.request.Request(
        f'https://minecraft.curseforge.com/api/projects/{project}/upload-file',
        data=body, method='POST',
        headers={'X-Api-Token': token,
                 'Content-Type': f'multipart/form-data; boundary={b}'})
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.status, r.read().decode('utf-8', 'replace')
```

Success is `200` with `{"id":<fileId>}`. Quote that file id; it is the durable
handle.

## Use `gameVersionNames`, and copy them from an existing file

The direct route accepts names, so the whole `1009 invalid dependency` ID-resolution
problem disappears. Resolve the tag set from the project's own published files rather
than assembling it by hand — the previous release already passed validation:

```text
GET https://www.curseforge.com/api/v1/mods/<project>/files?pageSize=20&sort=dateCreated&sortDescending=true
```

Read `gameVersions` off a prior file and reuse its shape exactly. It is an unordered
set with no Java tag on this project (`["Forge","1.18.2","Server"]`), and a hand-built
`["1.18.2","Fabric","Java 17","Server"]` may not match what the project allows.

## Sequence for a multi-cell matrix

1. Upload **one** file. Its `200` proves the route, the token scope, and the tag
   shape in a single call.
2. Upload the rest sequentially. Do not parallelise: a rejection mid-batch on an
   unproven route is cheap, but concurrent writes give you no ordering to reason
   about and no clean stop point.
3. **Re-list before announcing.** Files appear incrementally (`pageSize=40`,
   filter on the version token — a partial run looks like a complete one if you only
   count what you sent). Announce only after the count matches the number of cells.

   **A `200` per file is not a published file.** Uploads land asynchronously: a serial
   run of thirteen can show nine in the listing while the sender is still working, and
   a listing taken at that moment is a truthful snapshot of an unfinished batch. Poll
   the listing until `len(filtered) == expected`, and gate the announcement on that
   equality rather than on the sender's own completion or on the last `200`.

   **Distrust your own counting filter.** Filtering the listing on the version token
   (`'2.3.0' in name`) also matches *this* release's partial state and any older file
   whose name happens to share the substring. Compare the full filename set against the
   exact list of cells you built, not a substring count — a substring match on `2.3.0`
   would have counted a `2.3.0-rc1` resident from a previous run.

```text
GET https://www.curseforge.com/api/v1/mods/<project>/files?pageIndex=0&pageSize=40&sort=dateCreated&sortDescending=true
```

## What this route does not give you

- **No delete.** A bad file is an owner dashboard action; report the file id and
  project id and say so explicitly.
- **The public `/files` page 403s to a plain fetch** (Cloudflare). That is not a
  publication failure — the `/api/v1/mods/<id>/files` JSON is the authority.
- **An upload-scoped site token cannot read `/api/projects/<id>/files`** (403
  `errorCode 5100`). Read publication state anonymously through the public site API
  instead, per the moderation-state table in `upload-file-metadata.md`.
