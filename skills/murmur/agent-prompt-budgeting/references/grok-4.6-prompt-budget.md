# Grok 4.6 prompt-budget reference

## Pricing cliff

Keep the full Grok 4.6 request below 200,000 tokens. At or above the threshold, the entire request is billed at the long-context rate, not only tokens beyond 200,000.

## Grok CLI context/compression configuration

For Grok Build CLI delegation, inspect the live configuration with `grok inspect` (prefer `grok inspect --json`) before dispatch. The supported per-model field is:

```toml
[model.grok-routera-46]
model = "xai/grok-4.6"
context_window = 200000

[session]
auto_compact_threshold_percent = 85
```

`context_window` controls when Grok auto-compacts. At the documented 85% session threshold, a 200,000-token window compacts at approximately 170,000 tokens, providing headroom below the 200,000-token pricing boundary. `max_context_tokens` is not a portable replacement; Grok CLI 1.0.3 reports it as an unknown model field in `grok inspect`, so that field must not be counted as an active guard without version-specific proof.

Inspection must identify the resolved config source and show no warning for the selected model. The config is a guard for auto-compaction, not proof of actual request size: count retained conversation, system/tool material, prompt content, and wrappers when estimating the request, and keep it comfortably below 200,000 tokens.

## Dispatch record

Record:

- the estimated full request size;
- the measurement method and what was included;
- the phase number and bounded objective;
- the exact session/lineage ID for continuations;
- the pin and candidate identity;
- the durable artifact paths used instead of embedding bulk context.

## Safe split pattern

1. Store the full plan, repository inventory, or review material in a durable non-sensitive artifact.
2. Send a compact orientation packet with only the current phase, invariants, exact paths, gates, and artifact references.
3. Stop at a coherent phase boundary.
4. Read back the candidate artifact and changed-path manifest.
5. Resume the exact lineage with a compact successor packet, or create a successor pin if identity/scope changed.

Never omit safety, scope, candidate-only, or verification rules to save tokens. Move detail to durable references instead.
