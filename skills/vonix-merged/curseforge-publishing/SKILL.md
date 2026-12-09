---
name: curseforge-publishing
description: Use when publishing or moderating CurseForge projects.
license: MIT
author: Oro / Vonix
version: 2.0.0
category: vonix
---

<!-- provenance: hermes-oro:vonix/curseforge-publishing sha256:6cf928b07f871ddd; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# CurseForge publishing router

## When to Use

Use for CurseForge project/file uploads, moderation replies, derivative-work provenance, license review, release packaging, or owner-gated publication preparation.

Use for CurseForge project/file/modpack uploads, changelogs, project creation, fork planning, moderation questions, or author-account operations. This skill can prepare a candidate; it never authorizes the external upload.

## Hard rules

- **CurseForge is the only release channel — never publish on Modrinth.** Owner standing rule. That covers mods, resource packs, and modpacks: no Modrinth project pages, no Modrinth file uploads, no Modrinth-referenced manifests as a release artifact. The `.mrpack` format may still be used as a *local/internal test* container (Prism/Modrinth App import), but it is never the published pack. The release pack artifact is the CurseForge modpack ZIP, and **every** `manifest.json` entry must carry a CurseForge `projectID`/`fileID` — an entry with `"source": "modrinth"` (or a Modrinth project/version pair) is a broken CF pack that degrades or fails on a real CurseForge install, regardless of whether the zip opens.
- **Export through the CurseForge App; audit without modifying its manifest.** Check the current [moderation policies](https://support.curseforge.com/support/solutions/articles/9000197279-moderation-policies) and [export instructions](https://support.curseforge.com/support/solutions/articles/9000198500-exporting-a-modpack-for-curseforge-project-submission) before packaging. Keep a development dependency lock separately, select the approved files in the App, then export. If the export fails validation, correct the profile/source content and re-export; do not hand-generate or patch the submission manifest.
- **Gate the manifest per entry, not by source counts.** Require real CurseForge `projectID`/`fileID` pairs, approved existing files with matching Minecraft/loader tags, complete dependencies, and no first-party JARs in `overrides/mods/`. The standard manifest does not require a custom `source` field. Reject off-platform entries rather than accepting a successful aggregate count. Check ZIP integrity and root layout, then prove a clean App install. Submit the matching server pack as an Additional File of its main pack file.
- **Bundled jars and third-party downloads earn nothing.** Rewards points are allocated on project popularity through the CurseForge client and website; direct/`overrides/` jars and off-platform downloads are excluded. First-party mods belong in the manifest as approved files of their genuine projects; obtain those project/file identities before the final App export. A local development runtime may contain test JARs, but it is not a public CurseForge pack and must be labeled accordingly. Do not invent placeholder IDs or split one JAR into stub projects: each proposed module must work outside the pack with its declared dependencies, provide meaningful functionality, and pass its own artifact/runtime checks.
- **Split first-party pack content only along SYSTEM boundaries, never along content slices.** The test for a separate project is whether it implements a mechanism that stands alone and works in an unrelated pack — a registry/species arbitration layer, a gear set with its own materials and progression, a boss that can be summoned anywhere. "Structure pack", "extra loot", and "compat patch for mod X" fail that test when they exist only to serve this one pack; they are pack content wearing a mod's name, which is exactly the pattern the Fair Play rules read as gaming the system. Quests, recipes, loot edits and balance stay in-pack as datapack/KubeScript/config.
- **Do not justify a multi-project split with rewards economics.** Points come from a monthly popularity pool at a fixed per-point rate with no published download-to-points conversion, and each project carries its own popularity threshold — so a portfolio of small projects can each sit beneath threshold and earn nothing while one flagship clears it, at several times the maintenance cost. The defensible case for splitting is separate update cadence, reuse outside this pack, smaller per-download payloads, and a narrower blast radius per bug. If rewards are the stated reason, the plan is wrong.
- **Brand-derived companion projects change the IP posture, so keep the naming descriptive.** A single fan pack reproducing a franchise is the tolerated shape; a *portfolio* of separately monetised projects carrying the franchise's species and place names is a materially larger exposure. Companion projects get generic titles that describe the mechanic, with no franchise species names, place names, art or logos — franchise naming stays inside the pack itself.
- **Owner standing rule: only build what is safe to publish.** Every asset in a candidate pack must be publishable as-is. A palette-shifted, recoloured, traced, or otherwise derived version of another author's texture/model/sound is a derivative work and is NOT publishable, even when the hosting platform tolerates it. Author art from scratch or omit the asset; never plan a "local-only" variant that a later step might ship. Third-party mod jars stay referenced by project/file id and are never redistributed. Applies to modpack variants, quest-book art, icons, banners, loading screens, and showcase imagery.
- No re-upload or fork publication without explicit written permission where required, license/provenance review, original-author credit, meaningful functional changes, and a truthful difference description. No-license content is ARR by default.
- **Resolve every upstream variant before editing provenance or licence copy.** Live CurseForge slugs, project IDs, owners, displayed licences, source links, and the candidate's actual dependency coordinates are separate facts. Similar port names may identify distinct projects; compare the exact mod JAR metadata and build dependency with every target you claim. See `references/multi-upstream-compatibility.md`.
- **Do not change the patch's licence merely to mirror an upstream licence.** The moderation open-source test, upstream attribution, and the patch's own licence are separate gates. If the candidate ships no upstream code/assets, keep its own licence and state each upstream licence separately; a multi-target patch may legitimately support upstreams with different open-source licences.
- **For multiple upstream ports, parameterize and gate each target independently.** Pin one exact artifact per target, compile against one target at a time, and run the exact packaged JAR in an isolated client/server directory for each. A shared package name, matching version, or one green build does not prove cross-port compatibility.
- **Make moderation-ticket replies paste-ready and short when the owner asks for a short entry.** Use only the rejection branch, verified upstream licence/link facts, the concrete difference, and one clarification request; keep technical derivations in repository docs and the full project description.
- Do not use copyrighted imagery/music/assets without rights. Disclose AI-generated showcase imagery as required. Keep files hosted through the platform; do not substitute external downloads.
- Pin Minecraft/loader/version/dependencies, artifact hash, **project id**, file identity, changelog, license, and scan result. Reject incomplete, fake-update, reward-farming, or category-mismatched submissions.
- **The project description is a blurb, not a manual.** Owner standing preference: a CurseForge
  description is short and describes the mod — a one-paragraph what-it-does, a scannable bullet list,
  a requirements line, a three-step install, and a pointer to the repo. Target roughly 1,200–2,500
  characters. A document-length description (install walkthrough + full config reference + troubleshooting
  + FAQ) is rejected as wrong even when every fact in it is correct. Put that depth in the repo
  (`docs/GUIDE.md`, linked from the description) and keep the CF page concise. Structure that has been
  accepted: `# <Name> - <what it is>`, an intro paragraph, `## What it does` bullets, `## Install`,
  optional config sample, `## Requirements`, `## Notes`, `## Support`.
- **Measure the description before shipping it; a count is the gate, not an impression.** Run
  `wc -m` on the file and state the number. A root-cause or technical derivation is repo material
  even when the page's credibility rests on it — put the derivation in `docs/ROOT-CAUSE.md` and keep
  one sentence plus a link on the page. The failure mode is not padding but *justification*: a fix page
  drifts long because every claim feels like it needs its evidence, which pushes a crash writeup onto a
  page whose reader wants to know whether to install it. Keep the stack trace, the one-line cause, and
  the "what it is not" list; move the enumeration that proves the cause.
- **Verify a description's config sample against the real spec before shipping it.** Diff every key in
  the sample block against the code's own config definitions (`grep -o 'define(spec, "[a-z0-9_.]*"'` and
  set-compare) and report the count. Prose drifts from defaults faster than code does, and a published
  page with a key that no longer exists is worse than no page.
- **Query the live project's own title before setting the artifact's display name.** The owner may
already have created the project, and its title is not negotiable once it exists — the jar, the repo
README, the changelog header and the project page must all agree with it. Propose a name, then verify:
`GET https://api.cfwidget.com/<project_id>` returns `title` without a key or a Cloudflare fight. A
recommended name that differs from the live title means a rebuild and a re-upload, so resolve the title
*first* and align the artifact to it rather than arguing the recommendation afterwards. Report the
discovered title plainly when it overrides an earlier suggestion; do not quietly rebrand the project.
- **Resolve the target project id from the project itself, not from memory, a ticket, or a chat aside.** A stale project id is a silent failure mode: the upload succeeds, the file lands on the wrong project, and every step after it — changelog, version tags, manual-release flag — is applied to the wrong mod. The correct id is the one whose project page slug matches the artifact you are uploading. Confirm before the first dry run; a whole mod can be mis-published to a sibling project in one turn otherwise.
- **Reconcile the artifact's own metadata against the target project before uploading.** Run `scripts/inspect_jar.py <jar>` (it already reads all four manifest shapes — `META-INF/mods.toml`, `META-INF/neoforge.mods.toml`, `fabric.mod.json`, `quilt.mod.json` — plus loader, sha256 and size). Do not hand-roll a `zipfile` reader that assumes `mods.toml`: Fabric lanes raise `KeyError: 'There is no item named META-INF/mods.toml'` and NeoForge 26.x uses `neoforge.mods.toml`. Check `mod_id` and version match the project you are about to write to; that is the last cheap chance to stop.
- **Stage artifacts under the project's own filename convention, not the build's.** CI names lanes one way (`<mod>-<mc>-<loader>-<ver>.jar`) while the CurseForge project's existing files use another (`<mod>-<loader>-mc<mc>-<ver>.jar`), and the MCP validates the CurseForge shape. Rename while staging into the allowlisted upload root, then re-run the sha256/size check on the renamed copy so the packet points at verified bytes.
- **Some tokens can upload but cannot delete.** If a bad file lands, the removal is an owner action in the author dashboard, not an API call. Say which file id and which project need action, and do not imply you can retract it. Also surface the correct project id, so the owner is not left guessing which of several same-author projects is intended.
- **Resolve project creation from the live approved tooling, not assumptions about upload support.** An upload tool requiring an existing `project_id` does not prove it can create a project. If no approved creation route is available, prepare an owner dashboard packet with name, slug, summary, category, license, 400×400 avatar and description, then resume uploads once the exact project identity is returned and verified. Continue independent build, verification and copy work while that owner step is pending; do not infer another platform's capabilities from CurseForge's tooling.
- **Name a compat/fix project after the mod that is broken, not the one that broke it.** The broken mod is the one whose code calls a removed/renamed symbol; the other side merely refactored. Put the counterpart's name **and** the exact exception string (e.g. `NoClassDefFoundError: <removed class>`) in the summary/description instead of the title — that is what makes the project findable by people searching the crash — and include an explicit "not affiliated with the <mod> authors" line. State the licence of the upstream project in the description even when the artifact contains none of its code.
- **Collect the upload credential through the owner write-only path.** Have the owner create an Author token at `https://www.curseforge.com/account/api-tokens` (fall back to `https://authors.curseforge.com/` if redirected), then store it with `/hermes-env CURSEFORGE_API_TOKEN <token>` or another approved secret manager. Never ask the owner to paste a token into chat, inspect or echo its value, commit it, or place it in `config.yaml`; verify only set/unset state. This is the site/Author token for `X-Api-Token`, not the separate Core API key from `console.curseforge.com`.
- Use the approved CurseForge MCP/tool route by default; do not expose tokens. Use dry-run/preview only when the exact packet has not already passed deterministic local checks or when the route requires it; otherwise an explicitly owner-authorized upload may proceed directly. Preserve remote read-back after every effect.
- **A configured MCP entry is not an available MCP.** The `mcp_servers` block can point at a command path that does not exist on this host (a `/home/<other-user>/mcp-source/...` path surviving a migration), in which case the server never starts and **no tools appear in the session at all**. Check for the tool before promising an upload route. When it is absent: name the blocker, get the owner's explicit authorization for a direct upload, then use the documented multipart route — do not silently substitute a hand-rolled request. Route mechanics and the content-type trap: `references/upload-file-metadata.md` § direct multipart route.
- **Do not send a synthetic probe for an operation with a recorded procedure.** A degenerate payload to "test" whether a route is live proves only that the validator ran, and it costs a round trip plus an owner asking why a known procedure is being re-derived. Read the recorded procedure and execute the first real file — its response is more informative than any probe, and on a batch the first file is the probe.
- Verify the remote project/file/changelog/audit result after any authorized effect; HTTP success is not publication acceptance.

## Mapping a modpack's jars to CurseForge ids without an API key

When resolving a development dependency lock without an official API key, try the public **`api.cfwidget.com` keyless mirror**. It can supply exact CurseForge project/file metadata, but its availability, coverage and freshness must be checked. A mirror record is a catalog candidate, not proof of current approval, complete dependencies, licensing, downloaded-byte identity or compatibility. Keep unresolved entries explicit; a failed lookup does not establish that a mod or version is absent.

- **Project by slug:** `https://api.cfwidget.com/minecraft/mc-mods/<slug>?files=true` returns
  `{id, title, files:[{id, name, display, version, versions:[...]}]}` — the project id and every file's
  real filename and file id. `?files=true` is required; without it the files array is absent.
- **Match the FILE, never the mod name.** Compare `files[].name` to the jar basename exactly, then
  normalized, then token-overlap restricted to files whose `versions` contains both `1.21.1` and
  `NeoForge`. Name matching is what breaks on NeoForge ports published under different projects than their
  Fabric originals.
- **Slug source:** the `.mrpack` index does **not** carry a `modrinthProject` field — extract it from
  `downloads[0]` with `cdn\.modrinth\.com/data/([^/]+)/versions/`, then `GET https://api.modrinth.com/v2/project/<id>`
  and take `.slug`. CurseForge slugs usually equal the Modrinth slug.
- **Coverage is partial.** Measured on a 70-mod 1.21.1 NeoForge pack: **53 resolved** (49 exact filename,
  2 token, 2 by confirmed slug override). Missing entirely: Architectury, Balm, FerriteCore, Moonlight,
  Sophisticated Core, the YUNG's suite, Falling Leaves, FTB Library. Degraded (project present, files
  incomplete): Better Combat lists 1 file, Noisium only archived with 0 files. Do not promise a full map
  from cfwidget alone.
