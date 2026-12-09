# Production Runtime and MCP Activation Audit

Use this reference when a repository adds a tenant runtime, MCP bridge, systemd unit, native plugin, or metering hook and tests pass offline.

## Audit Goal

Prove the actual production chain, not merely that individual modules import:

`provisioning -> rendered profile/config -> installed artifact -> systemd ExecStart -> namespace/filesystem visibility -> native Hermes/plugin/MCP discovery -> authenticated control-plane routes -> side effects, audit, and metering`

Classify each link as `REAL`, `HONEST-STUB`, `NEVER-DEPLOYED`, or `BROKEN-IN-PRODUCTION`.

## High-Yield Procedure

1. Read the real service `ExecStart`, `User`, `EnvironmentFile`, `WorkingDirectory`, mount namespace, and `ExecStartPre`. Do not infer the production path from an offline harness or a README.
2. Trace provisioning output mechanically. Every generated path, account name, environment file, plugin manifest, package path, and systemd drop-in must be produced by the same resolver. Search for every literal prefix and placeholder that names the service user.
3. Inspect the installed artifact, not only repository source. For Python, check the console script, distribution metadata, editable-install marker, `.pth` files, and imported module path. An editable install rooted under an inaccessible path is a production failure even when the entrypoint is executable.
4. Compare the service namespace with all runtime dependencies. `InaccessiblePaths`, `TemporaryFileSystem`, `BindPaths`, `ProtectHome`, and `ReadOnlyPaths` can hide source trees, virtualenv dependencies, environment files, sockets, and credential stores. Verify both visibility and ownership.
5. Confirm native activation. For Hermes, prove gateway discovery loads the plugin from the tenant `HERMES_HOME`, `plugins.enabled` matches the manifest key, `register()` attaches the intended hook/middleware, and the native MCP launcher reads the rendered config. A direct import of the plugin is only an offline unit check.
6. Confirm exact MCP tool names. Native MCP names are derived from the configured server name; trust allowlists must use the actual `mcp__<server>__<tool>` spelling. Test at least one configured tool through discovery and dispatch.
7. Trace principal binding end to end. The bearer token must resolve to a tenant and scopes; every ownership lookup, credential lookup, and audit write must use that principal. Check that read scopes cannot retrieve write credentials and that request bodies cannot select another tenant.
8. Trace side effects and audit ordering. If an upstream action occurs before durable audit, audit failure cannot be reported as if the action did not happen. Identify retry/idempotency consequences and require either pre-authorization/durable intent or an explicit reconciliation contract.
9. Trace metering through the real provider call. Verify reserve/checkpoint/cancel routes are mounted, required scope is issued, the native middleware is actually loaded, and the framework's exception semantics cannot fall through to the provider. Synthetic denial responses must satisfy every provider response validator used in production.
10. Run focused offline tests, but label them honestly. They prove pure logic and assembly seams, not service startup, namespace visibility, package reachability, database auth, or native gateway behavior.

## Durable Failure Patterns

- A static self-heal drop-in uses a different service-user prefix or separator than provisioning. Because `ExecStartPre` fails before the main command, this is a tenant-wide boot DoS.
- A console entrypoint exists but its editable package or source tree is hidden by systemd. The command path passes a host shell check and fails only after namespace isolation.
- Provisioning creates a profile but not the runtime environment consumed by strict health checks. Required control-plane/model/platform variables remain unresolved or absent.
- Hermes preserves unresolved `${VAR}` placeholders. Treat unresolved placeholders as missing in required runtime code and reject them during health/startup rather than allowing late transport failures.
- A config server name and trust-gate allowlist use different names. MCP initialization succeeds but every tool call is denied.
- A read-only bearer scope can call a credential endpoint that returns a decrypted upstream key. Credential retrieval needs a narrower capability than ordinary read operations, or must remain entirely inside the server process.
- A side effect is performed before durable audit. A failed audit produces an ambiguous result and unsafe retries.
- A tested harness invokes metering or trust logic, while the real service uses `hermes gateway run` and never reaches that harness. Always grep the service `ExecStart` and trace the native hook caller.

## Evidence Standard

For each finding, provide exact `path:line` references for both ends of the broken contract, impact, and the offline test that falsely suggests coverage. Never print credential values. Report no edits when the task is review-only.
