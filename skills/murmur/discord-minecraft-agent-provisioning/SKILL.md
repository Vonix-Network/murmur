---
name: discord-minecraft-agent-provisioning
description: Provision and operate a dedicated Discord personality backed by Hermes and Pterodactyl MCP for Minecraft management, with separate identity, safe channel routing, and boot-persistent service verification.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: hermes
tags:
  - hermes
  - discord
  - minecraft
  - pterodactyl
  - gateway
  - profiles
  - operations
---

<!-- provenance: hermes-oro:hermes/discord-minecraft-agent-provisioning sha256:56c6843c8e734b34; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Dedicated Discord Minecraft Agent Provisioning

Use when an owner wants a separate Discord bot/personality for Minecraft/Pterodactyl operations rather than exposing panel tools through the default Oro face.

## Design

Keep four boundaries separate:

1. **Discord identity** — a new Discord Developer Portal application and bot token.
2. **Hermes profile** — a dedicated `$HERMES_HOME`, SOUL/personality, env, and MCP config.
3. **Pterodactyl authority** — client API keys only for normal server/file/console operations; never add an Application API key unless admin-panel operations are explicitly required.
4. **Runtime service** — a unique systemd unit, enabled at boot, with a read-back health check.

Never reuse the default bot token across profiles. Discord rejects the second connection and the gateway may report a misleading running/no-platform state.

## Procedure

1. Inspect live profile/service state first. Check `hermes profile list`, existing gateway units, and MCP config structurally. Never dump `.env` files.
2. Verify Pterodactyl API keys by presence only. Test both panel endpoints with a read-only `/api/client`; distinguish `401` unauthenticated, `403` panel IP allowlist denial, and `200` authenticated discovery.
3. Verify SFTP keys independently when large file deployment is needed. Use the panel-provided SFTP host/port and username pattern; test `pwd` only. Do not print private keys.
4. Create a clean profile rather than cloning a profile containing a live Discord token. Copy only the model/MCP structure, write the new SOUL, and omit old Discord identity/routing secrets.
5. Configure MCP with `${VAR}` env indirection, never raw keys in `config.yaml`. Use a per-panel stable naming scheme such as `pterodactyl` and `pterodactyl2`. Expose a client-safe allowlist; exclude Application/admin tools, prompts, and resources unless needed.
6. Create a unique systemd service with `hermes gateway install --system --run-as-user root --no-start-now`, then add the new bot token securely to the profile `.env` and start with the profile-aware gateway command.
7. Configure `DISCORD_ALLOWED_USERS` before opening a private operational bot. Set `DISCORD_HOME_CHANNEL` and `DISCORD_FREE_RESPONSE_CHANNELS` to the chosen channel ID when the owner wants no ping/thread requirement there. Keep unknown senders denied.
8. Verify `systemctl is-active` + `is-enabled`, profile status, gateway logs, MCP subprocesses, and a real Discord connection. A clean transport handshake alone does not prove panel authentication.

## Safety rules

- Never request or print Discord, Pterodactyl, SSH, or SFTP private-key values in chat.
- Do not enable `GATEWAY_ALLOW_ALL_USERS` for an operational bot when an owner allowlist is available.
- Preserve the default Oro service and token; use a distinct unit/profile for the specialist bot.
- Minecraft mutations require explicit scope, fresh player-count verification, and the player-safe restart workflow. Never silently restart a populated server.
- A service being `active` is not enough: verify platform connection, MCP children, and real read-only panel discovery.

## Common recovery

- **Second bot says token already in use:** the new profile copied the default token; remove the copied Discord identity and install a unique token.
- **MCP `Connection closed`:** inspect the isolated server outside Hermes. Pin `mcp[cli]>=1.0.0,<2.0.0` for legacy `mcp.server.fastmcp` imports, use plain `${VAR}` interpolation, and ensure the entrypoint imports cleanly.
- **Panel `403 AccessDeniedHttpException` with unauthenticated `401`:** key is recognized but panel IP allowlist blocks the current egress. Remove the key IP lock or add the actual stable egress IP; do not rotate solely for this pattern.
- **Config changes do not apply:** restart the specialist gateway; profile env is read at process start.

Detailed commands and the Venix example live in `references/dedicated-discord-minecraft-agent.md`.

## Training parity with Tectonic shared learning

When the owner wants the Minecraft Discord agent trained “as good as Tectonic Agents” or linked to site-wide learning:

1. Do **not** leave the profile skill tree empty (`.no-bundled-skills` is fine; empty `skills/` is not).
2. Use the shared-learning bridge at `/opt/vonix-shared-learning` — live mirror of Tecton global `shared_skills` + `kb_entries`, Server Manager training pack, and Oro deep Pterodactyl ops.
3. Install with:
   - `python3 /opt/vonix-shared-learning/scripts/sync_tecton_shared_learning.py`
   - `python3 /opt/vonix-shared-learning/scripts/install_into_venix.py`
4. Doctrine load order in SOUL: `venix-shared-learning` → `server-manager-operations-baseline` → `server-manager-evidence-pack` → `pterodactyl-game-server-ops`.
5. Privacy: bridge is **tenant-agnostic only**. Operator agents do not promote into Tecton globals; Researcher/curator owns promotion.
6. Full recipe + pitfalls: `references/tecton-shared-learning-bridge.md`.