- **There is no search endpoint.** `https://api.cfwidget.com/?search=<term>` returns a JS-driven page whose
  links are unrelated; it is not a project search. Slugs must come from the Modrinth slug or the owner.
- **Verified-good anchors** (useful to sanity-check a mapper): `dragons-of-berk` → 968560, file 9047295 for
  `dragonsofberk-1.21.1-1.1.4.jar`; `directors-camera` → 1679326; `waystones` → 245755, file 8969751 for
  `waystones-neoforge-1.21.1-21.1.46.jar`; `ftb-quests` → 289412 and `ftb-teams` → 404468.
- **Pivot from challenged HTML to structured catalog evidence.** If a CurseForge page returns an interstitial, use an approved metadata route or a legitimate App/browser file listing rather than repeating the same fetch. CFWidget can provide candidate file identities; it is not a universal browser replacement. Preserve source/freshness limits, and do not turn a fetch failure into a claim about version support.

Working implementation from this repo family: `tools/cf_resolve_cfwidget.py` (resolver + on-disk cache) and
`tools/cf_resolve_overrides.py` (confirmed-slug pass), emitting `data/cf_map.json` and
`data/cf_unresolved.json`.

## Hytale projects (game slug `hytale`)

Full detail: `references/hytale-upload-route.md`. The load-bearing facts:

