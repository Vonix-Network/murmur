# Multi-tenant internal MCP contract hardening

Use this reference when auditing or building an internal MCP/sidecar that acts
on tenant-owned infrastructure. This is stricter than a single-user API wrapper:
a missing tenant mapping, credential, or resource allowlist must deny closed.

## Contract boundaries

Keep these as explicit, independently testable interfaces:

1. **Principal resolver**: opaque bearer -> `{tenant_id, scopes, trust}`. Production
   resolution must enforce expiry/revocation. Never return or retain raw tokens.
2. **Tenant credential resolver**: `tenant_id` -> encrypted credential record ->
   resolved `{tenant_id, provider, base_url, api_key}`. Bind ciphertext with AAD
   such as `{tenant_id}:{provider}` and reject missing/mismatched tenant ids.
   Do not provide a process-global key fallback or a raw-key injection bypass.
3. **Owned-resource resolver**: principal -> exact resource-id set. Empty or
   unresolved means deny all, including returning an empty collection for lists.
4. **Tool registry**: central map of tool -> tier, required scope, required trust.
   Avoid duplicating tier logic across HTTP routes and dispatch code.
5. **Audit sink**: structured envelope with tenant, actor, tool, target, decision,
   timestamp, and sanitized detail. Redact at object construction and again at
   serialization so callers cannot accidentally persist raw secrets.

## Read and act tiers

A safe default contract is:

- Read tools require an explicit read scope.
- Act tools require an act scope and the tenant's act-level trust.
- Unknown tools deny closed.
- Rate limits are keyed by `(tenant_id, tier)`; act budgets are tighter.
- In-process limiters must synchronize concurrent updates and reject zero or
  negative configuration. Document that clustered deployments need a shared
  limiter.

For command-like effectors, expose no command tool until there is a fail-closed
allowlist. Validate a normalized command root, bound length, and reject newlines,
`;`, `&&`, `||`, backticks, `$(`, and slash-prefixed command aliases. An empty
allowlist denies every command.

## SSRF-safe panel URLs

Validate both at storage and client construction:

- Absolute HTTPS only, normally port 443.
- No userinfo, query, or fragment.
- Resolve the hostname and reject if **any** address is non-global: loopback,
  RFC1918, link-local, metadata, CGNAT, ULA, unspecified, and IPv4-mapped private.
- Disable transparent redirects. If redirects are intentionally supported later,
  validate every `Location` before sending a new request.
- Bound connect/read timeouts and response size.

DNS validation before connection does not fully close DNS rebinding. Production
transport should pin the validated address while preserving TLS hostname/SNI
verification. State this residual risk rather than claiming complete SSRF safety.

## Secret-output discipline

`repr=False` on key fields is useful but insufficient. Recursively redact both:

- by key shape (`authorization`, `api_key`, `token`, `password`, `credential`,
  encrypted-key fields), and
- by known secret value where a service can access it safely.

Apply redaction to upstream JSON before returning it and to every audit detail.
HTTP errors must report only exception/status classes, never request headers,
URLs containing credentials, or response bodies that may echo a token.

## Contract-first TDD and truthful status

Start with a baseline test run. Add failing hermetic tests before implementation:

- cross-tenant credential and resource denial;
- read/act scope and trust matrix;
- empty allowlist denial;
- command chaining/unknown-root denial;
- private/metadata/mapped-IP URL rejection;
- redirects disabled in the HTTP client;
- recursive response and audit redaction;
- rate-limit boundary and invalid configuration;
- no raw-key factory parameter/bypass.

Use injected DNS resolvers and HTTP client doubles. A globally routable test IP
literal can satisfy constructor validation without opening a socket.

After the focused suite is green, run the full suite and `diff --check`. Older
tests may construct loopback HTTP URLs specifically because they never expected
to reach the network; update those fixtures to a validated non-contacted URL
rather than weakening runtime URL validation.

Report status in three buckets:

- **Implemented and offline-tested** contract/policy controls.
- **Wired and integration-tested** database/service adapters.
- **Network effectors tested** against a real upstream.

Never promote an HTTP mock result into a claim that a panel power/file/network
effector works. Record unwired token resolvers, credential stores, durable audit
sinks, deployment, distributed rate limits, and DNS pinning explicitly.

## Concurrency during audits

Re-read a file immediately before a final patch if another worker or process may
be editing the tree. If a bulk patch reports that the file changed since read,
stop, inspect the current diff, and apply only non-conflicting edits. Do not
silently overwrite a compatibility seam introduced concurrently; evaluate
whether it weakens the security contract, then retain, constrain, or remove it
with a regression test.
