---
name: vonix-network
description: Vonix/Venary service map; use for nginx, paths, ports, systemd, deployment, storage, and secret-safe infrastructure work.
license: MIT
author: Oro / Vonix
version: 2.0.0
category: vonix
---

<!-- provenance: hermes-oro:vonix/vonix-network sha256:2cd5cfd1cb2ff431; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Vonix.Network infrastructure router

Use for Vonix/Venary infrastructure questions or edits: service routing, nginx, systemd, host paths/ports, storage, deployments, Venary/VonixAdmin/VonixDisAdmin, Tecton control-plane, or secret-safe config handling.

Do not use for ordinary Minecraft server operations; use `pterodactyl-game-server-ops`. Use `venary-admin-api` for a targeted protected `/api/admin/*` call and `mcpanel-dev` for mcpanel control-plane development.

## Canonical project boundary

Use one authoring folder and one GitHub repository per project: Home `/var/www/VonixNetworkHome-v13-work`, Venary `/var/www/VenaryService`, Social separate. Never edit sibling, historical, staging, or deployment trees as source; create and read back GitHub rollback checkpoints for material phases. Load `references/canonical-project-boundaries.md` for the full invariant.

## Hard boundaries

- Treat `/etc/venary.env`, Venary `data/config.json` and backups, `.env`, keys, certificates, credential stores, and signed URLs as protected. Never read, print, search, echo, persist, or transmit secret values.
- Before unfamiliar Venary-tree inspection, read the applicable repo `AGENTS.md` without exposing protected content.
- Use structural/sanitized access for protected config: print only requested non-secret keys or booleans; edit atomically with a verified backup and read-back of safe metadata.
- Never put secrets on argv, in shell-expanded transcript text, in logs, or in Discord. If a value leaks, stop and require rotation; report only credential kind and handle/path.
- Live files, runtime tool manifests, deployed state, and current docs outrank dated inventory/reference prose. Service-active is not user-path health.
- Mutations require scope, backup, deterministic check, service/build/reload verification, and read-back. Deployment, DNS/public cutover, messaging, credentials, billing, destruction, migration, and broad production changes require separate owner authority.

## Fast map

The current stack map and host conventions are in `references/current-stack-map.md`; load it for exact paths, domains, ports, storage, and service identities. Do not treat a remembered port or source-present path as deployed proof.

## Route by task

| Need | Load |
|---|---|
| current domains, paths, ports, storage, service map | `references/current-stack-map.md` |
| secret-bearing config read/edit/provisioning | `references/secret-safe-config.md` |
| nginx/systemd/service deployment | `references/service-deployment.md` |
| Tecton agents dashboard/control-plane | `references/tecton-control-plane.md` |
| Venary/admin/Discord/OAuth surface | `references/venary-and-discord.md` |
| home-site/frontend/assets/cache | `references/home-site.md` |
| migrations/database/storage | `references/data-and-storage.md` |
| remote hosts, cleanup, subdomains/DNS | `references/remote-hosts-and-cutovers.md` |
| prove which pack version is actually deployed (public `/api/servers`, status-ping limits) | `references/public-server-status-api.md` |
| SSH access to the local workstation (owner login, key install, `ssh <alias>`) | `references/local-box-ssh-access.md` |
| private Headscale/Tailscale tailnet setup and verification | `references/headscale-tailnet-operations.md` |
| OIDC issuer: signing-key KEK, broken `JWT_SECRET` rotation, MCP-UI topology | `references/vonix-identity-oidc.md` |
| Venary admin auth, PAT scopes, audit attribution, admin-MCP | `references/admin-auth-and-mcp.md` |

Load only the branch needed. Never preload the historical archive.

To find out which local secret still decrypts a stored OIDC signing key, run
`scripts/oidc-kek-probe.py <envelope.b64>` — it prints a filename, never a secret.

## Completion

Read-only claims require fresh live/source evidence and exact identity. Candidate edits require changed-path read-back and deterministic checks. For agent, API, MCP, or registry changes, trace and exercise the exact user-facing consumer route after deployment; do not treat a neighboring status path, shared backend, source presence, service readiness, or a successful build as proof that the named tool or endpoint uses the new source. When a route can fall through to another lane, prove the dispatch and fallback behavior explicitly, then repeat the same named request against the deployed binary. Acceptance requires fresh verifier gates pinned to the candidate; acceptance never authorizes an external effect.

## Preserved detailed material

The prior full runbook remains in `references/optimized-split/original-full-skill-20260702T230816Z.md`. Existing specialized references remain available; the compact branch files above are the preferred entrypoints.
