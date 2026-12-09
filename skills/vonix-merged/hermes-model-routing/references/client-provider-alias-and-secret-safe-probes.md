# Client provider aliases and secret-safe route probes

Use this reference before an exact-model Codex review when the requested provider alias comes from another client, Hermes configuration, or an owner message.

## Why this exists

Provider names are client-local. Hermes may recognize an alias that the Codex CLI does not, and Codex may reject the invocation before making any network request. That is a local registry mismatch, not proof of provider outage, account balance, authentication failure, or model unavailability.

## Safe preflight

1. Identify the exact client that will make the call (`codex`, Hermes-native client, or another CLI).
2. Inspect that client’s configuration structurally. For TOML, parse it with `tomllib` and print only:
   - top-level keys;
   - provider-map key names;
   - provider entry key names;
   - non-secret model/provider selectors needed for the route.
3. Do **not** use a broad content search across `/root/.hermes`, config backups, `.env` trees, request dumps, or session caches to find an alias. Provider configuration lines may sit beside raw API keys. Never print, hash for chat, copy, or transmit credential values while checking route registration.
4. If the alias is absent from the target client registry, stop with a local configuration blocker. Do not copy a key from another config, add a provider entry, or silently substitute a different route without separate owner authorization.
5. If the alias is present, run a tiny non-sensitive route probe with the exact model, provider selector, client, endpoint/API mode, and read-only/output contract. Inspect the transport header and complete marker before launching substantive work.

## Probe interpretation

- `Model provider <alias> not found`: local client registry blocker; no provider contact was proven.
- HTTP `401`/`403`: provider contact occurred; classify the redacted auth/entitlement error separately.
- Timeout, reconnect loop, empty output, or missing structured result: no usable route verdict.
- Complete marker plus transcript header showing the exact provider and model: route proof only; substantive review still requires its own candidate-pinned invocation.

## Accidental exposure response

If a protected credential appears in tool output during route inspection:

1. Stop route probing, candidate verification, deployment, restart, and configuration mutation.
2. Do not repeat or quote the value.
3. Report only the credential class and the protected path/class of source.
4. Require owner-led revocation/rotation and protected-store replacement.
5. Invalidate review evidence produced after the exposure; resume only after the owner confirms the credential boundary is repaired.

This procedure preserves exact provider/model identity without turning a route lookup into a credential-handling operation.
