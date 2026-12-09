# Sidecar-Bridge Adversarial Probe Matrix

Use this reference for a Python MCP sidecar backed by a Rust/Axum control-plane bridge.

## URL and bearer probes

Test every control-plane or upstream base URL structurally before attaching a bearer:

- `http://127.0.0.1:PORT@external.example`
- `http://localhost:PORT@external.example`
- host-prefix/suffix variants such as `localhost.evil.example`
- unexpected ports, query, fragment, userinfo, IPv6, mapped IPv4
- public DNS validation followed by a changed DNS answer at connect time
- local 3xx redirect to an external or private destination

Required properties: parse with a URL parser, reject userinfo and unexpected fields, disable redirects unless each hop is revalidated, and pin or otherwise constrain the connection-time address while preserving TLS hostname verification.

## Capability matrix

For each bearer scope, record:

| Capability | Required scope/trust | Returns reusable secret? | Freshness |
|---|---|---:|---|
| principal lookup | token validity + active tenant | no | every request |
| owned-target lookup | bridge/read | no | every operation |
| credential retrieval | bridge or narrower dedicated capability | yes | every operation + active credential |
| read operation | read, or explicit bridge implication | no | every operation |
| act operation | act + current trust | no | immediately before effect |
| audit write | dedicated audit capability or server-internal | no | bound to effect |

A credential-returning route must be reviewed independently. A sidecar's read/act gate does not protect a bearer that can directly fetch and reuse the upstream credential.

## Upstream ownership probes

Create two tenants and two valid upstream identifiers. Verify that:

1. A tenant cannot attach an attacker-chosen valid upstream ID to a local row and thereby allow-list it.
2. A valid local RLS row is not treated as proof of upstream ownership.
3. Ownership comes from a trusted credential-bound inventory, verified upstream lookup, or equivalent authoritative binding.
4. Cross-tenant and unknown-target deny events remain auditable without requiring the target to be currently owned.

## Audit integrity probes

Submit caller-controlled actor/tool/target/decision/detail values, including nested secret-shaped fields and oversized/deep JSON. Verify:

- actor, tool, decision, tenant, and effect status are server-derived or closed-enum validated;
- `allow`/`queued` records require a server-side operation receipt, nonce, or operation-handler insertion;
- replaying the same request cannot manufacture additional successful outcomes;
- audit storage is append-only for the application role, with no UPDATE/DELETE grants;
- recursive redaction is enforced at the final persistence boundary, not only in the sidecar;
- denial evidence for unknown or cross-tenant targets is retained.

## AAD and credential lifecycle

Tenant-plus-kind AAD blocks cross-tenant swaps but not same-tenant substitution between multiple rows of the same kind. Include the connection/resource UUID in AAD and decrypt by that UUID. Test pending/error/disconnected/newer credentials, deletion, rotation, and deterministic selection. Never select a reusable credential solely by newest timestamp without an active-state check.

## Runtime namespace and freshness

Compute MCP names from the actual configured server key using the installed runtime helper, for example `mcp__<config-key>__<tool>`. Compare that exact name with the trust-gate allow-list and any legacy alias. A mismatch is a fail-closed production outage; an unintended alias is a possible bypass.

For long-lived processes, mutate state between calls: revoke/expire the bearer, suspend the tenant, downgrade trust, remove target ownership, rotate/delete the credential. The second operation must be denied before the upstream client is touched.

## Evidence classification

Separate:

- reachable security defects;
- fail-closed production outages;
- consistency/observability defects;
- offline-test gaps and external launch blockers.

Record exact `path:line` evidence. Do not claim live RLS, durable audit, real MCP initialize/list-tools, credential decryption, or upstream effect proof from in-memory unit tests alone.
