# Grok CLI context-guard verification

Use this reference when a Grok Build dispatch has a context-window or billing-cliff requirement.

## Verified procedure

1. Read the active `~/.grok/config.toml` structurally without printing credential values.
2. Identify the exact `[model.<selector>]` section and configured model mapping.
3. Run `grok inspect --json` for the target workspace and inspect the effective configuration. Record parser warnings; a key reported as `unknown-field` is inert.
4. Require a supported effective setting below the required threshold. In Grok CLI 1.0.3, `context_window` is documented and recognized for auto-compaction; `max_context_tokens` was observed as an unknown field and must not be treated as active.
5. Pin the config path, selector, supported effective value, CLI version, and redacted config SHA-256. Launch with the explicit selector (`-m <selector>`), not the CLI default, and verify the model mapping in route evidence.
6. If the requested key is unsupported, do not substitute prompt prose. Either use the supported setting under a successor pin with fresh Sol review, or stop and report the schema blocker.

## Evidence requirements

Record:

- CLI version;
- exact selector and provider/model mapping;
- supported effective context setting and value;
- parser warnings or explicit absence of warnings;
- config digest and backup path when changing config;
- worker command and session/lineage ID.

Never print API keys, tokens, or credential-bearing config values. A config file containing the requested text is not proof that the runtime uses it; runtime inspection is required.