- **The ordinary site token uploads to Hytale.** An official API key is *not* required — do not escalate
  for one before the label has actually been tried.
- **The game-version label is `Early Access`** (single value). Pass
  `game_version_names: ["Early Access"]`. Confirmed on live project `1432193`. Any build number
  (`0.7.4`, `0.7`, `1.0`) fails `1020 No valid game version recieved` (their spelling).
- **`1020` means the label is wrong, never the credential.** `1002 Invalid type. Expected Integer but got
  String. Path 'gameVersions[0]'` is the other trap: the legacy route wants `gameVersionNames`, the v1
  route wants `gameVersions` as names, and sending both keys in one packet fails. `_metadata(item, v1=…)`
  emits one shape only; decide the route before building the packet.
- **No Hytale version catalog is reachable with the site token** — `hytale.curseforge.com/api/game/versions`
  is a 404, the Minecraft subdomain returns MC only, `www.curseforge.com/api/game/versions` is another
  game. To read a label, run the **extractor** against any live Hytale project's `/files` page: curl and
  headless Chrome get `403`/`_cf-lb_`, `web_extract` prints the "Game Versions" block.
- **Read-back is anonymous but needs a browser UA**: `api/v1/mods/<id>/files` → `{"data":[]}` and
  `api/v1/mods/<id>/files/<fileId>` → `{"data":null}` mean *uploaded, moderation pending*; the record
  answering 200-with-null rather than 404 is the tell. Report the file id as acknowledged, never as
  published, and never re-upload.
