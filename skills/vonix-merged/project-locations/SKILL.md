---
name: project-locations
description: Use when a request names Venix, Venary, Vonix, Tecton, Nyx/VeltSupport, VonixGuardian, Pterodactyl, or a Vonix subdomain—especially for project paths or user/account/allowlist operations.
license: MIT
author: Oro
version: 1.3.0
category: vonix
---

<!-- provenance: hermes-oro:vonix/project-locations sha256:95617010b363c5ec; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Vonix Project Locations

## Purpose

Use this map before broad discovery whenever a request names a Vonix product, service, agent, panel, website, or user/admin operation. It prevents the recurring **Venix/Venary/Vonix** collision and separates source, verification, deployed, and runtime paths.

## Canonical project boundary

For Vonix work, resolve one canonical folder and one GitHub lineage per project before discovery or mutation. Home, Venary, and Social are separate projects; never merge them because they share a domain or API. Load `skill_view(name='vonix-network', file_path='references/canonical-project-boundaries.md')` for the current boundary record.

## Routing sequence

1. Match the product name and aliases below before using search tools.
2. Resolve **role** before path: `source` (authoring), `verify`/`audit` (read-only candidate), `deploy` (`/opt` release/current), or `runtime` (profile/service/data).
3. Inspect the named product's own operator entrypoint first. For a user/account/member request, resolve the product first; never default to Venary's database, Discord OAuth, or guild membership.
4. If two targets remain plausible, ask one focused question before searching unrelated repositories, databases, or services.
5. Read local `AGENTS.md`/`CLAUDE.md` before editing. Inspect env/config structurally; never expose credentials.
6. Use live paths, service definitions, and current source files over session history. A source or verification checkout is not evidence of deployment.
7. After a successful mutation, read back the product's authoritative state. Do not claim a user was added until mutation and read-back both pass.

## Confusable names — read before acting

- **Venix** = isolated Hermes agent/profile; **Venary** = Vonix web platform/backend; **Vonix** = organization/network. They are different targets.
- **Nyx** is the VeltSupport persona; **VeltSupport** is its isolated public-support product. Neither is Venix or Venary.
- **Tecton / Tectonic Agents / tecton-control-plane** are one product family with separate source, verification, release, dashboard, and tenant-runtime paths.
- **panel.vonix.network** is the Discord Panel SaaS; the Pterodactyl panel is a separate Minecraft control plane.
- **"the X mod" is ambiguous when a patch companion ships under a similar name.** Our mod repos are one-per-mod and frequently take their name from the upstream they patch, so "did you build the Curios mod" can mean the upstream library, our companion, a fork, or a pack-side patch. Never answer from the name. Resolve to one of: (a) the **upstream** library (we pin and decompile it; we do not own it), (b) our **companion patch** (own mod id, own repo, never bundles upstream code), (c) a **fork** (drop-in jar swap; separate project), or (d) an installed **pack patch** (lives in the pack repo, not public). Say which one you mean and cite the repo/artifact. Answering the wrong one reads as claiming credit for someone else's mod, or as disowning your own work.
- **Fork and companion are separate projects with separate names, even when they fix the same bug.** When they coexist, keep the split explicit — the companion must be a harmless no-op on top of the fork — and never publish the fork under the companion's name or vice versa.
- **VonixGuardian** is a **paused/active port lane, not merely a verification checkout** — its Hytale port lane is a fresh rebuild from `main` (the old lane was verified LOST 2026-11-05: never pushed, no jar shipped, so decompile recovery is impossible) and the newest work there is usually *uncommitted* — lane docs live in `docs/hytale-rebuild/`. "What did we last change" is answered from tree state and result-doc timestamps, not `git log`. See `hytale-plugin-development` (`skill_view(name='hytale-plugin-development', file_path='references/porting-a-platform-agnostic-core.md')` §7) for the resume procedure.

## Known locations and entrypoints

**SSH alias on the current workstation:** prod SSH is `ssh vps` (`~/.ssh/config` → 162.35.98.134, root). The historical `vonix` alias from the pre-reimage box does not exist on this host — rows below that say `ssh vonix` are legacy phrasing and resolve to `ssh vps` here.

