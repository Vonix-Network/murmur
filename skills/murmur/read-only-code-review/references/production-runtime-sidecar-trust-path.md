# Production Runtime Sidecar Trust-Path Review

Use this reference when a control plane, tenant runtime, plugin system, or MCP sidecar is reviewed as an end-to-end production trust path.

## Capability Matrix

Create one row per credential or principal capability:

| Capability | Minted by | Checked by | Allows | Freshness |
|---|---|---|---|---|
| tenant identity | token extractor | `/agent/me` / request auth | identifies tenant | expiry, revoke, status |
| bridge credential | token scope | credential route | decrypts reusable upstream key | request-time scope |
| read | action scope | service policy | owned-server reads | request-time scope |
| act | action scope + trust | service policy | power mutation | request-time scope + current trust |
| audit | bridge scope | audit route | durable audit write | request-time scope |

A design is incomplete when the token issuer can mint only one scope but the downstream chain requires multiple non-equivalent scopes. Do not infer that `panel:bridge` implies `panel:read`, or that credential retrieval implies operational authority, unless the code explicitly implements that relationship.

## Generated Namespace Probe

For MCP tools, inspect the installed runtime helper instead of guessing from package names. The usual shape is:

```python
from tools.mcp_tool import mcp_prefixed_tool_name
print(mcp_prefixed_tool_name("<config-key>", "<tool>"))
```

Then call the production policy function with the computed name and with any legacy/package-derived name. Record both results. A config key such as `tecton_panel` produces `mcp__tecton_panel__get_server_info`; an allowlist containing `mcp__mcpanel__get_server_info` does not authorize it.

## Long-Lived Principal Check

Search for the first resolution of:

- bearer token and tenant id
- trust/status
- ownership allowlist
- decrypted credential
- policy/config snapshot

Then follow whether the result is captured in closures or service fields. If a stdio/server process resolves once at startup and serves indefinitely, test the consequences of token expiry, revocation, tenant suspension, trust downgrade, ownership change, and credential rotation. A startup `/agent/me` check proves startup identity only; it does not prove per-operation freshness.

## Production-vs-Development Assembly

Inventory every constructor and entrypoint:

- production systemd/container `ExecStart`
- package console script
- MCP stdio entrypoint
- local HTTP/FastAPI app
- in-memory token resolver
- in-memory audit sink
- deny-all fallback
- shared/global credential fallback

For each fallback, prove whether it is unreachable in the deployed path. A development constructor may be correctly fail-closed yet still indicate an unproven production path if readiness checks do not instantiate the production constructor.

## Evidence Classification

Separate outcomes into:

- **Verified defect:** source/config behavior is reproducible offline or by deterministic execution.
- **External blocker:** required deployment state is absent, such as no provisioned tenant runtime, no real environment file, no live DB-backed resolver, or no third-party E2E proof.
- **Coverage gap:** tests pass but do not exercise the production route, long-lived lifecycle, or integration boundary.

Never convert an external blocker into a fabricated pass or a source finding. Report the exact readiness output and the gate that remains unproven.

## Minimal Validation Set

1. Run focused unit tests for sidecar policy, auth, ownership, credential, and metering code.
2. Run syntax/type/build validation for every language in the trust path.
3. Execute the generated namespace probe against the actual policy.
4. Run the repository readiness script and preserve pass/fail/blocked counts.
5. Verify the deployed entrypoint and package script agree.
6. Redact all credential values in notes and findings.
