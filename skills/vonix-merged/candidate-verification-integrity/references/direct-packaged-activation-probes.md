# Direct packaged activation probes

Use this reference when a packaged Minecraft runtime reaches loader/server readiness but expected mod log markers are absent, or when a reviewer classifies activation from logs alone.

## Why log absence is insufficient

A shaded or mismatched SLF4J binding can route an application logger to a no-op implementation while the mod is still loaded and functioning. Conversely, a loader discovery line proves only discovery, not lifecycle activation. Treat these as separate evidence questions:

- **Discovery:** the exact artifact is found and listed by the loader.
- **Initialization:** the mod entrypoint/lifecycle code executes.
- **User path:** a real command/event/endpoint owned by the mod works.
- **Persistence/side effect:** the mod creates or updates its expected disposable config/database/output.
- **Shutdown:** the process stops cleanly and releases resources.

## Reusable probe recipe

1. Freeze the exact artifact path and SHA-256. Use a fresh disposable runtime directory and an isolated temporary directory.
2. Start the packaged server with the required Java/toolchain and exact loader cell. Record the loader discovery lines and server `Done`/readiness line.
3. Exercise a real mod-owned path, preferably the smallest deterministic command or endpoint already present in source. For a command, send it through the server console rather than merely grepping source or logs.
4. Capture the command response or functional result, and inspect only the disposable runtime for expected config/database/output creation. Do not treat generic world creation as mod activation.
5. Stop through the bounded test harness, then require exit `0`, no fatal/linkage/mixin markers, no residual process, released port, and cleanup of the disposable runtime.
6. Persist a structured result containing artifact hash, command sent/recognized/result, readiness, side-effect checks, exit status, fatal markers, port state, residual process state, and cleanup status.

## Evidence handling

- A direct functional probe can clear a log-observability blocker without changing source, but it changes the acceptance-relevant evidence set. Recompute the parent ledger/snapshot and invalidate any verifier brief or verdict that did not inspect the new probe.
- Issue a fresh exact-candidate verifier brief and fresh independent verdict after that evidence change. Do not patch an old verdict, silently reinterpret its blocker, or reuse a prior review because the candidate tree is unchanged.
- Keep the original blocked review as superseded provenance. The new verifier must inspect the exact probe path and hash.
- Report the distinction explicitly: “application log marker absent; direct user-path probe passed,” not “the old failure was ignored.”

## Minimal structured result

```json
{
  "artifact_sha256": "<exact hash>",
  "mod_discovered": true,
  "ready": true,
  "command_sent": true,
  "command_recognized": true,
  "functional_result": "<sanitized response>",
  "config_created": true,
  "database_created": true,
  "exit": 0,
  "fatal_markers": [],
  "residual_processes": [],
  "port_released": true,
  "cleanup": true,
  "runtime_gate": "PASS"
}
```

Never preserve credentials, raw protected payloads, or unrelated runtime data in the probe result.
