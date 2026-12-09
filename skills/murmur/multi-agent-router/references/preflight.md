<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Preflight

```bash
claude --version
claude --help
claude -p 'Reply with exactly: AUTH_OK' --max-turns 1 --output-format json
```

A real print-mode probe is stronger evidence than `auth status` alone. Inspect only credential names/presence; never print values. On this host's Routera Claude Code route, use the existing mode-0600 env file without reading it into the transcript, set `ANTHROPIC_BASE_URL` to the Routera host without a trailing `/v1`, and use the exact configured model ID. Do not duplicate keys into prompts or logs.

For a local npm installation, install into a dedicated prefix and verify the actual executable with `"$PREFIX/node_modules/.bin/claude" --version`. If npm reports the package's postinstall was blocked by its script-approval policy, run that package's documented installer explicitly (for `@anthropic-ai/claude-code`: `node "$PREFIX/node_modules/@anthropic-ai/claude-code/install.cjs"`), then re-run `--version`; package presence alone does not prove its native CLI binary was installed.

When the owner requires prompt caching, prove it from Claude Code's JSON usage, not latency or configuration: run two requests with the exact same model and unchanged system/tools/context prefix, then inspect `usage.cache_creation_input_tokens`, `usage.cache_read_input_tokens`, and the per-model cache counts. A positive creation count on the warm-up and a positive read count on the repeat prove the path; zero counts mean caching is unproven, even if both requests succeeded. Keep the cacheable prefix above the selected model/provider's minimum and avoid changing the prefix between calls.
