# Panel-MCP Runtime/Auth Review Reference

Use this reference when auditing a tenant-scoped Python MCP sidecar with a control-plane bridge.

## Review Matrix

For each operation, record:

- principal source and whether it is resolved at startup or per request;
- tenant source and whether the caller can influence it;
- current scopes and trust/status checks;
- resource ownership source and freshness;
- credential source, tenant binding, and rotation behavior;
- effect ordering versus durable audit;
- production entrypoint, environment delivery, and constructor selected;
- exact MCP namespace generated from the configured server key;
- secret-safe logging/error/repr behavior.

## High-Value Probes

1. Find the deployed executable, systemd/container unit, tenant config, and MCP server key.
2. Use the installed runtime helper, when available, to compute the exact tool name from the configured key. Test that name against the trust gate and compare with package-name/legacy aliases.
3. Search for principal/ownership/credential resolution and determine whether values are captured in closures. Search for refresh helpers and verify they are actually wired from the production constructor.
4. Mutate a fake control-plane state between two calls on the same MCP server: revoke/expire token, suspend tenant, downgrade trust, remove server ownership, rotate credential. Assert the second call is rejected before the panel client is touched.
5. Test local adapter URLs structurally: userinfo (`http://127.0.0.1:PORT@external.example`), host suffix/prefix tricks, unexpected ports, query/fragment, and alternate loopback spellings. Confirm no bearer header is sent to an external destination.
6. Send forged bridge audit actor/tool/target/decision/detail values, including secrets under generic keys and deeply nested objects. Confirm server-side canonicalization, bounds, and redaction.
7. Inspect repr/str, exception paths, structured logs, audit rows, and upstream response handling for bearer/API-key/credential leakage.

## Findings Pattern

Rank stale-principal authorization and credential/resource cross-tenant paths before availability findings. Report namespace mismatches and missing production allowlist entries as high-impact fail-closed outages when they make intended tools unreachable. Distinguish post-effect audit failure from authorization failure: an audit POST after a successful panel action does not prove that the action was authorized before execution.

## Test-Gap Pattern

Offline unit tests commonly prove policy and stubs while missing the production contract. Explicitly call out absent coverage for MCP initialize/list-tools, real namespace derivation, DB-backed token expiry/revocation, RLS ownership, credential decryption/rotation, durable audit insertion, and the same-process second-call freshness scenario.

## Secret Handling

Never include actual credentials in reports or references. Use `[REDACTED]`. Avoid interpolating blocked input values into denial reasons; a secret detector should return a constant category message.
