# Panel-MCP Tenant-Boundary Audit

Use this reference when reviewing a panel-MCP sidecar together with its control-plane bridge, tenant runtime wiring, and upstream panel client.

## Core model

Treat the sidecar and control plane as separate authorization surfaces. A sidecar may correctly enforce `tenant -> owned upstream identifiers`, while a bridge route can still defeat that boundary if it returns a reusable upstream credential or accepts caller-controlled upstream identifiers. The security boundary is the union of every reachable route, not just the intended client path.

## Review sequence

1. Inventory the deployed process shape: HTTP vs stdio, systemd `ExecStart`, bind address, environment files, and tenant MCP registration.
2. Trace token authentication from raw bearer to `tenant_id`, scopes, trust, expiry, and revocation. Confirm lifecycle status (`active` vs suspended/closed) is part of authorization where the product has those states.
3. Enumerate every bridge route and classify each response:
   - tenant metadata or server identifiers;
   - decrypted credentials or reusable upstream bearer material;
   - mutation/audit sink.
4. For every credential-returning route, ask whether the caller can use the credential outside the server allow-list. A credential endpoint protected only by a broad read scope is a likely HIGH even when the sidecar client factory is fail-closed.
5. Compare the identifier allow-list source with the upstream API path. Verify that direct bridge calls cannot request arbitrary identifiers and that upstream credentials are scoped as narrowly as the control-plane contract assumes.
6. Validate the actual HTTP connection path for SSRF. A hostname that is DNS-resolved once during validation but resolved again by the HTTP library at connect time remains vulnerable to rebinding. Require address pinning with TLS SNI/hostname verification, or a connect-time revalidation mechanism.
7. Check routes both ways: module `routes()` declarations against parent `.merge(...)` registration, then deployment config against the executable entrypoint. Do not treat source presence or unit tests as proof of production reachability.
8. Run focused tests and compilers, but classify what they prove. Hermetic tests of policy helpers do not prove DB-backed resolver behavior, route exposure, lifecycle revocation, or real upstream requests.

## High-confidence finding thresholds

Report only CRITICAL/HIGH issues when the exploit path is concrete:

- **HIGH:** a valid tenant bearer can obtain a reusable upstream credential, cross the intended owned-resource allow-list, or reach a tenant operation after suspension/closure.
- **HIGH:** SSRF validation can be bypassed at the actual socket connection through DNS rebinding, redirects, alternate resolution, or a private-address pivot.
- **CRITICAL:** cross-tenant credentials or arbitrary upstream mutation are reachable without a valid tenant principal, or a control-plane/admin pool path makes tenant isolation bypassable at scale.

Do not report route presence, unimplemented effectors, in-memory test sinks, or missing live E2E as HIGH by themselves unless they create an exploitable authorization or data-loss path. Distinguish an honest `503 NotImplemented` from fake success.

## Evidence pattern

Use a compact proof chain in the report:

`auth scope -> bridge route -> credential/identifier response -> sidecar enforcement boundary -> direct bypass or impact`

For SSRF:

`validation resolver -> normalized hostname -> HTTP client resolution/connect -> missing address pinning -> private/metadata reachability`

Redact all credential values as `[REDACTED]`. Preserve exact file and line references. Verify the worktree is read-only from the reviewer’s actions and disclose pre-existing modifications separately from review findings.