| Product / alias | Role | Canonical location or entrypoint |
|---|---|---|
| Venix Hermes agent | runtime | `/root/.hermes/profiles/venix` |
| Venix user/allowlist operation | operator entrypoint | `/root/.hermes/profiles/venix/config.yaml`; inspect structure and profile plugins before any mutation; do not query Venary DB |
| Venix gateway | service/runtime | `hermes-gateway-venix.service`; working directory is the Venix profile |
| Venix Minecraft lane | runtime | `/root/.hermes/profiles/minecraft`; `hermes-gateway-minecraft.service` |
| Berk modpack lane — BDA lineage | source/authoring (Windows workstation) | `C:\Users\Pargon\dev\berk-skyforge` (git, baseline `510e845`; camera fix + rebuilt quests + all gates PASS, artifacts `dist/berk-age-of-the-skyforge-0.2.0.*`). Base mod = Berks Dragon Academy, CF project 1727217. The original WSL tree is gone; only `G:\My Drive\vonix-storage\wsl-projects-20261014\migrate\projects\berks-dragon-academy-20261013` survived, with empty source dirs (jar + docs only), so the tree was rebuilt from the accepted 0.1.0 `.mrpack` |
| IOB modpack lane — Dragons of Berk | source/authoring (Windows workstation) | `C:\Users\Pargon\dev\berk-dragons-of-berk` (git, `vendor/dragonsofberk-1.21.1-1.1.4.jar` = CF project 968560 file 9047295; MC 1.21.1, NeoForge `[21.1.0,21.2.0)`, 12 species, **All Rights Reserved**). Target product **Vonix: Isle of Berk**; briefs `AUDIT-BRIEF.md` + `BRIEF-2-UI-BUILD.md` (Grok owns UI/feel, Hermes owns gates). DoB ships its own variant system — PNGs at `config/dragonsofberk/skins/<species>/<name>.png`, config grammar `index \| weight \| name`, weight 0-100 = rarity (rarer = more feeds to tame), indices <1000 are mod-owned — so no custom variant loader is needed; our variants must be originally painted, never recolours of ARR art |
| Vonix Particle Trails (mod) | source (GitHub-only) | Private `Vonix-Network/Vonix-Particle-Trails`, default branch **`master`** (not `main`). There is **no authoring checkout** on this workstation or on `ssh vps`; the older `/mnt/vonix-storage/venix-dev/vonix-particle-trails` and `/root/DEV/vonix-particle-trails` paths no longer exist, and `/mnt` carries no vonix mount — an absent path here is expected, not evidence of loss. Read any file at a ref without a clone: `gh api repos/Vonix-Network/Vonix-Particle-Trails/contents/<path>?ref=<ref> --jq .content \| base64 -d`, or `gh api 'repos/.../git/trees/<ref>?recursive=1'` for the shape. Layout is the Common-based mega-repo convention: plain-Java `core/` + four independent Architectury lanes (1.18.2 / 1.19.2 / 1.20.1 / 1.21.1 fabric+forge\|neoforge) + a **26.1.2 NeoForge lane outside the root Gradle graph** (independent ModDevGradle). `.github/workflows/release.yml` builds all **nine** cells on a `v*` tag and asserts an exact jar count. Private GitHub release only — it is **not** on CurseForge, Modrinth, or docs.vonix.network, and no live panel server runs it (verified 2026-11-09), so `release/` jars found anywhere else are stale copies |
| Venix shared learning | source/bridge | `/opt/vonix-shared-learning`; installer `/opt/vonix-shared-learning/scripts/install_into_venix.py` |
| Tecton / Tectonic Agents | source | `/root/DEV/tectonic-agents`; read its `AGENTS.md` first |
| **Zeon** (renamed from Agent Zion) | source/authoring (workstation) | Product name is **Zeon**; "Agent Zion" survives in old trees, the `zion-*` crate names, and `ZION_*` env vars — do not rename crates or env keys to match the brand. Canonical checkout `/home/pargon/DEV/hermes-rust-port`; lane worktrees sibling it under `/home/pargon/DEV/hermes-rust-port-worktrees/`. Release site source = `site/` inside that repo. The canonical tree's `site/` is a **preserved dirty showcase** (title "Agent Zion") served on LAN `:8899` — never reset, stash, or overwrite it; serve a candidate site on its own port instead (a Zeon candidate ran on `:8900`) |
| Zeon Mission Control HUD console (active lane) | source/authoring + runtime (workstation) | Repo `/home/vibegonex/DEV/zeon` (`crates/zeon-server`, ONE embedded `zeon.html` via `include_str!`); user unit `zeon-console.service`; deploy `~/.zeon/deploy-zeon.sh`; runtime data `~/.zeon/` (`settings.conf`, `endpoints.json`, `token.env`); HTTPS LAN `https://192.168.0.103:18443`; exported artifact `/home/vibegonex/Zeon-UI.html`. This is the HUD the owner iterates on in the "ZEON! development" thread — use skill `zeon-console-ops` for build/deploy/verify. It is a DIFFERENT tree from the hermes-rust-port Zeon row above |
| Tecton independent verification | verify | `/root/DEV/tectonic-agents-curation-verify`; never treat as authoring/live source |
| Tecton control plane | deploy/runtime | `/opt/tecton-control-plane`; service `tecton-control-plane.service`; loopback API `127.0.0.1:8088` |
| Tecton dashboard | deploy/runtime | `/opt/tecton-dashboard`; service `tecton-dashboard.service`; loopback `127.0.0.1:3400` |
| Tecton tenant runtime | deploy/runtime | `/opt/tecton`; tenant units `tecton-tenant@<id>.service` |
| Tecton public site | public entrypoint | `tectonicagents.net`; `agents.vonix.network` was observed redirecting there—recheck nginx before any cutover claim |
| Tecton ambiguous release tree | unknown | `/opt/tectonic-agents` exists but its role was not established; do not edit, deploy, or call it live until classified |
| Venary backend | source/runtime | `/var/www/VenaryService`; service `venary.service`; read `AGENTS.md` before unfamiliar-file access |
| Venary admin | deployed source | `/var/www/VenaryService/admin-mui` → `admin.vonix.network`; verify the live nginx root before deployment |
| social.vonix.network | source + runtime/deployed face of the Venary AIO | No separate folder: `venary.service` serves it from `/var/www/VenaryService`; nginx `/etc/nginx/sites-enabled/social.vonix.network.conf` full-proxies `/` and `/socket.io/` to `127.0.0.1:3199`. Social SPA = `public/index.html` + `public/pages/`, `public/js/{core,pages,messenger}`, `public/css/{base,components,themes,pages}`; social API = `server/modules/social/` (+ `friends`, `messages`, `messenger`, `notifications`, `forum`). This live tree carries **no `.git`** — read "Locate the newest source" below before calling it unversioned. **This tree is the newest copy**: verified 2026-10-18 against `Vonix-Network/Venary2` `main` @ `777d6ede`
| Vonix public home | source/deployed | Source `/var/www/VonixNetworkHome-v13-work`; live artifact `dist/`; public `https://vonix.network/`; active vhost `/etc/nginx/sites-enabled/vonix.network`; preserve rollback under `/var/backups/vonix-network/` |
| share.vonix dual-face / orchestration doctrine | source/deployed | Live root `/var/www/vonix-share/admin_share`; vhost `/etc/nginx/sites-available/share.vonix.network`; public `https://share.vonix.network/`; dual-face `https://share.vonix.network/dual-face.html`; rollback `/var/backups/vonix-share/` |
| Nyx / VeltSupport | runtime | `ssh vonix`: service `nyx.service`, deployed working directory `/opt/nyx`; `/opt/veltsupport/wiki` is the legacy-named knowledge corpus, not the service root. Trace the live unit and process before use; the deployed tree is not automatically an authoring checkout. |
| **Vonix WebApp** (new Rust web app — server picker + HUD + messenger) | source/authoring (workstation) | `/home/vibegonex/DEV/vonix-webapp` (Rust workspace, candidate). Feature worktrees are siblings under `/home/vibegonex/DEV/vonix-webapp-worktrees/`; use the named worktree's branch and remote ref as candidate identity, never infer it from the main checkout. Local dev deploy target `http://192.168.0.78:<port>` (LAN-only sandbox, not a public route). Preview vhost `preview.vonix.network` = `/var/www/vonix-preview/current` → `/var/www/vonix-preview/releases/20260825T092726Z-v6-console-carousel-r2-5cd43c2d` — a separate Venary Nexus static preview; do not deploy the WebApp there without the owner EGY review gate. Messenger route `messenger.vonix.network` is a new subdomain to be vhosted, not served by `social.vonix.network`. |
| **Bellavista Pizzeria** (3D game) | source/runtime (workstation) | Canonical source `/home/vibegonex/DEV/bellavista-pizzeria-vonix` (GitHub `Vonix-Network/bellavista-pizzeria-vonix`); feature worktrees sit under `/home/vibegonex/DEV/bellavista-pizzeria-vonix-worktrees/`. Production is the user unit `bellavista.service` (port `3120`, env `/home/vibegonex/srv/bellavista-pizzeria/bellavista.env`, `WorkingDirectory` = `current`, boot command `node --experimental-strip-types server.ts`), release root `/home/vibegonex/srv/bellavista-pizzeria/releases`, shared data `.../shared/data`, public `https://bellavista.vonix.network`. Preview is `bellavista-preview.service` (port `3121`) on its own `preview/current` tree. Deployment records live in `/home/vibegonex/srv/bellavista-pizzeria/deployment-records/`. |
| VonixGuardian | GitHub-only on prod/retired hosts; **local authoring tree on the workstation** | Source = private `Vonix-Network/VonixGuardian`. On the workstation: Hytale port lane `C:/Users/Pargon/DEV/vonixguardian-hytale` (clone of that repo, `:hytale` module, branch `port/hytale-20261022`) and the test servers `C:/Users/Pargon/DEV/hytale-testserver` (5520) / `hytale-testserver-guardian` (5521); server API/deps cache `C:/Users/Pargon/DEV/_hytale-deps` (`Server-0.7.4.jar`, `tools/gradle-9.2.0`). Still **no checkout** on `ssh vonix` or `ssh webserver` (verified 2026-10-18: `/root/DEV` on `webserver` holds no VG tree; the only VG file there is `venix-source-verify/artifacts/vonixguardian-forge-1.18.2-1.3.10.jar`). Read a file at a ref without a clone via `gh api "repos/Vonix-Network/VonixGuardian/contents/<path>?ref=<ref>" --jq .content \| base64 -d`. Version string = root `gradle.properties` `mod_version`; the Hytale port lane publishes no release at all (latest release remains the tag `v2.2.1`), so never infer port progress from the release list — read the lane's `docs/hytale/results/` and `git status`. **2026-11-03 verified: the Hytale port lane is NOT on the current workstation and was never pushed to GitHub** — no hytale branch/commit/tree/PR/fork anywhere in `Vonix-Network/VonixGuardian` (repo is now public, `pushed_at` 2026-10-26); the VPS holds only the `Server-0.7.4.jar` probe cache (`/root/hytale-probe`), no port code. The current box was reimaged (CachyOS `/home/pargon` → Pop!_OS `/home/vibegonex`); the old box's `/home/pargon/vonix-dev-gap` (held `_hytale-deps`, `hytale-testserver`, `hytale-testserver-guardian` as of 2026-10-27) is wiped. Last known surviving copies: `C:/Users/Pargon/DEV/vonixguardian-hytale` on the Windows workstation and possibly the Google Drive `vonix-storage` archive (`wsl-projects-20261014/migrate/projects/`). Treat the port as recoverable only from the Windows box or Drive until verified. Re-checked 2026-11-03 with an authenticated `gh` session: also absent from the private backup repos `vg-local` and `VonixGuardian-vps-backup` (both are Minecraft multi-loader trees; no hytale module anywhere). **2026-11-05 verified LOST**: owner confirmed absent from Google Drive and from Windows (machine reset); not on the current box (`/home/vibegonex`), VPS (checked `/root`, `/srv/transfer`, `/srv/backups`, `/opt`), or GitHub (authenticated full-branch + recursive-tree + settings.gradle sweep). No Hytale jar ever shipped, so decompile recovery (the Viscord path) is impossible. Only recovery path: a **fresh re-port from `VonixGuardian` main** (Minecraft multi-loader core is on GitHub). Do not re-hunt for the old lane; if reopened, treat it as a new port. **Rebuild lane started 2026-11-05**: fresh clone `/home/vibegonex/DEV/vonixguardian-hytale` (main @ `81a4bdb`; `-PbuildProfile=hytale` → `core` + `:hytale` only), lane docs `docs/hytale-rebuild/` (PLAN.md, API-REFERENCE.md, briefs/), deps cache `/home/vibegonex/DEV/vg-hytale-deps/` (Server-0.7.4.jar, tools/gradle-9.2.0). |
| Viscord Hytale plugin (Hytale lane) | source/canonical | Private `Vonix-Network/Viscord-Hytale` (created 2026-10-22, pushed 2026-10-26; tags `v1.0.0`, `v0.5.0`, `v0.4.0`, `v0.3.2`, `v0.3.1`; branch `wip/pre-reset-20261026` = pre-reset uncommitted snapshot, differs from main only by `docs/release-changelog-1.0.0.md`). Authoring clone `/home/vibegonex/DEV/viscord-hytale` (main @ `51c1a7e`). Backup artifact `/home/vibegonex/DEV/viscord-hytale-recovered` (shipped `viscord-hytale-1.0.0.jar` + CFR decompile, verified runtime-identical to `v1.0.0` on 2026-11-03). Older lineage: `Vonix-Network/viscord` `hytale/` dir @ `75996fda090c` (Jan 2026, main `network.vonix.viscord.Viscord`) — a different codebase, not the 1.0.0 lane. Live docs: `docs.vonix.network/hytale/viscord` |
| Integrated Boogaloo (modpack server) | source/authoring (workstation) + runtime (third-party host) | Public `boogaloo.vonix.network:25722` → `163.245.198.190`. Pack 1.1.4 (NeoForge 21.1.264 / MC 1.21.1). Local authoring/staging tree `/home/vibegonex/DEV/integrated-boogaloo` (`server_pack/` full server pack with `config/`+`mods/`, `run_test/` a booted local instance, `downloads/` the 867 MB server zip + 31 MB client zip, `tools/`, `candidate/` Nyx wiki KB). MC panel row `mc_servers` id `5ebf2db3-0457-4f7d-b260-ef07a390340d` in the Venary Postgres (`mc_servers` columns are `address`/`port`, not `host`; connect via `/etc/venary.env` `DB_*` vars). **Not on either Pterodactyl panel** — Oro's TGH + kinetic keys list only Isle of Berk, Linggango, Cobblemon-Journeys, one default-named TGH box, and Tensura, so there is no file/console/power route to this server from Oro; deploy needs an owner-supplied route. Its crash triage uses `minecraft-runtime-bug-investigation` + `references/generated-config-pool-crashes.md`. **Companion patches are public on GitHub** (published 2026-12-03): `Vonix-Network/nsredwoodfix` (Nature's Spirit 2.3.x redwood branch guard; authoring tree `/home/vibegonex/DEV/natures-spirit-redwood-fix`, accepted artifact `nsredwoodfix-1.21.1-1.0.0.jar` sha256 `2d071fff…f8935`) and `Vonix-Network/netherexpnullfix` (Jaden's Nether Expansion 2.4.1 null-possession NBT save guard; authoring tree `/home/vibegonex/DEV/netherexp-null-possession-fix`, accepted artifact `netherexpnullfix-1.21.1-1.0.0.jar` sha256 `ab41e1bc…4be`) — public source, LGPL-3.0; as of publication both jars remain undeployed to the live server and unpublished as release assets |
| Pterodactyl MCP | operator/runtime | `/opt/pterodactyl-mcp`; audit source `/root/DEV/pterodactyl_mcp_server-audit`; use Minecraft/Pterodactyl skill for server effects |
| mods.vonix.network | static, live (retirement candidate) | `root /var/www/mods.vonix.network`, **34 HTML pages**: VonixGuardian 12, Vonix Server Utilities 10, Viscord 10, plus index. Content is install/config/commands/reference — i.e. the **docs** role, not the wiki's. CurseForge project links point at this host, so any retirement must keep 301s (same pattern as `modwiki`). |
| modwiki.vonix.network | retired (redirect only) | Folded into docs.vonix.network 2026-10-24. Vhost `/etc/nginx/sites-enabled/modwiki.vonix.network.conf` is now a symlink to `sites-available` and 301s every route (exact map in `vonix-docs/deploy/modwiki.redirect.conf`). Old build kept at `/var/www/modwiki.vonix.network/.retired-dist-<stamp>` (280K) as rollback; nginx pre-fold conf at `/etc/nginx/sites-available/modwiki.vonix.network.conf.pre-fold-*`. DNS record must stay for the redirects. **Trap:** `sites-enabled` held a real file, not a symlink — editing only `sites-available` changes nothing. |
| wiki.vonix.network | **LIVE — dynamic wiki (cut over 2026-11-27)** | Now serves the Vonix Wiki from the **dynamic runtime**, not the old Venary SPA. Source `~/DEV/vonix-wiki` → deployed `/opt/vonix-wiki-dev`, unit `vonix-wiki-dev.service` (loopback `:4320`, renders `content/**.md` per request — no build step). Vhost `sites-enabled/wiki.vonix.network.conf` proxies to `:4320` (was `:3199`); rollback vhost saved as `wiki.vonix.network.conf.pre-cutover-<stamp>`. `wiki-preview.vonix.network` is **retired** and 301s every route to the public host. Content: `content/**.md` + frontmatter; `server.mjs` serves, `build.mjs` is an optional static exporter only. The pre-cutover state was: `/var/www/VenaryService/public/wiki/` a 72 K SPA whose `/api/wiki/*` calls answered **503 `wiki_not_configured`** (no Wiki.js token) — that shell is gone from the host root but the `/wiki` route and `/api/wiki` module still exist in VenaryService. `/opt/vonix-wiki` does **not** exist. |
| Nyx knowledge store (two copies) | runtime/content | **Postgres** `venary_prod.velt_wiki_articles` — 3,852 rows (3,722 `approved`, 130 `archived`), 38 MB table + **25 MB of indexes**, one tenant `00000000-…-0001`, read by the Rust app at `/api/kb/{index,search,article/<slug>}` (~40 ms index, ~136 ms search). **Markdown corpus** `/opt/veltsupport/wiki` — 6,603 files / 33 MB (`mods/` 3,399, `tensura/` 2,894, `quests/` 191, `guides/` 72, `servers/` 19, `modpacks/` 15). Neither is canonical yet; a wiki must **not** sit in Nyx's read path (see `modern-wiki-architecture` § sharing a knowledge store). Watch for duplicate GIN FTS indexes on that table before adding any |
| docs.vonix.network | source + deployed | Authoring source on the workstation `C:/Users/Pargon/DEV/vonix-docs` (git, `master`) → private repo `Vonix-Network/vonix-docs`. Live root `/var/www/docs.vonix.network/dist`; vhost `/etc/nginx/sites-enabled/docs.vonix.network.conf` (static, wildcard `*.vonix.network` cert, `.md` served as `text/plain` via a scoped location). Build `node build.mjs`; publish `deploy/publish.sh` (tar-over-ssh, no rsync on Windows; timestamped `/var/www/docs.vonix.network/.dist-<stamp>` keeps the rollback). Release facts are generated: `node scripts/sync-mods.mjs` (CurseForge mirror) and `node scripts/sync-mod-docs.mjs` (`gh api` → VSU `docs/COMMANDS.md`). Separate product from `modwiki.vonix.network`. |
| Vonix GitHub inventory (repos, releases, tags, assets) | operator/read-only | **`gh` is now installed and authenticated on the workstation** (2026-11-03, device-flow login as `Vonix-Network`) — use it for private-repo reads and writes. `ssh vonix` still lacks `gh`; the old first box `ssh webserver` (65.75.200.189) is decommissioned and unreachable — do **not** route GitHub work to `webserver`. Without a valid token, `gh` degrades to public-only visibility (private repos vanish from listings, trees, and searches), so an unauthenticated 'not found' is never evidence of absence. Fallback: REST API directly (`curl -H "Authorization: Bearer $GITHUB_TOKEN" https://api.github.com/users/Vonix-Network/repos?per_page=100&type=owner`). `orgs/Vonix-Network/...` returns **404** because `Vonix-Network` is a user account, not an organization. Git remotes are `https://github.com/Vonix-Network/<repo>.git` |
| Vonix source checkout trees (`/root/DEV/...`) | source/verification | `/root/DEV` does **not** exist on the current prod host, so an absent source path there is expected rather than evidence a tree was deleted. The historical `/root/DEV` checkout host (`ssh webserver`) is **decommissioned and unreachable** (verified 2026-10-26), so it can no longer serve as a fallback. Before reporting "no source", read the private repo's files at a ref through the GitHub REST API |

## Vonix web properties with unresolved local paths

Aliases include **VonAI** (`ai.vonix.network`), **Code Academy** (`codeacademy.vonix.network`), **Vonify** (`vonify.vonix.network`), **ZenoPay** (`zeno.vonix.network`), **Tradurai** (`tradurai.vonix.network`), and **Discord Panel** (`panel.vonix.network`). Their local authoring/deployment paths are not currently canonical here; several historical paths were absent at last inspection.

Resolve the live vhost before searching or editing:

```bash
grep -rl '<subdomain>.vonix.network' /etc/nginx/sites-enabled/
# then inspect the matching root=, proxy_pass=, and linked service unit
```

Do not infer `/var/www/<Name>`, `/opt/<Name>`, or a panel deployment from the domain alone. `KrakenCLIAgent` is likewise a historical/GitHub-only pointer until a live checkout is verified.

## Absent at last inspection (2026-08-06)

These are **hints to re-check, not permanent facts**: `/root/DEV/VonixGuardian`, `/root/DEV/Venary`, `/var/www/VenaryAdminMUI`, `/var/www/tradurai`, `/var/www/VonAI`, `/root/DEV/KrakenCLIAgent`, `/opt/discord-panel`, and `/root/vonix-wiki`.

## Locate the newest source for a live property (provenance)

Use when asked where the current/latest source of a live site or app lives, or which copy is newest. Answer from hashes, not from mtimes or folder names.

1. Trace domain → vhost → service → source tree:
   ```bash
   grep -rl '<domain>' /etc/nginx/sites-enabled/          # then read root= / proxy_pass=
   systemctl cat <unit>.service                            # identify runtime WorkingDirectory and served artifact; source identity remains unproven
   ```
2. Check for version control **in the live tree**. If `.git` is absent, history is usually preserved as a bundle, not lost:
   ```bash
   ls /opt/decom-bundles-*/ ; git bundle list-heads <name>.bundle | head
   git clone <name>.bundle /var/tmp/probe && git -C /var/tmp/probe for-each-ref --sort=-committerdate \
     --format='%(committerdate:iso8601) %(objectname:short) %(refname:short)'
   ```
3. Get the remote's newest refs **and their commit dates** on a host that already holds the credentials (the retired first box `ssh webserver`, or wherever `git ls-remote <remote>` returns without prompting). Windows has no `gh` on PATH, so do not plan a local API route:
   ```bash
   git clone -q --bare --filter=blob:none https://github.com/Vonix-Network/<repo>.git /var/tmp/gh-probe
   git -C /var/tmp/gh-probe for-each-ref --sort=-committerdate --format='%(committerdate:iso8601) %(objectname:short) %(refname:short)' refs/heads | head
   ```
4. Prove the live tree equals (or diverges from) a ref by comparing **git blob hashes** — never by trusting an mtime or a branch name:
   ```bash
   # on the repo host
   git ls-tree -r <ref> > /var/tmp/lstree.txt
   scp /var/tmp/lstree.txt <livetarget>:/var/tmp/
   # on the live host
   python3 compare-live-tree-to-git-ref.py --root /var/www/<App> --lstree /var/tmp/lstree.txt
   ```
   Use `scripts/compare-live-tree-to-git-ref.py` from this skill (outputs identical / differing / missing-in-live / live-only, with the lists). Exclude runtime-only paths first — `node_modules/`, `public/uploads/`, `data/`, `admin-mui/dist/`, `.npm/` — so they are not counted as divergence.
5. Cleanup: delete every probe clone and list on both hosts, then say so in the report.

### Provenance pitfalls
- A domain maps to a **service**, not to a folder. For proxied apps, the unit's `WorkingDirectory` identifies a runtime location, not necessarily the source of its active build. Compare rendered live route content and served asset identity against the proposed source/build; preserve and report any mismatch before treating it as the current authoring baseline.
- A live tree with no `.git` and no newer commit is the normal state on prod: the repo can be stripped during decommission while the tree stays live. Say "history preserved as bundle at `<path>`" only after `git bundle list-heads` returns refs.
- A **live tree newer than every git branch is a finding, not an error**: report it as uncommitted divergence with exact paths and mtimes (live-only files included). Do not `git init`, commit, or push in a live tree without explicit owner authority.
- Files present in the ref but absent live are usually dotfiles, docs, and `.worktrees/` — enumerate them and check whether they are runtime-relevant before reporting "missing code".
- Report the newest ref as the candidate only when its commit date is actually newest; several social/UI branches in the Venary lineage are older than live and long superseded.
- A **version-content question** ("which release has feature X / optimized defaults") needs no checkout: answer it by fetching the file at each ref (`gh api .../contents/<path>?ref=<ref>`) and diffing, plus `gh api .../compare/<tag>...<branch>`. Never answer it from a prior session's summary — an unchanged diff means no released version carries the change, and that is the finding to report.
- **Invalid-token blindness**: with a broken/absent `gh` token, private repos are invisible to every query (repo list, tree, commit search). A 'not found' from such a session is not evidence that work was never pushed — re-run the checks authenticated before declaring a lane lost (2026-11-03 lesson: `Viscord-Hytale` was safe all along; the invalid-token sweep missed it).
- **A 404 from `gh api repos/<owner>/<name>` conflates three different facts**: the repo does not exist, the token cannot see it, and *the name you constructed is wrong*. Repo slugs are inconsistent across this org — `VonixGuardian` has no hyphen, `Vonix-Server-Utilities` does — so a name guessed from the product title is a coin flip. A valid authenticated 404 is still not evidence of absence when the name was inferred. Before reporting a repo missing: probe the plausible name variants (hyphenated, un-hyphenated, lowercase, abbreviated) and, more reliably, **list rather than construct** — `gh api 'users/Vonix-Network/repos?per_page=100&type=owner' --jq '.[].name'` — then match against the real set. The same applies to `github.com` web URLs: a 404 there proves one path, not the project's absence.

## Last verified provenance snapshot (2026-10-18, prod `ssh vonix`)

- **social.vonix.network / Venary AIO** — live `/var/www/VenaryService` vs `Vonix-Network/Venary2` `main` @ `777d6ede` (2026-10-17 18:23 -0400): **682/827 blobs identical**, 4 divergent (`server/app.js`, `server/modules/velt-mcp/tools/wiki.js`, `admin-mui/src/App.tsx`, `admin-mui/src/nav.ts`), 2 live-only (`admin-mui/src/pages/NyxControl.tsx`, `server/modules/admin/nyx.js` — Nyx control plane, never committed), 141 ref-only (dotfiles, docs, `.worktrees/`). Live tree is therefore the newest copy and is uncommitted-divergent from the remote.
- History bundle for that tree: `/opt/decom-bundles-20261018/var__www__VenaryService.bundle` (55 refs, HEAD `canonical-live-20260825` @ `530cd3a`, 2026-10-09) plus a 182 MB untracked tar. Social-only branches (`console-era-social-r4e` @ `066b60e`, `social-beta-*`) are all older than live and superseded.
- Credential route: `git ls-remote <github remote>` returns refs without prompting on both boxes; `gh` is installed/authed only on `ssh webserver` (retired box), not on prod, and not on Windows.

## Keeping this map current (owner convention)

- One authoritative place per project: this skill's row **plus** a dated provenance snapshot. Update both in the same pass as any verified location or source-discovery change; append the new date instead of silently rewriting history.
- Extend this skill rather than creating a second "locations" skill. Create a *project* skill only for procedure (build / deploy / verify), and when the tree is an authoring checkout also mirror the resolved paths into that tree's `AGENTS.md`.
- Never leave a resolved location in session history alone: the owner expects "remember the proper live source" to land in memory (a one-line pointer) **and** here (the detail).

## Verification

- Confirm the exact path, role, service, and authoritative state from the live system before mutation.
- For config-backed identity/allowlist work, print only key names/types/counts; never values.
- For source/deploy work, preserve dirty trees, use scoped reversible changes, run deterministic gates, and distinguish candidate acceptance from deployment authority.
- Report the exact path used, pass/fail evidence, changed paths, and blockers—never routine search narration.

## Preserved Oro rules

These rules come from the Oro version of this skill and are not in the
upstream text. Keep them: they encode operator-specific authority and
effect boundaries.

- **VonixGuardian** below is the verification checkout, not an authoring or deployment target.
