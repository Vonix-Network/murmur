# SuperGrok first; CLI identity vs Hermes delegation

Owner corrections 2026-08-16. Does not authorize acceptance or effects.

## Grok worker identity

- **Builder:** standalone Grok Build CLI, SuperGrok subscription first (`grok -m grok-4.6`).
- **Fallback:** Routera Grok only after a SuperGrok probe fails (`GROK_AUTH_OK` / `GROK46_AUTH_OK`).
- **Not a Grok worker:** Hermes `delegate_task`, `hermes chat --model grok`, or a Luna leaf that supervises Grok.

If the owner asks whether Grok Build was used, answer from the live `grok -m grok-4.6` PID and prompt-file, not from a Hermes child. A Luna supervisor (`openai/gpt-5.6-luna`) is a manager only.

## Codex / Claude Code are not prewired

Map them from Hermes providers before a real run. See `references/codex-claude-cli-hermes-provider-mapping.md`.

- Codex ← `routera_codex` (`-c model_provider=routera_codex -m openai/gpt-5.6-sol`)
- Claude Code ← `routera_claude` (origin `https://api.routera.one`, model `anthropic/claude-opus-5`)
- Bare `-c model_provider=routera` is not that mapping unless the matching Codex block already exists.

## Owner-named G0I Sol

When Routera GPT is down and the owner names G0I: `g0i_codex` + `gpt-5.6-sol`. `openai/gpt-5.6-sol` 404s on G0I `/v1/responses`. Require the marker-hash probe in `candidate-verification-integrity` → `references/fresh-compile-and-g0i-sol-probe.md`.
