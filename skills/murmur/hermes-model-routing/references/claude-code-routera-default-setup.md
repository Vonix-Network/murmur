# Claude Code + Routera default setup

Use this reference when Claude Code must call Routera's Anthropic-compatible endpoint.

## Configuration

Set only non-secret defaults in `~/.claude/settings.json`:

```json
{
  "model": "anthropic/claude-opus-5",
  "env": {
    "ANTHROPIC_BASE_URL": "https://api.routera.one",
    "ANTHROPIC_MODEL": "anthropic/claude-opus-5"
  },
  "apiKeyHelper": "/root/.claude/routera-api-key-helper"
}
```

The base is the origin only. Do not append `/messages` or `/v1/messages`; Claude Code constructs `/v1/messages`.

The helper should be executable and read the rotated Routera credential from a separate mode-600 protected environment file at invocation time. It may emit the credential only to the Claude Code child process. It must not log, cache, or print diagnostics around the value. Keep settings mode 600 and helper mode 700. Remove stale plaintext assignments from shell startup files without keeping a plaintext backup.

## Verification sequence

1. Use a local mock server with a dummy key and temporary settings to prove the request path and auth header shape. The expected path is `/v1/messages`.
2. Run a real fixed-marker probe using the persistent settings, explicitly unsetting manually supplied `ANTHROPIC_*` and Routera key variables in the calling shell. Require both exit success and the expected marker in captured output.
3. Record client version, provider, model, base origin, settings/helper paths, permissions, and marker result. Never record token values.

Example real probe shape:

```bash
env -u ANTHROPIC_BASE_URL -u ANTHROPIC_AUTH_TOKEN \
  -u ANTHROPIC_API_KEY -u ANTHROPIC_MODEL -u ROUTERA_CODEX_KEY \
  CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 \
  claude -p 'Reply with exactly: ROUTERA_CLAUDE_DEFAULT_OK' \
  --bare --no-session-persistence \
  --settings ~/.claude/settings.json \
  --max-turns 1 --output-format json
```

Treat a direct Routera `/messages` result and a Claude Code result as separate route evidence. A direct API timeout does not prove Claude Code is misconfigured, and a clean CLI exit without the fixed marker does not prove model-response success.

## Credential incident recovery

If a token is exposed, stop the route, revoke/rotate it, remove the plaintext assignment, repair the protected helper/store, and perform a secret-safe presence/permission read-back before another probe. Do not copy the exposed token into a backup, prompt, transcript, or issue note.
