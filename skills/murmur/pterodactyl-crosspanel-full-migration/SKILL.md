---
name: pterodactyl-crosspanel-full-migration
description: Full Minecraft/Pterodactyl install copy across panels (TGH↔Kinetic) via SFTP + local staging — identity map, copy-only source, Java yolk flip, hash gates, Discord downtime, DNS blockers. Use for server moves/migrations; pairs with pterodactyl-game-server-ops.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: devops
---

<!-- provenance: hermes-oro:devops/pterodactyl-crosspanel-full-migration sha256:88be58096521408d; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Pterodactyl cross-panel full migration

Class skill for **whole-install** moves between Vonix panels (TGH / Kinetic), when this Hermes host is temporary staging. Complements (does not replace) manually authored `pterodactyl-game-server-ops` and `safe-pterodactyl-crosspanel-staging`.

## When to use

- Owner bought a new panel server and wants world + modpack + Vonix data copied from an existing server
- Explicit **copy-only** on source (no source file mutations)
- Cross-panel SFTP is available; MCP file tools are too slow for multi‑GB trees

## Risk / authority

- Treat as **R3/R4** production migration.
- Source stop, dest start, DNS cutover, public Discord, destructive cleanup each need clear authority.
- **Acceptance of files ≠ authority to boot or cut DNS.**

## Identity map (mandatory before copy)

Record explicitly:

| Field | Source | Dest |
|---|---|---|
| Panel URL / MCP name | e.g. TGH `pterodactyl` | Kinetic `pterodactyl2` |
| Short id + full UUID | | |
| Display name / pack identity | | |
| Node + SFTP host:port | | |
| Docker/Java image | | |
| Allocation ip:port | | |
| Offline proof | util offline, mem 0, uptime 0 | same |

Panel credentials: Venix profile `~/.hermes/profiles/venix/config.yaml` → `mcp_servers.pterodactyl{,2}` with `${VAR}` keys resolved from Hermes `.env`. Default profile may have **empty** `mcp_servers`. Never print key values.

SFTP username = `<GET /api/client/account username>.<serverId>` (not the server display name).

Known key paths:

- `/root/.ssh/vonix-ptero-tgh-sftp`
- `/root/.ssh/vonix-ptero-kinetic-sftp`

## Staging disk (hard rule on VonixWebserver)

- Stage under **`/root/staging/<slug>/`** (local NVMe).
- **Do not** stage multi‑GB trees on `/mnt/vonix-storage` (NFS). Measured ~900× slower small-file SFTP writes; pulls stall at partial jar counts.
- Capacity-check `df -h /` first. Include headroom for dest upload concurrent with stage.

## Safe sequence

1. Fresh util + identity on source and dest.
2. If source running: player check → flush → stop → util offline proof. If already offline, do not mutate source.
3. Discord downtime announce when owner names a channel (`discord-rich-messaging` REST embeds).
4. SFTP `get -r` required tree → local stage (resumable). Include at minimum:
   - `world`, `mods`, `config`, `kubejs`, `defaultconfigs`, `configureddefaults`, `datapacks`, `libraries`
   - launcher: `unix_args.txt`, `user_jvm_args.txt`, `server.jar`, `run.sh`, `eula.txt`, `server.properties`
   - player lists: `ops.json`, `whitelist.json`, `banned-*.json`, `usercache.json`, `usernamecache.json`
   - Vonix: `vonixguardian.db`, `config/luckperms`, `config/vonixguardian`, `config/vonix_server_utilities`, `config/viscord`, matching jars
   - pack extras as present: `ftbteambases`, `ftbbackups3`, `moddata`, `resourcepacks`, `shaderpacks`, logs
5. Stage manifest: dir file counts/bytes, jar list, SHA-256 of critical files.
6. Dest prep while offline:
   - Rename stock dirs to `*.pre-stock-<UTC>` (not delete). Keep panel-only dirs (`PanelStorage`, `recycle_bin`, `workspaces`).
   - Align Java: `PUT /api/client/servers/<sid>/settings/docker-image` `{"docker_image":"<Java 25 image>"}` when source is Java 25 (Kinetic: `ghcr.io/kinetichosting/yolks:java_25`) → 204; confirm GET.
7. SFTP `put -r` from local stage (resumable).
8. Verify (file acceptance):
   - Client API `files/list` on `/mods` → **exact filename set** equality with stage (handles spaces).
   - Re-download critical files; SHA-256 match (`unix_args.txt`, `server.jar`, `server.properties`, player lists, `eula.txt`, `vonixguardian.db`, …).
   - World top-level + Vonix config dirs present.
   - Copy-only: source listing/util still intact.
9. Optional: `POST .../settings/rename` for display name.
10. Cleanup **local** stage after verify. Source cleanup only with separate authority.
11. Boot only with authority → `Done (` + pack identity + Vonix init. Panel `running` alone is insufficient.

## Verification pitfalls

| Wrong | Right |
|---|---|
| Regex jar names from `sftp ls` | Panel `/files/list` JSON names (spaces in jar names) |
| NFS `du` progress | Local stage `du` / log `Entering` lines / jar count |
| Dest stock mods count ≈ source | Still replace; stock often lacks world/Vonix live state |
| File copy done ⇒ migration done | Need boot gate + DNS/connect path separately |
| `cloudflared` present ⇒ can edit stoneblocks DNS | Need CF **API** token; else report allocation `ip:port` and block |

## DNS / play hostname

Names like `stoneblocks.vonix.network` may be CF-proxied anycast only. Without Cloudflare API credentials on host, **do not claim DNS updated**. Report new allocation and ask owner for CF access or manual cutover.

## Discord

Start + completion posts when owner specifies channel: short prose + embed (status, from→to, verified scope, connect target, blockers). Token from env only inside subprocess.

## References

- `references/sb4-tgh-to-kinetic-20260802.md` — worked SB4 copy-only session (ids, yolk flip, hash set, CF blocker, receipt path)

## Related

- `pterodactyl-game-server-ops` — fleet ops, boot gates, announced restarts (manual umbrella)
- `safe-pterodactyl-crosspanel-staging` — stop/archive gates (manual umbrella)
- `discord-rich-messaging` — channel announce delivery
