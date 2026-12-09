<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Provider/model rules

- Preserve the exact model ID proven by the selected provider. The default Routera Terra route above uses `openai/gpt-5.6-terra`.
- For an explicitly selected `g0i_codex` route, use its configured bare model ID such as `gpt-5.6-terra`; do not prepend `openai/` unless a live probe proves that form.
- Provider aliases are Codex-client-local. Inspect live help and the startup banner; do not copy an alias from Hermes configuration without proof.
- Never print, hardcode, log, or place credential values in prompts. Use only the configured auth/environment path.
