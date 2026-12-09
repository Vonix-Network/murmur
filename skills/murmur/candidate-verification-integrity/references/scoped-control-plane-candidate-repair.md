# Scoped control-plane candidate repair

Reusable detail from an offline Pterodactyl MCP successor repair. This is a candidate-building and verification aid; it does not authorize deployment or live effects.

## Candidate construction

1. Copy the deployed source into a disjoint candidate directory before editing. Preserve mode/timestamps and do not rebuild from a stale branch.
2. Inventory all tools and functions with `server_id`, including internal helpers. A policy gate that covers only uploads/backups is incomplete if info, list, power, console, database, or utilization paths remain ungated.
3. Put `_server_allowlisted(server_id)` before context access, filesystem work, signed-URL work, and requests. Guard internal post-upload verification helpers too, because they are server-scoped network paths.
4. For list endpoints without a `server_id`, resolve policy first and filter returned records by exact identifier/UUID/ID. Do not return nonmatching records.
5. Keep the policy matrix explicit:
   - env unset: wildcard allow;
   - env exactly `*`: wildcard allow;
   - env empty or whitespace-only: deny;
   - comma-separated exact values: allow only matching IDs after trimming.
6. For unsafe legacy tools that must remain discoverable for compatibility, hard-block at function entry. Do not touch the context or interpolate any argument; this prevents password-bearing data from entering requests, logs, or errors.

## Focused offline probes

Use a fake client that raises if called, then invoke every denied server-scoped tool with a nonmatching ID. Assert `PermissionError`; this proves the guard runs before network access. Separately test list filtering with synthetic records and an exact allowlist. Also test:

- unsafe path/name rejection;
- secret, bearer, signed-URL, and JWT redaction;
- hard-blocked dangerous tool with a synthetic password and captured stdout/stderr;
- AST/source assertions that the hard-block body contains no request or POST;
- tool count and names preserved from the deployed baseline;
- `py_compile` and the complete probe script with exit code 0.

## Candidate evidence

Record complete SHA-256, byte count, line count, mode, UID/GID for every candidate artifact, including tests and report. Record exact changed paths, the deployed baseline hash, commands and exit codes, the negative-case matrix, retained safeguards, and unresolved blockers. Explicitly state that credentials, network, deployment, restart, live config, commit, push, publish, and panel mutations were not used when those are part of scope.

## Acceptance boundary

Passing local probes establishes candidate behavior only. It does not prove live profile activation, panel compatibility, or acceptance. Independent verification must rerun the gates against the exact candidate hash, and deployment/effect authority remains separate.
