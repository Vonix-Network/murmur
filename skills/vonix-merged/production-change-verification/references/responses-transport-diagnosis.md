# Responses-transport diagnosis

Use this reference when a live Hermes/Nyx custom endpoint falls back to another provider after a model request failure.

## Evidence pattern

Capture the route tuple without exposing credentials:

```text
provider + model + base URL host + configured api_mode
resolved runtime api_mode + actual request transport
fallback provider/model + fallback status
service-user ownership/mode of config.yaml
```

A configuration value is not activation evidence. Run the resolver as the service user and inspect a fresh request log.

## Failure classification

- `HTTP 400 ... does not support /v1/chat/completions`: primary selected the Chat Completions transport, but the model/endpoint requires another wire path.
- `HTTP 400 ... does not support /v1/responses`: primary selected Responses correctly, but the endpoint/model does not expose that surface or the endpoint base path is wrong.
- `HTTP 401 ... model is not available for this account`: transport reached the provider, but account/model entitlement is missing. Do not reinterpret this as a Hermes transport failure.
- OpenRouter `HTTP 402` with requested/affordable max-token counts: fallback billing/credit capacity failed. This explains fallback failure, not primary-route selection.

## Custom-provider pitfall

Plain `provider: custom` routes may intentionally refuse a persisted `codex_responses` mode when hostname detection cannot prove an OpenAI host. For a provider that explicitly documents an OpenAI-compatible Responses surface, preserve the explicit mode in the resolver and add a regression test. Do not infer capability from the friendly model name alone.

## Safe repair sequence

1. Back up the live config with mode `0600`.
2. Inspect current service-user ownership before writing. Atomic writes or root edits can leave the file unreadable to the service account; repair ownership/mode before restart.
3. Set the explicit `model.api_mode: codex_responses` only when the owner selected that route and the endpoint contract supports it.
4. Verify YAML parse and service-user resolver output.
5. Restart only under owner effect authority; verify active service, readiness/MCP, and a fresh request.
6. Require fresh logs showing the intended Responses transport. If the provider rejects `/responses`, report the provider/endpoint blocker and do not claim success.
7. Keep any OpenRouter fallback credit failure separate from the primary transport verdict.

## Endpoint-path caution

Do not guess a replacement base path from a test fixture or similar hostname. If `/v1/responses` is rejected, verify the provider's current endpoint contract or revert the speculative endpoint-path change while retaining the explicit transport setting if that is the owner requirement. A successful resolver result alone is insufficient.