- **Hytale game id `70216`** (Minecraft `432`) per third-party docs; unverified without an official key.
- **The MCP is already game-aware**: `PROJECT_GAMES` maps project → game, `api.py` carries optional v1
  methods, `list_game_versions` takes `game`/`game_id`/`slug`. Kill stale MCP processes before retesting.

## Upload mechanics

- **A jar that compiles is not a jar that boots — never publish on build evidence alone.** Loader artifacts fail at class-load time in ways no source gate can see: a mixin that cannot bind its `@Shadow` compiles, packages, and passes the whole suite, then aborts server start. Publish only after one disposable-server boot of the exact packaged JAR on the matching loader and Java lane. Publishing first and finding out on the owner's live server is the worst ordering available — it costs a crash with players on and turns a code defect into a trust defect.
- **A fix confined to one loader cell is a hotfix, not a version bump.** Before renumbering published artifacts, enumerate which cells actually contain the defect (`find . -name '<Changed>.java' -not -path '*/build/*'`, and the same over `*.mixins.json`). One cell → republish the same version with that cell replaced. Several cells sharing a duplicated implementation → a new patch version. Also confirm the version number you were given exists in the changelog before adopting it; renumbering an already-published release is not reversible for anyone who downloaded it.
- **Duplicated per-cell code means one fix is never one edit.** Container/world-mutation implementations are copy-pasted across every loader cell, and newer cells rename the same API (`isSameItemSameTags` → `isSameItemSameComponents` after MC 1.20.5). Patch every cell, then build every cell — a single-cell patch compiles green and ships a bug to twelve lanes. A boundary test that asserts the construct exists in each cell is the cheap way to keep that honest.
- **Two different CurseForge credentials exist and they are not interchangeable.** The profile `.env`
  `CURSEFORGE_API_TOKEN` is a **site token**: it authenticates against `https://minecraft.curseforge.com`
  with the header `X-Api-Token` and only permits `/api/game/versions` plus `/api/projects/<id>/upload-file`
  for allowlisted projects. It returns `403 Forbidden: API Key missing or invalid` against
  `https://api.curseforge.com/v1/*` (the official API), `403 errorCode 5100 You do not have permission to
  access this method` for `/api/projects/<id>/files`, and `404` for anything not on its allowlist. Mapping a
  modpack's jars to CurseForge `projectID`/`fileID` (mod search + file lists) therefore needs a **separate
  official API key** created at `console.curseforge.com` → API Keys. Verify the credential's scope with one
  probe each (`/v1/games` and `/api/game/versions`) before building a resolver on it.
