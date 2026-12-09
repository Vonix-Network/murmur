# Production Runtime Activation Contract Audit

Use this reference when a review spans a control-plane route, tenant provisioning, MCP/plugin activation, and systemd/container deployment. The core lesson is that source presence and unit tests do not prove the deployed capability is reachable.

## Contract Matrix

For every credential or capability, record:

| Boundary | Questions |
|---|---|
| Producer | Who mints or stores it? Is a comma-separated value a scope list or multiple bearer tokens? What is the exact response shape? |
| Delivery | Which provisioner, secret manager, `EnvironmentFile`, config interpolation, or mounted file delivers it? Is the file optional? Who owns it and when is it created? |
| Consumer | Which exact env/config key does the executable read? Does it accept one value or a bundle? Does the installed entrypoint match the configured command? |
| Authorization | Which scopes, tenant, trust, status, ownership set, and expiry/revocation checks are required at startup and per request? |
| Effect | Does the path reach the real upstream operation and durable audit, or only a mock/in-memory fallback? |

Treat any missing cell as `UNREACHABLE` until proven otherwise.

## Required Trace

1. Start at the deployed `ExecStart` or container entrypoint, not the source module.
2. Follow package installation, absolute executable paths, service account creation, working directory, mount namespace, `EnvironmentFile`, and strict preflight.
3. Trace the producer's exact token/credential format into the consumer's parser. Do not infer a token bundle from a comma-separated scope field.
4. Verify migration filename/order gates separately from the application's lexical migration runner. Check table existence, RLS `ENABLE` + `FORCE`, `USING` + `WITH CHECK`, grants, indexes, and AAD/serialization compatibility.
5. Exercise the real protocol: for MCP, launch the installed stdio executable and perform initialize/list-tools; then call bridge HTTP, verify RLS ownership and credential decryption, perform a fake upstream operation, and assert a durable audit row.
6. Classify test evidence precisely: pure unit, mocked adapter, static artifact check, hermetic integration, or target-host live proof. Never call mocked constructor tests authoritative for a DB-backed deployment.

## Reusable Findings

- An optional tenant `runtime.env` combined with `enable --now` is not secret delivery. If strict health requires model, provider, Discord, and control-plane values, provisioning must either create/attach them atomically or refuse activation.
- A singular `TOKEN` env var is not a bundle contract. If bundles are needed, define a versioned structured format, lifecycle, scope union, tenant binding, and tests for malformed entries, expiry, revocation, and rotation.
- A systemd unit referencing a user, env file, package path, or console script without a checked-in installer is an artifact presence finding, not a deployable assembly.
- A bridge route can be correctly registered while still being unreachable because no writer populates the referenced row, no runtime receives the token, or no deployed consumer invokes the route.
- Readiness scripts should emit `PASS`, `BLOCKED`, and `FAIL` separately. External blockers are evidence gaps; incorrect local checks are source defects.
