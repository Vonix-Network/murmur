# Separate Hermes Discord bot profile for a Minecraft MCP

Use this when a Minecraft/Pterodactyl MCP must be reachable through a second Discord bot with its own identity and personality.

## Safe topology

- Keep the default Oro gateway and token unchanged.
- Create a separate Hermes profile with its own `HERMES_HOME`, `SOUL.md`, `.env`, MCP config, and systemd unit.
- The specialist profile must receive a unique `DISCORD_BOT_TOKEN` from a separately created Discord application. Never clone the default bot token into the specialist profile.
- Reuse the verified MCP config, but expose only the client-safe tool allowlist.

## Staging pattern

```bash
hermes profile create venix --no-skills \
  --description 'Venix — Vonix.Network Phoenix Minecraft operations agent.'
```

Copy only model/MCP configuration from the Minecraft profile. Remove inherited `DISCORD_BOT_TOKEN`, `DISCORD_ALLOWED_USERS`, and `DISCORD_HOME_CHANNEL` entries before adding Venix-specific routing. Write a dedicated `SOUL.md` covering the agent name, Vonix role, player-safety rules, panel-prefix discipline, and credential non-disclosure.

Install the boot-persistent unit without starting it until the unique token exists:

```bash
HERMES_HOME=/root/.hermes/profiles/venix \
  hermes gateway install --system --run-as-user root --no-start-now
```

The owner adds the new token securely to the specialist `.env` (never chat):

```text
DISCORD_BOT_TOKEN=<unique specialist bot token>
```

In Discord Developer Portal, enable **Message Content Intent**. Invite with only `bot` and `applications.commands`, and grant least-privilege channel permissions. A private operations channel is preferable; direct messages can be used for one-to-one control.

## Authorization: free-response must remain user-gated

`DISCORD_FREE_RESPONSE_CHANNELS` removes the mention requirement only; it must never be treated as an authorization grant. For an owner-only specialist bot, require a non-empty exact `DISCORD_ALLOWED_USERS` list and keep it to stable Discord user IDs. Also set `DISCORD_ALLOWED_ROLES=` unless role-based access is explicitly intended, and set both `DISCORD_ALLOW_ALL_USERS=false` and `GATEWAY_ALLOW_ALL_USERS=false`. Check for and remove wildcard entries (`*`) and clear any Hermes pairing approvals in the specialist profile if pairing is not part of the authorization design. Verify the allowlist before restart, then verify the service is active and the Discord adapter reconnects. Unknown users must be rejected before session/tool execution, including DMs and free-response channels.

Recommended specialist routing:

```text
DISCORD_HOME_CHANNEL=<channel-id>
DISCORD_FREE_RESPONSE_CHANNELS=<same-channel-id>
DISCORD_ALLOWED_USERS=<comma-separated user IDs>
DISCORD_ALLOWED_ROLES=
DISCORD_ALLOW_ALL_USERS=false
GATEWAY_ALLOW_ALL_USERS=false
```

## Provider configuration when using a scoped profile

Do not assume a profile's legacy shorthand (`model: <name>` plus `provider: <name>`) can resolve a custom provider. Normalize only after reading the live Hermes schema and preserving `mcp_servers`, personality, and platform environment. The following is a non-operational shape example; do not copy a model, provider, endpoint, or credential from it:

```yaml
model:
  default: <exact live profile model id>
  provider: <exact live profile provider alias>
providers:
  <provider alias>: <existing non-secret provider definition>
```

The provider definition must come from the live global provider registry; never print or copy credential values into chat. Probe with a harmless one-turn request, then restart the profile's gateway and read back `hermes profile show <profile>`.


If the specialist logs `Discord bot token already in use`, it inherited the default token. Do not keep retrying. Stop/disable the specialist unit, remove the inherited Discord identity, create the second Discord application, and inject its unique token through the secure path.

A systemd unit can be `enabled` and `active` while Discord is disconnected. Require logs proving the Discord adapter reached ready/connected state; a running PID is not acceptance.

## Acceptance gates

- Default Oro remains connected.
- Specialist has distinct `HERMES_HOME` and systemd unit.
- Specialist token is unique and absent from chat/logs.
- MCP transport plus one real read-only panel API call pass.
- Discord logs show adapter ready/connected.
