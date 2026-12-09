# Public Content-Export Tool and Admin Analytics Audit Patterns

Use this reference when a candidate adds an MCP/tool action that publishes text to a paste, gist, webhook, ticket, email, object store, or other third party, especially when paired with admin analytics routes.

## 1. Treat content export as a data-egress boundary

A fixed upstream hostname prevents caller-controlled SSRF, but does **not** make arbitrary-content upload safe. Trace all three stages independently:

1. **Tool argument before dispatch** — can untrusted users or the model place secrets, private IPs, internal paths, crash logs, or personal data in the payload?
2. **Upstream effect** — is the destination public, anonymous, durable, indexed, or outside the operator's retention controls?
3. **Local persistence** — do audit/log helpers copy the raw payload or a prefix into a database or log?

A final-response scrubber protects only the text later sent back to the user. It does not retroactively protect data already sent in a tool argument. Inspect `pre_tool_call` separately from `transform_llm_output`/response redaction.

Opaque string fields are a common redaction bypass. A generic recursive redactor may redact keys named `token` or `secret`, yet persist `content: "TOKEN=..."` unchanged. Add probes using a synthetic marker and verify it is absent from:

- the outgoing third-party body when policy should block it;
- audit argument summaries;
- exception messages and response previews;
- logs and tool-result text.

For public upload tools, require server-side scanning/redaction or rejection of credential-shaped values and sensitive infrastructure data. If user-provided logs are being exported, require an explicit consent/confirmation signal rather than relying only on model prose.

## 2. Prove production reachability, not just registry presence

Build a compact activation matrix:

| Layer | Evidence |
|---|---|
| Backend handler | implementation imports and exports correctly |
| Registry | tool name maps to handler and rate class |
| Database/config flag | clean deployment seeds or migrates the exact flag |
| Model-visible plugin/schema | runtime exposes the name and input schema |
| Trust gate | public allowlist permits it, with argument-specific policy |
| Live state | enabled/flag checks use booleans or presence-only output; never print secrets |

A tool that works only because a live database/config was manually edited is not a reproducible candidate. Report the clean-deploy gap separately from current live reachability.

## 3. Audit rate-limit and actor identity authority

If the dispatcher keys rate limits or audit attribution from a body field such as `discord_user_id`, trace whether the authenticated adapter **overwrites** that field with trusted session context. "Set only when absent" lets a caller/model-supplied value win. Use a deterministic probe showing two claimed IDs produce two limiter keys; then inspect the adapter to determine whether the claim is reachable.

## 4. Bound third-party response handling

For upload clients, check:

- total response byte cap;
- total wall-clock deadline, not only socket inactivity timeout;
- redirect behavior;
- status and content-type validation;
- strict returned-URL host/scheme validation when the URL is surfaced to users;
- sanitized upstream errors.

A fixed trusted hostname lowers exploitability but does not remove slow-response or oversized-response availability risks.

## 5. Admin analytics correctness and authorization

For every new analytics route:

- Verify the exact mount and inherited coarse auth.
- Compare server-side permission middleware with the permission catalog and frontend navigation gate. UI hiding is not authorization.
- Recalculate one tiny bucket fixture. If a field is named `avg`, prove sums/counts are used; `Math.max` emits a peak and must be named `max`.
- Check empty-bucket semantics, active-server filtering, timestamp bounds, and maximum row volume.
- Require behavioral tests for aggregation and role/permission denial. A static regex asserting that route text exists is not contract coverage.

## Reporting

Separate findings into:

1. reachable data-egress/security defects;
2. server-side RBAC bypasses;
3. user-visible analytics correctness defects;
4. clean-deploy activation/provenance gaps;
5. third-party availability hardening;
6. test-suite evidence and unrelated harness failures.

State exploit preconditions and current reachability evidence without reproducing secrets.