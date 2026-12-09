# Image-model capability probes

Use this reference when testing an image model through a custom OpenAI-compatible provider or Hermes image-generation backend.

## Required evidence split

Keep these facts separate:

- **Catalog visibility:** `GET <base>/models` returns the requested model.
- **API-surface capability:** a bounded request to the exact requested endpoint is accepted for that model.
- **Hermes route:** the actual Hermes invocation resolves the intended provider, model, API mode, and image tool/plugin.
- **Artifact result:** the response contains a real image artifact (file path, data, or URL) that can be read back.

Catalog visibility alone is not entitlement or endpoint support. A successful text response does not prove image support.

## Redacted probe pattern

1. Read provider structure without exposing credentials: base URL, API mode, default model, configured-state only.
2. Query `/models`; record HTTP status, model-list presence, and count.
3. Probe the requested model on the exact expected API surface with a tiny non-sensitive request. Use a bounded timeout. Record HTTP status and a short redacted error class/message.
4. Invoke Hermes's image-generation path separately with the requested provider/model and a deterministic low-cost prompt. Save stdout and usage metadata to durable files.
5. Read back both files and verify whether an artifact exists. Do not treat process exit code or a prose self-report as success.

For an image model requested through `codex_responses`, verify that the provider actually supports the Responses endpoint for that model. In the observed CloseRouter case, `/v1/models` listed `openai/gpt-image-2`, while `POST /v1/responses` returned HTTP 422 with `unsupported_endpoint` / `Requested model does not support this endpoint`; that is a capability mismatch, not a successful route.

If the Hermes path reports `HTTP 401: Invalid API key format`, record it as a separate provider-auth/credential-format blocker. Do not expose, copy, or persist the credential value, and do not silently switch to another provider/model.

## Acceptance rule

Accept the requested image route only when the exact model/API pair succeeds through the intended Hermes path and a real image artifact is read back. Otherwise report the precise failed gate(s): catalog, endpoint, Hermes route, or artifact. No configuration change or fallback is authorized by a failed probe.