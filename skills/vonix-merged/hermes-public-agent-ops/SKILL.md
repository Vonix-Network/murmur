---
name: hermes-public-agent-ops
description: Use when operating isolated Hermes public agents.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: devops
---

<!-- provenance: hermes-oro:devops/hermes-public-agent-ops sha256:24f52ce5f941a539; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Hermes Public-Agent Operations

Use this class-level workflow for isolated/public Hermes deployments such as Nyx/VeltSupport when changing model routing, context limits, session expiration, or service runtime state.

## Safety and scope

- Treat the target Hermes home as the live authority; inspect it before editing.
- Never expose credential values. Read only structure, endpoint host/route metadata, and credential presence.
- Make a mode-0600 backup before every configuration mutation.
- Preserve public trust-gate, tool allowlist, MCP loopback boundary, plugin, and systemd hardening settings unless explicitly in scope.
- A config write is a candidate. Restart and fresh read-back are required before reporting the change active.

## Canonical workflow

1. Identify the target service, Hermes home, config path, `.env` path, operator CLI, and verification command.
2. Inspect live status, config structure, ownership/mode, and the exact Hermes source semantics for the requested fields. Do not infer field names from a similar deployment.
3. Create task-specific mode-0600 backups for every mutated config or env file; hash each backup and prove its restore path.
4. Apply the smallest structured/text mutation. Use an approved writer or a temporary file plus atomic replacement, preserve unrelated keys and endpoint/credential structure, and never round-trip a comment-rich YAML file or expose secrets.
5. Restore service-account ownership and mode `0600` before restart. This matters when an operator edits as root but the service runs unprivileged.
6. Restart through the deployment's operator/supervisor boundary, never an in-process gateway restart. If the request originates inside the running gateway, use only a documented external supervisor path (such as a systemd `ExecReload` explicitly defined as a graceful restart), and do not claim activation until fresh PID/start evidence exists.
7. Run operator verification and independent read-only structural assertions against the live file. Verify service active/running, backend/MCP health, and the post-restart PID or start timestamp.
8. Report only pass/fail evidence, changed paths, backup path, and residual blockers. Never claim runtime activation from source presence or a successful write alone.

## Discord mention-only, no-thread policy

For a public Discord agent that should answer in any accessible channel only when directly mentioned, without automatically creating threads, align both environment and YAML because environment values take precedence:

```text
DISCORD_REQUIRE_MENTION=true
DISCORD_AUTO_THREAD=false
DISCORD_THREAD_REQUIRE_MENTION=true
```

Unset `DISCORD_ALLOWED_CHANNELS` and `DISCORD_FREE_RESPONSE_CHANNELS` when the intended scope is every accessible channel with mention gating. Preserve the separate public authorization policy (`DISCORD_ALLOW_ALL_USERS` or a real allowlist) and `DISCORD_ALLOW_BOTS=none`; channel reach and mention behavior are not the same as user authorization. After mutation, back up mode-0600 config/env files, restart through the operator/service boundary, and read back the live process environment plus Discord-connected evidence. `nyxctl verify` is necessary but does not prove the live channel policy by itself.

See `references/discord-channel-policy.md` for the tested behavior matrix, source-semantic checks, backup/restart sequence, and verification evidence requirements.

## Discord bot-authored messages and App IDs

Treat a Discord application ID as a bot identity, not as a human user ID. Before changing bot ingress, inspect live adapter and gateway semantics rather than assuming `DISCORD_ALLOWED_USERS` applies to bot authors.

- `DISCORD_ALLOWED_USERS` gates human/command authorization; it is not a per-App-ID bot allowlist when the adapter has a separate bot branch.
- `DISCORD_ALLOW_BOTS=none|mentions|all` is the bot-admission mode. `mentions` is the narrowest supported enablement; `all` is platform-wide and requires explicit scope.
- Preserve `DISCORD_BOTS_REQUIRE_INLINE_MENTION=true` (or its effective source default) unless a trusted relay requirement and separate owner authority justify relaxing it.
- If no per-bot gate exists, do not append an App ID to the human allowlist as if it approves only that bot. Either leave the live config unchanged and propose a code candidate, or use the owner-approved narrowest platform-wide mode and report the limitation plainly.
- Pin the exact target path, exact delta, and candidate digest. The independent verifier must review that exact path and digest; a similarly named successor or prose-only self-report is a candidate mismatch.

## Context-window pinning

Set `model.context_length` to the requested integer token limit when the deployment must enforce a specific user context window. Hermes's explicit model override is honored by its context resolver; model metadata or provider catalog capacity is not sufficient evidence. Re-read the live parsed value after restart.

For custom/OpenAI-compatible endpoints, preserve `model.provider`, `model.base_url`, `model.api_mode`, and credential structure while adding the context pin. Assert credential presence only.

## Idle session reset

Hermes reset policy uses:

```yaml
gateway:
  default_reset_policy:
    mode: idle
    idle_minutes: 60
  reset_by_platform:
    discord:
      mode: idle
      idle_minutes: 60
  reset_by_type:
    group:
      mode: idle
      idle_minutes: 60
```

`idle_minutes` is measured in minutes of inactivity. Policy precedence is platform override, then session-type override, then default. Therefore, when a request applies to all Discord users, update the Discord platform and relevant group/type overrides explicitly; an existing narrower override can otherwise silently retain a different timeout. Set `notify` explicitly to match the requested user experience.

This is a conversation reset boundary, not merely context compression. Do not substitute compression settings for idle expiry. Verify the parsed policy and the fresh runtime after restart.

## Prompt-cache TTL

`prompt_caching.cache_ttl` controls Anthropic-style prompt-cache marker TTL and accepts supported tiers such as `5m` or `1h`. It is distinct from `openrouter.response_cache_ttl`, which is an integer number of seconds and only applies when OpenRouter response caching is enabled. Preserve this distinction when the owner says “cache time.”

A saved `prompt_caching.cache_ttl` value proves configuration only. Determine whether the active provider/API mode actually emits and honors cache markers; custom OpenAI-Compatible chat-completions endpoints may retain the setting without producing runtime cache hits. Report configured TTL and observed cache effectiveness separately, never infer the latter from the configured value.

For a one-hour prompt-cache request, set `prompt_caching.cache_ttl: 1h`, preserve compression/context/reset settings, restart the service, and read back the parsed value. Do not change unrelated response-cache or model settings unless explicitly requested.

## Verification contract

Required evidence for a completed change:

- target config parses successfully;
- requested model/context/reset/cache fields match exactly;
- target config remains `0600` and readable by the service account;
- operator verification passes;
- service is active/running;
- MCP/backend health is HTTP 200 where applicable;
- a fresh PID/start timestamp proves the restart occurred.

A warning or unrelated pre-existing test failure must be reported separately; do not silently convert it into a pass.

## References

- `references/model-context-and-idle-reset.md` — field semantics, precedence, and the validated Nyx change pattern.
- `references/prompt-cache-ttl.md` — prompt-cache versus response-cache semantics and the one-hour Nyx configuration pattern.
- `references/discord-channel-policy.md` — mention-only, all-channel, no-thread policy and live environment verification.
