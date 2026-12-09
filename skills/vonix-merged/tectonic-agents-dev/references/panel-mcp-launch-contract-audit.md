# Panel-MCP Launch Contract Audit

Use this reference for reviews that cross a Rust control-plane bridge, a Python MCP sidecar, tenant provisioning, Hermes configuration/plugins, and systemd or Compose deployment.

## Contract matrix

| Boundary | Verify | Common false-green signal |
|---|---|---|
| Rust registration | `lib.rs` export, `main.rs` import, router `.merge(...)` | Module tests compile while binary never mounts routes |
| Database | migration order/ledger, schema constraints, `GRANT`, `ENABLE/FORCE RLS`, `USING/WITH CHECK` | Additive column looks correct but runtime role lacks privileges |
| Auth | token hash, expiry, revocation, active tenant, scope, trust | Startup principal check treated as ongoing authorization |
| Crypto | exact AAD producer/consumer agreement and row identity | Ciphertext format appears compatible without live decrypt proof |
| Packaging | build-system metadata, dependency pin, console script, installed path | `py_compile` passes but systemd executable is absent |
| Provisioning | tenant env file, permissions, variable names, executable install, service enablement | Profile config references `${VAR}` but no producer writes the env file |
| Hermes policy | configured server key, canonical `mcp__<key>__<tool>` names, plugin manifest and enabled list | Policy allows package/display name or a legacy server key |
| Protocol | real stdio `initialize`, `notifications/initialized`, `tools/list`, tool names/schema | In-process `list_tools()` test only |
| Deployment | systemd/Compose service actually provides the selected transport | A stdio unit exists but has no client/socket/HTTP consumer |
| Evidence | live DB/RLS, revocation, upstream operation, durable audit | Source presence, mocks, or a green offline test presented as launch proof |

## Deterministic probes

Derive names from the installed Hermes runtime, never by memory:

```bash
python3 -c 'import sys; sys.path.insert(0,"/usr/local/lib/hermes-agent"); from tools.mcp_tool import mcp_prefixed_tool_name; print(mcp_prefixed_tool_name("tecton_panel","list_servers"))'
```

For local bridge URLs, test URL parsing with userinfo and host-prefix cases. A validator based on `startswith("http://127.0.0.1:")` accepts values such as `http://127.0.0.1:8088@external.example`; URL parsing then routes the request externally while the client may attach `Authorization`. Require a parsed HTTP scheme, exact loopback hostname, no username/password/query/fragment, and an explicit valid port.

## Classification rules

- **Source defect:** demonstrable from repository code, such as a wrong allowlist namespace, missing env-file producer, unsafe URL parser, missing router registration, or absent installed entrypoint.
- **Fail-closed outage:** the path denies or cannot start safely, but does not broaden access, such as a trust-gate mismatch or missing `panel:bridge` scope.
- **External blocker:** requires target-host evidence, such as actual systemd activation, real credentials, DB-backed RLS ownership, live MCP handshake, upstream panel effect, or durable audit insertion.
- **False-green check:** a readiness/test script that only inspects static artifacts or in-memory doubles while the production consumer is unproved.

## Minimum final report

Report 3–8 high-confidence findings with exact `path:line` evidence. Separate code defects from external blockers. State which tests ran and whether they exercised real MCP protocol traffic, live token revocation/expiry, RLS ownership, credential decryption, upstream operations, and durable audit. Redact all credentials and token values as `[REDACTED]`.
