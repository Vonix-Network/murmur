# Prompt-cache TTL reference

## Field distinction

- `prompt_caching.cache_ttl`: Anthropic-style prompt-cache marker TTL. Supported tiers include `5m` and `1h`.
- `openrouter.response_cache_ttl`: integer seconds (`1`–`86400`) for OpenRouter response caching, and only relevant when `openrouter.response_cache` is enabled.

Do not map a generic owner request for “cache time” to the OpenRouter field unless the active route is OpenRouter response caching or the owner explicitly names response caching.

## Nyx one-hour pattern

Target: `/opt/veltsupport/hermes_home/config.yaml`

```yaml
prompt_caching:
  cache_ttl: 1h
```

Preserve `model`, `model.context_length`, `gateway` reset policies, compression, public plugins, trust-gate allowlist, and service hardening. Back up before mutation, atomically replace the YAML, restore `veltsupport:veltsupport` ownership and mode `0600`, then restart via `nyxctl restart`.

## Evidence boundary

A parsed `cache_ttl: 1h` and a healthy restarted service prove the configuration is active. They do not prove cache hits. Inspect the active provider/API-mode cache policy and runtime usage fields when cache effectiveness matters. Custom OpenAI-compatible chat-completions routes can retain the TTL setting while not implementing Anthropic cache markers; report this as configured TTL versus observed effectiveness.

## Verification

Require:

- fresh YAML parse with `prompt_caching.cache_ttl == "1h"`;
- `nyxctl verify` passes;
- `nyxctl status` reports service active and MCP HTTP 200;
- fresh systemd PID/start timestamp;
- no credential values in reports or artifacts.
