# MCP deployment without Hermes restart

Use this reference when an owner requests a local MCP source/config update but explicitly forbids restarting Hermes because active agents must remain undisturbed.

## Boundary

Treat these as separate effects:

- MCP source deployment;
- Hermes config/include-list update;
- Hermes gateway/MCP process reload;
- application or Minecraft server restart.

An owner request for the first two does not authorize either restart. Record `HERMES_RESTART_NOT_PERFORMED` and `PTERODACTYL_RESTART_NOT_PERFORMED` when applicable.

## Candidate and review

1. Copy the live MCP source and config into an isolated candidate workspace.
2. Implement the native tool with a bounded asynchronous job surface: `schedule`, `status`, and `cancel`; return a durable job ID immediately; persist redacted state; make dry-run explicit and non-effecting.
3. Run compile/import/schema checks and deterministic tests for validation, ordering, cancellation, persistence, and dry-run behavior.
4. Freeze hashes for every acceptance-relevant source, support, test, and config file.
5. If config or routing changes after a code-only review, create a successor candidate and rerun all affected gates plus one fresh independent read-only verifier. Never reuse the earlier verdict.

## Reversible deployment

1. Back up the live MCP source and Hermes config before replacement.
2. Atomically replace only the scoped MCP files.
3. Update Hermes configuration through the supported `hermes config` command, not an unmediated file edit.
4. Do not restart Hermes or the application/server under this lane.

## Verification

Run and retain:

```text
hermes config check
hermes config get <exact MCP include-list key>
hermes mcp test <server>
< MCP venv >/python -m py_compile <deployed modules>
< MCP venv >/python -c '<safe list-tools/schema probe>'
< MCP venv >/python -c '<dry-run probe asserting NOT_PERFORMED>'
```

A fresh `hermes mcp test` subprocess proves the deployed MCP can initialize and expose the tools. It does **not** prove that the already-running Hermes gateway has refreshed its in-memory tool surface. Report the activation boundary plainly: the new tools become available after a natural Hermes/MCP reload, which remains a separately authorized effect.

## Evidence report

Include the candidate manifest and verifier path, deployed hashes, backup path, config read-back, tool-discovery count/names, dry-run result, and explicit restart effects. Do not claim current-session tool availability from filesystem presence or standalone discovery alone.
