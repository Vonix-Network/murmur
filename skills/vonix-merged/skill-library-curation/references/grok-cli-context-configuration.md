# Grok CLI context configuration evidence

Use this reference when an owner requests a Grok context-window or billing-cliff safeguard.

## Verified procedure

1. Inspect the live CLI version and current model inventory.
2. Read the active config structure without printing credential values.
3. Pin the exact model selector, `[model.<selector>]` section, model mapping, configured context field/value, config path, and secret-safe config hash.
4. Run `grok inspect --json` (or the current machine-readable equivalent) and confirm the field is recognized and effective.
5. Treat `unknown-field`, ignored, missing, or default-only output as a failed configuration gate. A key existing in TOML is not proof of runtime behavior.
6. Keep the effective context below the owner’s threshold and record the fresh inspect evidence in the successor pin/dispatch packet.
7. If the requested key is unsupported, stop or issue a successor pin documenting the supported alternative; do not substitute prompt prose as a configuration control.

## Important version caveat

Grok CLI configuration schemas drift. In one verified CLI 1.0.3 environment, `context_window` was recognized while `max_context_tokens` was reported as an unknown field. This is a version-specific observation, not a universal claim: always use live inspection and current docs/help for the installed CLI.

Never print API keys, auth tokens, or credential-bearing config values. A backup proves reversibility only; effective-state inspection is the acceptance-relevant evidence.
