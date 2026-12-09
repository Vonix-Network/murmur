---
name: venary-admin-api
description: Call protected Venary admin APIs; use for scoped PAT calls, bootstrap fallback, read-back, audit verification, and secret-safe operations.
license: MIT
author: Oro / Vonix
version: 2.0.0
category: vonix
---

<!-- provenance: hermes-oro:vonix/venary-admin-api sha256:d70a49f3ffc7caf5; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Venary-admin API router

Use for targeted authenticated `/api/admin/*` or Admin-MCP calls when browser access is not the right path: inspect audit rows, trigger/refresh/republish jobs, or verify a downstream admin effect. Use `vonix-network` first for broader topology/service/database/nginx diagnosis.

## Hard contract

- Preferred credential is a scoped Personal Access Token minted by an authorized admin. Legacy JWT minting is bootstrap/emergency only and must be separately authorized.
- Never read, print, echo, persist, transmit, or include PAT/JWT values, cookies, auth headers, env contents, or signed URLs in logs/chat. Refer only to credential name/path and structural metadata.
- Confirm endpoint, method, scope, target, and expected effect before a write. Prefer read-only probes. Use the actual local/edge route and current API contract. A channel mention in a role request normally identifies the existing role-selection panel: resolve the channel, menu and message by ID, and do not create a channel unless separately requested. When asked to remove named roles, distinguish removing panel options from deleting guild roles; clarify the effect, then disclose live member counts and obtain exact deletion authority before member-impacting role removal.
- Inventory the exact API allowlist and backend handlers before choosing an effector. Do not infer that a role-creation route exists because a role-list route or an MCP description mentions roles; use a separately verified guild-role effector if creation is not exposed.
- Capture status/body metadata without secrets; verify mutations through an audit endpoint or independent downstream read-back. HTTP success alone is not effect acceptance.
- Credentials, billing, messaging, publication, deployment, and broad production effects require separate owner authority.

## Route by need

| Need | Reference |
|---|---|
| PAT/bearer call patterns | use the approved runtime helper and current API/tool schema; do not rely on a historical example |
| Mint a PAT server-side (owner-authorized) | `venary-admin-api-keys-ops` → bootstrap-JWT mint path |
| Drive admin actions as Hermes tools instead of hand-rolled REST | the `venary` stdio MCP — see *Admin MCP over stdio* below |
| audit/renderer pitfalls | `references/audit-endpoint-and-renderer-pitfalls.md` |
| role menus, panel publish, guild role/channel creation and ordering | `references/role-menu-publish-and-guild-ops.md` |
| Discord/admin embeds | `references/discord-admin-guide-embed-pattern.md`, `references/discord-embed-announcement-pattern.md` |
| direct live Postgres read/write (protected `/etc/venary.env` substitution, snapshot, read-back) | see the `venary-feature-activation` skill: live-table-reset-and-verification reference |
| Pterodactyl panel says "not configured" but credentials look saved | `references/pterodactyl-panel-credentials.md` (KEK / unreadable-ciphertext diagnosis) |
| expose a loopback HMAC agent (Nyx) to a web UI | `references/hmac-agent-proxy.md` (signing contract, key delivery, timeouts, rate limiting) |
| stack/routing | `vonix-network` |

## Admin MCP over stdio

it speaks JSON-RPC over stdio and exposes `discord_manage` (one allowlisted operation), `discord_manage_batch` (≤20 in order) and `discord_batch_send` (alias); the current allowlist covers role listing/member assignments, channels, role menus, tickets, scheduling, moderation and audit. Check the live allowlist before claiming a particular role or channel mutation is exposed.

- Config it needs: `VENARY_ADMIN_KEY` (a `vny_pat_*` PAT) and `VENARY_ADMIN_URL` (default `http://localhost:3199/api/admin`; from a workstation use `https://api.vonix.network/api/admin` — `401` unauthenticated on a scoped route proves the edge is mounted).
- Copy the directory to the workstation and register it with `hermes mcp add` (see `hermes-mcp-integration` → profile-wiring reference for the interactive-prompt and `${ENV}` placeholder rules); a token in `--env` must stay a single-quoted `${VAR}` placeholder.
- Verifying the transport (`hermes mcp test venary`) proves `initialize`/`list-tools` only. Every mutation still needs the post-write read-back, and the running gateway needs `/reload-mcp` (or a new session) before the tools exist in the live tool surface.
- Prefer this MCP or the VPS-local REST route over driving the admin website by browser; the website writes the same rows the API does, with more moving parts.

If a named reference is absent, inspect the active reference tree and use the current API/tool schema; never invent a route or credential flow.
