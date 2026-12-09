<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Fresh-session/default-provider parity

If the owner reports that a fresh session works by running plain `codex`, reproduce that exact behavior first:

```bash
codex --version
codex exec --help
codex
```

For automated work, start with `codex exec` and omit `-c model_provider=...`. Read the startup header and record the actual Codex version, model, provider, sandbox, and reasoning effort before adding any explicit alias. Do not diagnose balance or entitlement until this default route and current client version have been tested.
