# Account-scoped entitlement and API-surface probes

Use this reference when a configured model reaches a provider but the provider rejects it, especially for custom OpenAI-compatible endpoints or Bedrock Mantle.

## Evidence hierarchy

Keep these facts separate:

1. transport reachability;
2. global catalog presence;
3. account/region-scoped availability for the exact credential;
4. required API-surface capability;
5. fresh runtime lineage showing provider, base URL, model, and API mode.

A model listed globally is not necessarily enabled for the current account. An exact account-scoped `unavailable` result is an entitlement blocker, not a local model-selector typo.

## Probe sequence

- Read effective provider, exact model ID, API mode, and base URL without printing credentials.
- Back up configuration before mutation.
- Query the provider catalog and exact model record through the protected credential chain; persist only redacted status and error classes.
- Probe the required surface directly with a minimal benign request. If `/responses` is required, test `/responses`; test `/chat/completions` only as a separate control and never silently downgrade.
- Probe a known available control model, if permitted, to distinguish endpoint/auth/region health from target-model entitlement.
- Correlate with fresh runtime logs. Configuration is intent; logs prove the route exercised.

## Bedrock Mantle interpretation

- `/v1/models` may return HTTP 200 while `/v1/models/{id}` reports `status: unavailable` with an account-specific reason.
- An HTTP 401 stating the exact model is not available for the account is decisive entitlement/access evidence.
- An HTTP 400 saying a model does not support `/v1/responses` or `/v1/chat/completions` is surface evidence only. It does not prove the other surface works.
- A control model succeeding proves endpoint and credential health for that control model, not access to the target model.
- Do not infer support from cached metadata, friendly names, general catalogs, or a client constructor.

## Reporting and fallback

Classify failures separately: entitlement/account unavailable, unsupported API surface, authentication, request shape, quota/billing, and transport. Fallback activation is not fallback health and does not prove the primary was replaced. Probe and report fallback independently.

## Secret hygiene

Use environment/credential-chain access and metadata-only output. Never print bearer tokens, AWS keys, Authorization headers, signed material, or full provider bodies when they may contain sensitive payloads. Persist only redacted IDs, HTTP classes, endpoint host/path, and timestamps.
