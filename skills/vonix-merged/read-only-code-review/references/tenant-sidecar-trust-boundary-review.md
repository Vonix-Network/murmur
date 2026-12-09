# Tenant Sidecar Trust-Boundary Review

Use this reference when auditing a multi-tenant control plane with a Python/Rust sidecar, MCP adapter, or upstream panel client.

## Boundary Matrix

For each sidecar request, record:

- bearer source and per-request revalidation behavior;
- tenant source and whether it can be selected by request data;
- scope/trust/status checks and whether bridge scopes imply read or act capabilities;
- upstream credential source, decryption AAD, lifecycle/status selection, and rotation behavior;
- upstream resource ownership source and whether identifiers are client-supplied metadata or verified facts;
- audit actor/tool/decision/target source and append-only enforcement;
- deployed URL/transport validation, route exposure, redirects, and proxy behavior.

A green RLS proof does not prove the upstream resource is tenant-owned. A tenant can have an RLS-isolated row that contains an attacker-chosen upstream identifier.

## High-Yield Adversarial Probes

1. **Destination parser probe:** test `http://127.0.0.1:PORT@external.example`, `http://localhost.evil`, IPv6 variants, non-default ports, query/fragment, and redirects. Never accept security-sensitive destinations with string-prefix checks; parse and validate scheme, userinfo, hostname, port, and redirect hops structurally.
2. **Upstream ID ownership probe:** tenant A submits tenant B's valid-looking upstream short ID into its own server row, then attempts read and mutation. A grammar check such as `^[A-Za-z0-9]{8}$` is only input validation, not ownership proof. Require a trusted credential-bound allow-list or a verified upstream lookup before activation.
3. **Credential lifecycle probe:** create a newer pending/error/disconnected credential after an older connected credential; verify selection is deterministic and does not fail over to stale or invalid state unexpectedly. Test deletion and rotation while a long-lived sidecar is running.
4. **Scope matrix:** test `{bridge}`, `{read}`, `{act}`, and combined scopes across credential retrieval, owned-ID lookup, read tools, and mutations. Document whether bridge implies read; do not infer it from implementation convenience.
5. **Audit forgery/tamper probe:** submit caller-controlled actor/tool/decision/detail values, then attempt UPDATE/DELETE through the app role. Server-derived tenant attribution is necessary but insufficient. Prefer typed server-side events, append-only triggers, and no UPDATE/DELETE grants.
6. **Long-lived freshness probe:** revoke/expire the token, suspend the tenant, downgrade trust, rotate the credential, and remove ownership after startup. Every MCP invocation must re-resolve the principal, ownership, credential, and policy state.

## Evidence Classification

Separate findings into:

- reachable security defects;
- fail-closed production outages;
- consistency/observability defects, such as effect-before-audit;
- offline-test gaps.

Report exact `path:line` evidence and state the exploit preconditions. Unit tests with mocked resolvers do not prove Postgres RLS, deployed route registration, MCP initialize/list-tools, credential decryption, upstream effects, or durable audit.

## Common False Conclusions

- "The row is under RLS, therefore the panel server is tenant-owned." False: upstream identifiers may be self-asserted.
- "The URL starts with 127.0.0.1, therefore it is loopback." False: URL userinfo can make a prefix look local while the parsed hostname is external.
- "Startup preflight passed, therefore the sidecar remains authorized." False: revocation, suspension, trust, ownership, and rotation happen after startup.
- "The audit route validates the actor string, therefore the event is trustworthy." False: accepting a valid-shaped decision/detail from the caller still permits forged history.

## Minimum Integration Matrix

Use two tenants and a real non-BYPASSRLS role where possible. Cover token expiry/revocation/suspension, cross-tenant IDs, forged upstream IDs, AAD ciphertext swaps, credential rotation, bridge/read/act scopes, audit tampering, route exposure, and a real MCP handshake. Keep secrets redacted and assert that credential values never appear in responses, logs, or test output.
