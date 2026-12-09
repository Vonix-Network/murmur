# Grok CLI context-window configuration and effective-state verification

Use this reference when Grok/Grok Build displays a context window larger than the owner-approved ceiling, especially when the remote catalog reports `500000` but the local target is `200000`.

## Separate the two limits

- **Prompt-budget gate:** keep each request envelope safely below `200000` input tokens to avoid the long-context pricing tier. This is an orchestration/cost gate.
- **Runtime context window:** the model/session limit used for compaction and context accounting. This is the value the interactive CLI displays and records in session state.

A successful one-turn request, a clean exit, or a low current token count proves route execution only. It does not prove the effective runtime context window.

## Safe configuration sequence

1. Inspect the live CLI/schema and the selected model identifier. Use the supported `context_window` field; do not invent `max_context_tokens` or edit generated caches.
2. Preserve a mode/ownership-preserving backup of the active config before editing it.
3. Set `context_window = 200000` in the exact selected model section. For a built-in model override, make the model identity explicit when the live schema supports it:

   ```toml
   [model.grok-4.6]
   model = "grok-4.6"
   context_window = 200000
   ```

   If the selected route is a custom profile, configure that exact section instead (for example `[model.grok-routera-46]`), without changing the default model or route unintentionally.
4. Read the file back and inspect the effective config source. Confirm that no active TOML layer contains `500000`, `500k`, or an unsupported context key.
5. Start a **new** Grok process/session. Existing sessions may persist their original `contextWindowTokens` in `signals.json`/resource state and will not be retroactively changed.

## Effective-state gates

Require at least one fresh session-bound proof of the displayed/recorded value:

- interactive `/context` or `/session-info` output showing `200000`;
- fresh session signals/resource state showing `contextWindowTokens` or `context_window_tokens` equal to `200000`; or
- an equivalent runtime diagnostic that explicitly reports the applied context value.

`grok inspect --json` proving `/root/.grok/config.toml` is a config source, `grok models` listing `grok-4.6`, and a normal JSON probe proving `end_turn` are useful supporting checks only—not effective-context acceptance.

The remote model catalog/cache may continue to advertise the provider's built-in `500000`. Treat that as catalog metadata unless a fresh session also applies/displays it. Do not mutate `models_cache.json` or old session state to manufacture a green result. If a new session still reports `500000`, disposition is **configured-but-not-effective/blocked**, not verified; inspect the exact selector, config layers, managed policy, and route-specific overrides before claiming success.

## Reporting contract

Report configured state, effective fresh-session state, catalog/cache state, and residual owner action separately. Include the backup path and say explicitly when the owner must restart an already-open interactive session. Never include credentials, raw environment values, or request headers in the report.