- **Keep HTML access and artifact availability separate.** When site search or file pages are challenged, preserve exact known slugs/IDs and continue through the structured-resolution procedure above. Use an approved authenticated App/browser route when required; do not promise that any one fetch method or mirror will always succeed.
- **Try api.cfwidget.com for keyless project/file resolution; verify its response rather than assuming availability** —
  `https://api.cfwidget.com/minecraft/mc-mods/<slug>?files=true` returns `id`, `title`, and every file as
  `{id, name, display, version, versions[]}`. That is the pair a manifest needs, and it is what a
  CurseForge-only pack mapping should try first. Get each mod's slug from its Modrinth project id
  (`https://api.modrinth.com/v2/project/<id>` → `slug`) — Modrinth's slug usually equals the CurseForge one.
  Match on **filename**, then normalized filename, then same-1.21.1-NeoForge + name overlap; never on mod name
  alone, because loader ports live under different projects than their Fabric originals. Cache each project
  JSON on disk. Coverage is **partial**: expect no entry for some very common mods (Architectury, Balm,
  FerriteCore, Moonlight, Sophisticated Core, the YUNG's suite, FTB Library) and truncated file lists on
  others (a project showing a single file), so treat a miss as "mirror gap", report the exact unresolved
  list, and finish those with an official API key or hand-supplied slugs. `scripts/cf_resolve_cfwidget.py`
  is the ready runner.
- **Deliver the CurseForge ZIP to the owner, never the `.mrpack`.** Handing an `.mrpack` for a CurseForge
  release gets the response "why are you giving me mrpack" — it is a Prism/Modrinth-App container and our
  channel is CurseForge. Ship `dist/curseforge/<pack>-<version>-curseforge.zip`, say plainly whether its
  manifest is CF-resolvable yet, and keep the `.mrpack` for local import only.

- **Known Vonix project ids** (confirm each with `https://api.cfwidget.com/<id>` → `id` + `title`):
  VonixGuardian `1672865`, Vonix Server Utilities `1672734`, Viscord (Minecraft lane) `1388192`,
  **Viscord (Hytale lane) `1760229` — game `hytale`, slug `hytale/mods/viscord`**,
  Threaded Horizons `1586849`, Isle of Berk performance patches `1653362`.
- **`game_version_ids` can be rejected for a project that accepts the same IDs elsewhere.** Error
  `1009 "Invalid game version ID: <id> belongs to an invalid dependency"` means the ID is real but not
  valid for *this* project's version set — not that the ID is wrong in general. Verify the project id
  first (CFWidget `https://api.cfwidget.com/<project_id>` returns `id` + `title` without a key or
  Cloudflare fight), then switch that file to `game_version_names`
  (`["1.18.2","Fabric","Java 17","Server"]`) and let the server resolve them; a name-resolved upload
  succeeded on the first try where every ID combination had failed. Do not burn more ID guesses.
- **A stale MCP process keeps an old validator.** A guard edited in `server.py` does not apply until the
  server process restarts; the symptom is the *old* error text after the fix. Killing the
  `python.exe .../curseforge-mcp/server.py` process is enough — Hermes respawns it on the next call
  (verified: guard change took effect immediately after the kill). Several stale copies can be alive at
  once, so list them by command line and kill every PID, not just the newest.
- **A new MC/loader cell fails the filename guard before it ever reaches the API.** The MCP validates each
  project's jars against a per-project regex in `server.py`; a cell the regex has never seen
  (`...-fabric-26.1.2-...` when it only allowed `neoforge-26.1.2`) is rejected locally. Widen the pattern,
  test it with known-answer cases (accept every supported cell, reject a wrong MC and a non-jar extension)
  by exec'ing the `re.compile(...)` block out of the source, then restart the MCP processes.
- **Verify the published file through the public site API, not a widget.** After an authorized upload,
  `https://www.curseforge.com/api/v1/mods/<project>/files?sort=dateCreated&sortDescending=true` returns the
  new record (`displayName`, `gameVersions`, `releaseType`) without a token and without the cache lag that
  makes `api.cfwidget.com` show stale results for minutes after a successful upload.

- **Two different 403 bodies mean two different things; read the message, not the status.**
  `{"errorCode":403,"errorMessage":"Invalid API token provided."}` on `/api/game/versions` is a bad or
  stale site token — authentication itself failed, so no upload route, tag shape or retry can help. Stop
  and have the owner replace it; do not burn attempts on other endpoints. `403 errorCode 5100 You do not
  have permission to access this method` is a *valid* token hitting a method outside its scope (the
  site token cannot list project files) — switch to the read-back route instead of touching the
  credential. Probe `/api/game/versions` once as the credential gate: `http=200` with a ~700 KB body
  proves the token before any upload is built.
- **Resolve game-version IDs from the live version list; never select by name.** The
  list contains duplicate names across different `gameVersionTypeID`s, and a
  name-only match can return an ID the API rejects as an invalid dependency. When a project
  rejects *every* ID set (see the `1009` bullet above), fall back to `game_version_names` and
  let the server resolve them. The
  upload needs game version + loader + Java + **environment (Client/Server)**;
  the environment group has no default and is the one most often omitted.
- **The game-version catalog is ~1 MB and will spill to a file; parse it, never re-request it.**
  Build the ID map for the exact versions/loaders in the packet from that saved JSON with code, and
  never paste the catalog into a reply or a brief. Re-requesting the same catalog each turn is pure waste.
- **The upload route belongs to the profile that owns the MCP config, not to the build host.** Check
  the active profile's `mcp_servers` entry (command/args/env, allowed project ids, allowed upload roots,
  audit path) to learn where the token lives and which local paths are stageable. Artifacts built on a
  remote build box must be copied to that host's allowlisted staging root first; `*` allowlists still
  deserve an explicit staging directory so a wrong path is visible before a real write.
