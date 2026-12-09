# Pterodactyl MCP v4 Sol verification notes

Reusable evidence pattern from an exact pinned, read-only candidate review.

## Required identity checks

- Recompute raw SHA-256 for every declared artifact; do not trust a report's embedded values.
- Check the report's canonical/self-digest independently using its stated omission and serialization rules.
- Treat a raw report-hash mismatch or canonical self-digest mismatch as an acceptance blocker even when source/tests pass.
- Enumerate the candidate root before and after all probes. The acceptance root must contain exactly its declared artifacts; redirect Python bytecode with `PYTHONPYCACHEPREFIX` or disable it with `PYTHONDONTWRITEBYTECODE=1`.
- If a required literal provenance comparison cannot be performed (for example, deployed source exists but deployed tests do not), record the missing evidence explicitly. A proxy comparison must remain labeled as a proxy.

## Fresh probe matrix

For Pterodactyl MCP candidates, independently run:

1. AST inventory of `@mcp.tool` functions and exact count/names.
2. Body-only AST ordering: for every `server_id` tool, `_server_allowlisted` must occur before `_make_request`, `.post`, or `.stream`; include internal post-effect helpers such as `_remote_file_entry`.
3. Fake-client negative probes proving denied IDs cannot reach network.
4. Allowlist truth table: unset and `*` wildcard allow; explicit empty, whitespace-only, tab-only, or comma-empty values deny; explicit IDs filter by identifier/UUID/ID.
5. Application-list metadata: explicit filtering must not expose upstream page/total values; wildcard/unset behavior must preserve expected pagination metadata.
6. `app_create_user` must raise a constant hard-block error without inspecting arguments, context, credentials, logging, interpolation, or network calls.
7. Path/name traversal, NUL, signed HTTPS URL, redaction, read/write/upload size, batch-count, and dry-run checks.
8. Local upload roots must reject leading/trailing/repeated/whitespace-only components before any `Path.resolve`; unset roots fail closed.
9. Fresh syntax and offline tests against the exact candidate with bytecode outside the root.

## Verdict discipline

Return `BLOCKED`, not `ACCEPT`, when exact report identity or required provenance evidence is missing. Preserve effect authority as withheld. A clean implementation gate does not override an invalid candidate packet.
