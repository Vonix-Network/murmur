# Codex / Claude Code must be mapped from Hermes providers

Owner correction 2026-08-16: Codex and Claude Code are not preconfigured. Configure them from Hermes provider settings before a real run. Never print keys.

## Codex ← Hermes `routera_codex`

Hermes `providers.routera_codex`:

- `api`: `https://api.routera.one/v1`
- `api_mode`: `codex_responses`
- models: `openai/gpt-5.6-luna`, `openai/gpt-5.6-sol`, `openai/gpt-5.6-terra`

Codex `~/.codex/config.toml` needs a matching block. Hermes name `routera_codex` is not a Codex provider until this exists:

```toml
[model_providers.routera_codex]
name = "Routera Codex"
base_url = "https://api.routera.one/v1"
env_key = "ROUTERA_CODEX_KEY"
wire_api = "responses"
```

Use `-c model_provider=routera_codex -m openai/gpt-5.6-sol`.

Bare `-c model_provider=routera` only works if `[model_providers.routera]` already exists and matches the same endpoint/key. Codex may strip `openai/` in the HTTP error (`Model "gpt-5.6-sol"`); that 404 is no verdict, not a Sol code reject.

Backup `~/.codex/config.toml` before adding a block. Use `env_key` only. Do not copy `api_key` values from `config.yaml` into Codex files or prompts.

## Claude Code ← Hermes `routera_claude`

- Source the host's mode-0600 Routera Claude env file without printing values.
- `ANTHROPIC_BASE_URL=https://api.routera.one` (origin only).
- Model: exact `anthropic/claude-opus-5` (or the requested Sonnet ID).
- Claude Code 2.x emits `/v1/messages`. Owner-approved Opus reviews that require `/messages` only must use direct HTTPS, not Claude Code. See `references/owner-messages-only-opus-route-20260814.md` and `references/claude-code-base-url-semantics.md`.

A first-party `claude auth status` result is not Routera route proof.

## G0I Codex fallback (owner-named)

When Routera GPT is down and the owner names G0I:

- Hermes `providers.g0i_codex` → Codex `[model_providers.g0i_codex]`
- `base_url = https://api.g0i.ai/v1`
- `env_key = G0I_CODEX_KEY`
- Working model ID: `gpt-5.6-sol`. `openai/gpt-5.6-sol` 404s on G0I `/v1/responses`.

G0I is logged. Non-sensitive only.

G0I Sol is known to claim success without acting. Before a long review, require a tool-using probe: write a marker file, have Sol `sha256sum` it, parent-compare the digest. A clean exit or prose `ACCEPT` without that probe is not route proof. After a real review, parent spot-checks cited file:line evidence against the live pin.
