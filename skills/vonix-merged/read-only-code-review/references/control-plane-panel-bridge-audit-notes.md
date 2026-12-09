# Control-Plane Panel Bridge Audit Notes

## Concrete findings pattern

When auditing a Rust/Axum control-plane bridge that feeds a Python MCP sidecar, verify these independently:

1. **DNS validation versus connection resolution.** A URL validator that resolves a hostname and rejects private IPs is insufficient if the later HTTP client resolves the hostname again. Treat this as a reachable SSRF/DNS-rebinding defect when the request carries a decrypted upstream bearer. Require connection-time IP pinning or a resolver/transport that enforces the same address policy while preserving TLS SNI and hostname verification. Redirects must be disabled or validated hop by hop.
2. **Audit authenticity.** A bridge endpoint that accepts `actor`, `tool`, `target`, and `decision` from the sidecar can create forged `allow` or `queued` evidence even when enums and tenant ownership checks are correct. Require server-derived operation receipts/nonces, or generate the audit event in the operation handler. Target-bearing tools must require a target; existence checks alone do not prove that an operation happened.
3. **AAD granularity.** Tenant-bound AAD prevents cross-tenant ciphertext swaps, but `tenant_id + kind` does not bind ciphertext to a specific connection row when multiple same-kind rows exist. Include the row UUID in AAD and decrypt by that UUID. Distinguish cross-tenant protection from same-tenant row-substitution protection.
4. **Freshness.** Startup resolution of token, trust, ownership, or credential is only a launch preflight. Verify that each tool invocation re-resolves principal status/scopes/trust, ownership, and credential identity. A refresh helper that is not wired into the deployed constructor is not evidence of protection.

## Evidence and verification

- Prefer exact source lines for each finding and state exploit preconditions.
- Confirm route registration in the executable router, not only module-local `routes()` tests.
- Confirm the tenant pool role is NOBYPASSRLS and that tables have `ENABLE + FORCE RLS`, `USING`, and `WITH CHECK` policies.
- Run focused Rust filters separately; Cargo accepts one positional test filter per invocation. A malformed multi-filter command can exit before executing any tests and must not be reported as test evidence.
- For a serious review, run `cargo check`, a focused `cargo test --lib <filter> -- --nocapture`, and the sidecar's targeted pytest suite. Label offline/mock evidence separately from live DB, MCP, upstream-panel, and durable-audit evidence.