- **Dry-run, then execute the byte-identical packet.** Read the echoed metadata and
  cross-check its `sha256`/`size_bytes` against the local artifact before flipping
  `dry_run` to `false`. A real upload is an external effect; the dry run is where
  validation errors are cheap.
- **A batch is ordered and aborts on the first rejection.** `upload_files` is sequential: when file 1 is rejected (bad version ID, guard, size) nothing before or after it is uploaded, so a failing batch is a free probe — but do not burn a 13-file matrix on an unproven metadata route. Upload **one** file live first to prove the route and the tag shape, then send the rest. `MAX_BATCH` is 12, so a 13-cell matrix is two calls (e.g. 9 + 4) and the first call's success is not evidence for the second's cells.
- **`manual_release: true` means the file is in moderation, not published.** The
  public Files page legitimately shows no results until review clears, and an
  upload-scoped token usually cannot read the file record back (403/404). Report it
  as *acknowledged, not yet publicly verified* — do not call it live, and do not
  read a read-back 403 as an upload failure.
- **`manual_release: false` does not guarantee immediate publication either.** A project under review holds new files regardless of the flag. Three anonymous signals separate "uploaded, waiting on moderation" from "upload failed": the file-record endpoint answers **HTTP 200 with `{"data":null}`** (rather than 404), the public list's `totalCount` and newest-file id are unchanged, and `api.cfwidget.com/<project>?files=true` contains no token for the new version. Report the file ids as acknowledgement and say publication is pending review; do not retry the upload, which produces duplicate files.

See `references/upload-file-metadata.md` for the version-ID grouping table, the
keep-both duplicate-name trap, the exact meaning of the 400 error codes, the
read-back limits, and the project-id resolution check that must run before the
first dry run.

For a compatibility/fix release that other pack authors need to act on, start from
`templates/downstream-compat-notice.md` — a blameless forwardable brief (affected
pair, symptom, cause, ranked workarounds, trigger precondition) rather than an
internal incident writeup.

## Route

Load the existing detailed references and tooling only for the selected legal, file-matrix, moderation, or MCP branch. Pair with `forge-mod-maintenance-fork` for source/fork work and `github-pr-workflow` for repository provenance.

## Preserved Oro rules

These rules come from the Oro version of this skill and are not in the
upstream text. Keep them: they encode operator-specific authority and
effect boundaries.

- Pin Minecraft/loader/version/dependencies, artifact hash, project/file identity, changelog, license, and scan result. Reject incomplete, fake-update, reward-farming, or category-mismatched submissions.
