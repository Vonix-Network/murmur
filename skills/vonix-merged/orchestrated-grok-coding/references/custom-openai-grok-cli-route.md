# Custom OpenAI-compatible Grok CLI route

Use this procedure when the owner explicitly authorizes a custom OpenAI-compatible provider while requiring implementation to remain in the direct Grok CLI.

1. Inspect provider and CLI configuration without printing credential values. Record only provider alias, endpoint, API mode, and model claim.
2. Query `/v1/models` with the key held in process memory and emit only filtered model IDs. Do not silently normalize the owner's requested model token: if the provider returns 404, treat that literal as unavailable and use only an exact model ID returned by the live catalog.
3. If the CLI lacks a provider flag, add a reversible local model alias with the exact catalog model, base URL, `chat_completions` backend, context window, and an environment-variable name. Inject the key only in memory for the subprocess; never write it to config, prompts, logs, candidates, or reports. Preserve and restore the prior CLI config after quiescence.
4. Prove the alias with `grok models` and a tiny fixed-marker inference. Catalog visibility or local login is not usable inference proof. A 404, 402, empty output, or non-zero exit blocks substantive work.
5. Record provider alias, endpoint, CLI alias, returned model ID, probe sentinel, and credential-safe wrapper path. Keep implementation in direct Grok CLI, not `delegate_task`; keep acceptance and independent verification separate.

Observed route pattern: Closerouter's catalog may use `x-ai/grok-4.6` while an owner shorthand says `xai/grok-4.6`; only the provider-returned canonical ID should be passed to the CLI alias after lookup.