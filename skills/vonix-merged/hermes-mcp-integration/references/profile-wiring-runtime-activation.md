# Profile wiring and runtime activation closure

Use this reference when a local/stdio MCP candidate is already accepted and the work crosses into Hermes profile registration or gateway-owned runtime activation.

## Freeze and scope

1. Bind the exact accepted candidate ID, source hash, requirements hash, changed paths, and independent verdict before mutation.
2. Back up the live MCP source and every affected profile config into a restrictive, timestamped rollback directory. Read back backup existence, sizes, and hashes without exposing environment values.
3. Keep the intended delta literal: source replacement plus named `tools.include` paths only. Reject unrelated provider, endpoint, environment, allowlist, tool-exclusion, or gateway changes.

## Typed profile configuration

List-valued Hermes settings are structured data. Do **not** pass JSON/YAML list syntax through scalar-only `hermes config set`; it can persist the whole list as a string and silently break runtime selection.

Use Hermes' native structured MCP writer when available (for example, the catalog helper that persists `tools.include`), or perform a narrowly scoped YAML edit with a typed-list read-back. Then verify:

- the parsed value is a list, not a string;
- selected counts match the intended profile;
- only the expected `mcp_servers.<name>.tools.include` paths differ from the backup;
- config checks pass for every affected profile.

## Fresh runtime matrix

For every affected profile/server, separately run:

1. `hermes ... mcp list` for configured/selected inventory;
2. `hermes ... mcp test <name>` for fresh `initialize`/`list-tools` transport proof;
3. one bounded safe read-only call, preferably a local capability/metadata tool that explicitly reports zero upstream calls and zero remote bytes when that is its contract.

Record each server independently. A passing Venix lane does not close a failing default lane. A local capability call proves only local handler behavior; it does not prove panel reachability, user-path health, or gateway activation. A standalone `mcp test` proves a fresh child process, not that an already-running gateway child loaded new source/config.

## Gateway ownership boundary

A gateway process must not restart or stop its own service from inside the gateway-owned execution tree; the safety guard may block the command or the gateway may terminate its child before completion. Use a separately launched operator shell for a separately authorized service effect. If an effect command is interrupted or orphan-recovered, treat its outcome as unknown and inspect fresh post-effect state before any retry; never blindly replay the restart.

Keep service activation separate from MCP source/config deployment. If activation lineage cannot be proven, report `runtime activation unproven` rather than upgrading source presence, config selection, or standalone probes into a live gateway claim.

## Stdio protocol gate

MCP stdio stdout is a JSON-RPC protocol stream. Startup banners, panel URLs, readiness text, tracebacks, or logging printed to stdout can produce parser errors and connection closure. Keep diagnostics on stderr or behind a non-stdio mode. Test the exact configured command, not just an imported module, and treat any profile-specific connection closure as a blocker until explained. Do not patch an accepted candidate in place: issue a successor identity, rerun parent gates, and obtain fresh independent review.

## Rollback and reporting

Retain the pre-deploy source/config backup until owner acceptance. Report:

- disposition per profile/server;
- exact source/config hashes and changed paths;
- independent candidate verdict;
- selected and discovered tool counts;
- fresh initialize/list-tools and safe read-only-call results;
- transport/protocol blockers and unavailable activation evidence;
- exact rollback directory and effect authority still withheld.

Never describe a partial profile matrix as a complete MCP deployment, and never claim panel, Minecraft, storage, world, or chunk effects when only transport/read-only probes ran.
