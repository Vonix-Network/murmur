# Public MCP wrapper and edge gates

Use this reference when a local stdio MCP must become consumable by a desktop client through Streamable HTTP or an authenticated public hostname.

## Boundary model

```text
external client
  -> TLS/CDN edge
  -> exact reverse-proxy path
  -> bearer-auth HTTP wrapper
  -> separate MCP process
  -> existing stdio MCP implementation
  -> upstream panel/API
```

The external client cannot borrow Hermes' active stdio session. The wrapper is a separate process and must have a narrower surface than the local operator route.

## Wrapper construction

- Bind loopback only; let the reverse proxy own public TLS and hostname routing.
- Set the MCP Streamable HTTP path explicitly (for example `/ptero`) and keep host/origin validation strict.
- Authenticate every HTTP request with a protected bearer-token file. Reject missing, malformed, or wrong tokens before MCP handling.
- Load the upstream client credential from a protected file/systemd credential. Strip inherited admin, upload, SFTP, and direct-key environment variables before importing the source.
- Require an exact non-wildcard server-ID set at startup and reject any tool argument requesting an ID outside that set.
- Require the exact reviewed source inventory. A source tool added later is not silently public.

## Surface pruning

`tools/list` is not the complete metadata surface. Review and gate all of these independently:

- `tools/list`: prune to a named allowlist.
- `resources/list`: remove configuration/help resources unless explicitly reviewed.
- `prompts/list`: remove operational prompts unless explicitly reviewed.
- Capability or diagnostics tools: filter disabled tool names and remove disabled-lane fields before returning their JSON. Otherwise a public read-only call can disclose Application API, upload, SFTP, or internal feature details even when those tools are absent from `tools/list`.

A useful negative probe recursively searches the serialized capability result for every disabled source-tool name and checks that resources/prompts are empty.

## Candidate and runtime gates

Before pinning:

1. Stop candidate test processes and builds.
2. Compile with `PYTHONDONTWRITEBYTECODE=1` or use an equivalent no-bytecode method.
3. Compare a complete runtime lock against the live virtualenv and run dependency consistency checks.
4. Recompute every candidate hash with `sha256sum`; never hand-type a digest.
5. Scan the candidate root for `__pycache__`, `.pyc`, symlinks, temporary files, and credential literals.
6. Freeze the manifest and pin. Any material repair creates a successor pin.

The parent protocol gate should exercise missing/invalid auth, `initialize`, `tools/list`, `resources/list`, `prompts/list`, a bounded read-only capability call, and an excluded-server request. A loopback handshake is transport evidence, not public activation evidence.

## Reverse-proxy gates

Use a deny-by-default exact location for the MCP path. Forward `Authorization` explicitly and preserve the Streamable HTTP connection semantics. Disable proxy buffering, cache, and request buffering; set a bounded body limit; rate-limit restored client addresses; and include the provider's maintained real-IP ranges. Test both the isolated candidate aggregate configuration and the live aggregate configuration before reload. Existing host-wide deprecation warnings are not a reason to change unrelated vhosts.

## Supervisor/effect boundary

Acceptance is separate from deployment. Before a live swap, verify the named supervisor's control path. If PID 1 is systemd but the private bus is unreachable, stop at the verified stage boundary. Do not manually spawn a durable replacement, signal nginx directly, create credentials/users, or install only part of the candidate outside the supervisor. Record the accepted pin, preflight state, exact blocker, rollback path, and `effects: NOT_PERFORMED`.

After activation, verify independently:

- service user, unit, PID/start time, and locked runtime;
- loopback authenticated initialize and tool discovery;
- public missing/invalid auth rejection;
- public initialize, tool/resource/prompt listings, and one safe read-only call;
- exact public endpoint and path matrix through the real edge;
- no Pterodactyl mutation during verification.

## Antigravity/client handoff

A remote MCP URL is only the transport address. The client learns tool names, descriptions, and typed arguments through MCP initialization and `tools/list`. Configure the endpoint separately from its per-tool approval/allowlist, keep approvals in Ask mode initially, and deliver the bearer credential through a secure local channel—not chat, manifests, or logs.
