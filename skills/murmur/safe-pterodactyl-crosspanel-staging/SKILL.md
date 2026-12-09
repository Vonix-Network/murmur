---
name: safe-pterodactyl-crosspanel-staging
description: Safely stage stopped Pterodactyl Minecraft servers locally before migrating them to another panel or node.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: devops
---

<!-- provenance: hermes-oro:devops/safe-pterodactyl-crosspanel-staging sha256:d95f27090fd112aa; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Safe Pterodactyl Cross-Panel Staging

## Use when
An owner requests a Minecraft/Pterodactyl server move and this Hermes VPS is **temporary staging only**, not the final deployment target.

## Safety gates
1. Treat moves, deployments, and deletion as R3/R4. Obtain explicit owner authority before stopping a server, deleting source files, creating destination servers, changing networking/DNS, or sending public notices.
2. Before stopping: query player count (`list`) and run `save-all flush`.
3. Gracefully send `stop`, then verify with utilization that `current_state=offline`, `memory_bytes=0`, and `uptime=0`. A delivered stop request is not evidence of an actual stop; retry and, only with authority, use `kill` if a graceful stop fails.
4. Once safely offline, create source-resident world archives using `compress_files` for `world`; rename them `<Server>-world-backup-<UTC timestamp>.tar.gz`; verify present with nonzero size. Preserve those archives through source cleanup unless specifically instructed otherwise.

## Stage full installations
1. Check local disk capacity before mirroring. Full modpacks can be much larger than their world backup archive.
2. Use the existing `vonix-network` script, avoiding secrets in output:
   ```bash
   PTERO_SID=<short-id> python3 /root/.hermes/skills/vonix/vonix-network/scripts/mirror_ptero_dir.py / /root/staging/<server-slug> > /root/staging/<server-slug>-mirror.log 2>&1
   ```
   It uses only `PTERODACTYL_PANEL_URL` and `PTERODACTYL_CLIENT_API_KEY` environment variables. Never read or display their values.
3. Run separate source mirrors concurrently if temporary disk headroom permits. The mirror is idempotent: same-size files are skipped on rerun.
4. Monitor `du -sh`, `df -h`, and log tails. The process exits successfully only after `DONE`; inspect for `SKIP` lines/errors.

## Acceptance before onward upload
- Both mirrors must end exit 0 and contain `DONE` without skips.
- Validate key staged paths: `world`, `mods`, `config`, `defaultconfigs`, `libraries`, startup files, player data, databases, and custom directories.
- Only then transfer to the destination; after destination upload, allocations, boot, and world validation, re-evaluate source cleanup. Retain named source world archives.

## Pitfall
Remote Pterodactyl panel power actions can acknowledge but leave the server running. Evidence is the utilization endpoint, not the action response.
