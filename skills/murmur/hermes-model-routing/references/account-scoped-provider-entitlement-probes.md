# Account-scoped provider entitlement and API capability probes

Use this reference when a configured model reaches a provider but the provider rejects it, especially for custom OpenAI-compatible endpoints, Bedrock Mantle, or model fallbacks.

## Evidence hierarchy

A provider catalog is not entitlement proof. Record these separately:

1. **Transport reachability** — DNS/TLS/authenticated request reaches the endpoint.
2. **Global catalog presence** — `/models` lists the model.
3. **Account-scoped availability** — `/models/{exact-id}` (or provider equivalent) reports `available` for the credential/account/region.
4. **Surface capability** — a bounded request on the required wire surface succeeds for the exact model.
5. **Runtime lineage** — the live agent log shows the exact provider, base URL, model ID, and API mode used for the probe.

A model listed globally but marked `unavailable` for the account is an entitlement blocker, not a Hermes selector typo.

## Safe probe sequence

- Read the live effective provider, exact model ID, API mode, and base URL without printing credentials.
- Back up configuration before any mutation.
- Query the provider model catalog and account-scoped model record using a protected credential source; report only status, IDs, and redacted error classes.
- Probe the requested API surface with a minimal benign request and bounded output. For OpenAI-compatible routes, test `/responses` when required and `/chat/completions` only as a separate control; do not downgrade the requested surface based on a failure.
- Use a known available control model, if permitted, to distinguish endpoint/auth/region failure from model entitlement or surface capability failure.
- **Before concluding `403` means a bad key or absent entitlement, retry the same request with an explicit `User-Agent`.** Some OpenAI-compatible gateways reject a request that omits it, producing a `403 Forbidden` indistinguishable from an auth failure. A bare `urllib`/`requests` call has no browser default, so an agent-built probe hits this while the provider's own docs example (with a UA) succeeds. Add one header and re-run before touching credentials; reporting a key as invalid on this evidence sends the operator to rotate a working secret.
- Correlate the probe with fresh runtime logs. Configuration is intent; the log must prove which route was exercised.

## Bedrock Mantle interpretation

For Mantle-style OpenAI-compatible endpoints:

- `/v1/models` can return HTTP 200 while an exact model record reports `status: unavailable` and an account-specific reason.
- A model can appear in the global catalog and still be unavailable to the current AWS account or region.
- A model-specific HTTP 401 stating it is not available for the account is decisive evidence of entitlement/access failure.
- HTTP 400 stating that a model does not support `/v1/responses` or `/v1/chat/completions` is surface-capability evidence. It does not prove that the other surface is valid; test the required surface and consult the provider's account-scoped capability/status data.
- A control model succeeding on one surface proves only that the endpoint and credential path work for that control model; it does not authorize changing the target model or transport.
- Do not infer support from cached model metadata, friendly names, general provider catalogs, or an OpenAI-compatible client constructor.

## Fallback and reporting

If the primary model fails, record the exact failure class before discussing fallback:

- entitlement/account unavailable;
- unsupported API surface;
- authentication/credential failure;
- request-shape/parameter failure;
- quota/billing failure;
- transport/network failure.

Fallback activation is not proof that the fallback is healthy. Probe and report it separately. Keep provider, model, API mode, and account/region as independent facts. Never suggest adding credits when the primary blocker is model entitlement, and never claim the primary model was replaced merely because a fallback was attempted.

## Secret hygiene

Use environment/credential-chain access and metadata-only outputs. Never print bearer tokens, AWS keys, raw Authorization headers, signed request material, or full provider error bodies if they may contain sensitive payloads. Persist only redacted status, exact public model IDs, HTTP classes, endpoint host/path, and timestamps.
