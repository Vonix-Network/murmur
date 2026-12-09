# Public Vonix API surfaces for version/status grounding

Read-only, unauthenticated endpoints worth knowing when an announcement, wiki page, or report
must state what is actually deployed. All are safe to call with a plain `urllib` request plus a
`User-Agent`; none of them take or return credentials.

## `GET https://vonix.network/api/servers`

One JSON object per Minecraft server. Observed shape:

```json
{
  "name": "Integrated Boogaloo", "slug": "boogaloo",
  "address": "boogaloo.vonix.network:25589",
  "display_address": "boogaloo.vonix.network",
  "version": "v1.1.8", "world": "WORLD 1 / 5",
  "players": {"online": 0, "max": 10},
  "tags": ["JAVA", "V1.1.8"],
  "art": "/art/boogaloo.png", "icon": "https://media.forgecdn.net/...",
  "curseforge": "https://www.curseforge.com/minecraft/modpacks/integrated-boogaloo",
  "credit": "A modpack by Craisin", "live_version": "1.21.1",
  "motd": "Integrated Boogaloo - Unleash Antarchy",
  "live": true, "outdated": false
}
```

Read it as the deployed-state oracle for a server card or a release announcement:

- `version` is the pack version the site is publishing for that server;
- `live: true` + `outdated: false` means the row matches what the operator last published;
- `curseforge` gives the canonical listing URL, so you never guess a project slug;
- `background` is the **resolved** image the picker paints full-bleed: curated `art` when
  the server has one, otherwise the operator's `hero_url` routed through the same-origin
  `/api/hero?url=…` proxy. It is `null` when neither exists. Read `background`, not `art`,
  when asking "what image shows on the card" — and remember `hero` is the raw stored value,
  which may be an off-origin URL the browser is **not** allowed to load directly.

The site's CSP is `img-src 'self' data:`, so an external `icon` or `hero` URL is inert in the
browser even though the URL itself returns 200 to `curl`. Any external image has to be
re-served same-origin; a direct external image in a page is always a rendering bug, never a
styling issue. The proxy allowlists hosts and follows no redirects, so a new CDN host is a
code change, not a config change.

This is the same registry the website renders. Treat it as the live listing source for server
cards, agent tools, and Discord publishers; do not silently substitute a Venary/Postgres
projection when the website and that projection disagree. A status ping can enrich the row with
reachability and live counts, but it does not replace the registry's published address, port,
pack version, or server set.

When changing an agent, MCP, or API consumer, invoke the exact named user-facing route after
checking this endpoint. A successful registry fetch proves only the source endpoint; it does not
prove that a tool stopped falling through to another backend.

Sibling paths that do **not** exist (404): `/api/mc/servers`, `/api/public/servers`, and the same
paths on `velt.vonix.network`. Probe before inventing a route; `vonix.network` is where the public
server JSON lives.

**The legacy API is still live on `api.vonix.network`** (proxied straight to the old Node app),
and answers a *different* shape for the same servers — 16 flat fields including
`description`, `modpack_name`, `image_sources`, `user_linked`, which the Rust `/api/servers`
does not carry. Both are real and both are public. When asked whether a capability exists,
check both hostnames before answering: "absent from `vonix.network`" is not the same claim as
"removed from the platform."

## What a status ping can and cannot tell you

A Minecraft status ping (`§1` handshake, protocol 764+) against a NeoForge server returns only
`favicon`, `enforcesSecureChat`, `isModded`, `description`, `players`, `version`. There is no
`forgeData`/`neoforgeData`/`modinfo` block: the mod list is negotiated later in the modded
handshake, not in the status JSON.

So the ping proves **reachability, MOTD, player count, and the MC version** — never the pack
version. Do not infer a pack release from it, and do not report a `JSONDecodeError` as "server
down": the status payload on a modded server can carry a leading non-JSON byte before the `{`,
so locate the first `{` and parse from there.

## CurseForge release confirmation

`api.curseforge.com/v1/*` answers `403` with the bare key alone from this host. Confirm a pack
release instead from the public file page: `GET /minecraft/modpacks/<slug>/files/all` lists
recent files, and the aggregate sites publish the current `softwareVersion` plus a direct
`downloadUrl` containing the CurseForge file id. A version that appears only in third-party
prose but not on the project's own file page is not evidence of a published release.
