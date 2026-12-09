# Nyx/Velt Admin-Migration Contract Audit

Use this reference for read-only audits where a Nyx/MCP client is migrating onto an admin backend and the request forbids edits, restarts, token minting, or secret exposure.

## Evidence sequence

1. Capture worktree state and preserve unrelated dirty files.
2. Read application mounts before handler files. Record each mount prefix and inherited middleware.
3. Extract route declarations statically; include router-local 404s and middleware gates.
4. Search the server tree for the client-advertised base path, credential prefix, validator, token table/migration, scope names, and audit fields.
5. Inspect only non-secret configuration structure: key paths, node types, list lengths, and presence flags. Never print scalar values from YAML, `.env`, service units, or logs.
6. Build a matrix with columns: route, transport, credential, principal source, coarse role, fine permission, network boundary, kill switch/rate limit, audit actor, and revocation/expiry behavior.
7. Compare the matrix against the client contract. A README, default URL, or environment variable proves only an intended client contract; it does not prove server reachability.
8. Probe harmless GETs unauthenticated and with a deliberately invalid bearer value. Record only status/error shape; never mint or use a real token during a read-only audit.
9. Separate on-disk configuration from in-memory service state. Compare config/plugin mtimes with the service start time and require post-start filtered logs or safe health output before calling a model/provider/tool set active.
10. Compare tool sets independently: backend registry, database flags, plugin registrations, and trust-gate allowlist. A health count is not a complete model-visible tool inventory.
11. Run syntax/static checks only. Do not start services, mint credentials, alter the database, publish artifacts, or call destructive/admin mutation routes.

## Common contract-gap pattern

A stdio MCP client commonly expects:

- `GET <base>/tools`
- `POST <base>/tool/:name`
- `Authorization: Bearer <opaque service token>`

Do not assume these can use a browser JWT middleware. Confirm all of the following in server code:

- exact mount exists;
- opaque token parser/validator exists;
- token hashes and revocation state have schema support;
- scopes are checked per operation;
- current owner status/role/permission is rechecked per request;
- audit records include a server-derived token/principal ID;
- response/error shapes match the client.

If any item is missing, report a candidate compatibility blocker rather than inventing behavior. In particular, an invalid `vk_live_*` bearer receiving the normal JWT `Invalid or expired token` response is evidence that the current middleware is JWT-only, even if the database contains an active PAT-shaped row.

## Safe compatibility design

Keep the established service transport separate from the browser admin router. For a loopback Nyx adapter, use a narrow prefix with discovery and invoke endpoints only. Require explicit read/invoke scopes plus a current permission such as `infra.mcp_invoke`; allowlist tool names; retain existing kill-switch, per-tool flags, rate limits, and redaction; and derive audit actor/token identity from authenticated context rather than request JSON.

Store only a hash of an opaque PAT plus non-secret metadata. Display plaintext once at issuance, support expiry/revocation, and never accept the PAT as a fallback browser cookie or JWT. If the adapter must be remote, use a private network or mTLS boundary instead of making a generic admin route public.

## High-value checks

- Router-wide `requireAdmin` can silently bypass a finer permission catalog when `requireAdminScoped` exists but is not applied.
- A documented `actor_token_id` field is not operational unless the schema/migrations add it and audit writes succeed.
- A compatibility client configured with `VENARY_ADMIN_KEY` is not wired unless the actual deployed config supplies that key name or an explicit translation layer.
- A live `admin_api_keys` table, permission catalog, old log entry, or dormant `actor_token_id` audit column is not proof that PAT verification, minting, scope intersection, or `/api/admin/mcp/*` exists in current source.
- A maintenance gate may treat header JWTs differently from cookie sessions; test both before claiming admin availability.
- Do not mount an entire existing admin router as a compatibility alias when it contains mutation routes; add explicit read-only wrappers first.
- Preserve HMAC loopback routes separately; do not weaken them to make a PAT client fit.

## Required test matrix

1. Route/method inventory against the live router or an isolated app instance.
2. Off-loopback denial and loopback success.
3. Missing, malformed, expired, revoked, and wrong-scope PATs.
4. Owner role/permission removal while a long-lived PAT remains configured.
5. Discovery versus invocation scope separation.
6. Unknown and disabled tool behavior.
7. Existing HMAC health/tools/tool-call regression tests.
8. Audit persistence, token-ID attribution, redaction, and chain verification.
9. Client response-envelope and error-shape compatibility.
10. Maintenance-mode behavior for header JWT, cookie session, and private service credential.

## Reporting discipline

Use exact `path:line` evidence. Separate reachable security defects, fail-closed outages, operational audit/consistency defects, and test-coverage gaps. Label conclusions as candidate findings unless live deployment and end-to-end tests were authorized and completed. In the final report state which files were not read because they were outside scope or secret-bearing.