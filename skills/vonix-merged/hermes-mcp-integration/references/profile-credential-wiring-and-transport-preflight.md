# Profile credential and stdio transport preflight

Use this reference when a local/stdio MCP connects in one Hermes profile but fails in another.

## 1. Metadata-only diagnosis

Inspect each profile's parsed MCP entry and resolved environment metadata without printing values:

- command basename and argument count/path class;
- enabled state and typed `tools.include` count;
- environment key names, presence, parsed type, placeholder state, and bounded value length;
- protected `.env` file presence, owner, mode, and size only.

A value that remains literally `${NAME}` after interpolation, or an absent protected key, is a profile setup defect. Do not classify it as an MCP implementation failure until the exact profile process has a valid approved configuration.

Example safe result shape:

```text
profile=default key=PTERODACTYL_CLIENT_API_KEY present=true placeholder=true length=29
profile=venix   key=PTERODACTYL_CLIENT_API_KEY present=true placeholder=false length=48
```

Never emit the value, raw `.env` line, resolved URL, command environment, or shell snapshot.

## 2. Temporary diagnostic injection

If an already-approved credential exists in a different profile, and the owner has authorized a bounded diagnostic, inject it only into a short-lived probe process. Do not write the target profile yet. Use the exact target profile command/config and perform only:

1. MCP `initialize`;
2. MCP `list_tools`;
3. a local read-only capability call whose contract guarantees no upstream request.

Capture only pass/fail, tool count, parsed envelope status, `freshness`, `upstream_calls`, and `remote_bytes`. Suppress child stdout/stderr when it may contain secrets, signed URLs, or startup configuration. A passing temporary probe proves the target profile's source/transport is usable with correct credentials; it does not authorize persistent credential sharing.

## 3. Protected persistent wiring

Credential copying/sharing is a separate protected effect. Obtain explicit owner authority before changing the target profile. Then:

1. Back up the exact target `.env` before mutation to a root-only path; retain mode/owner and verify the backup exists.
2. Extract only the intended assignment from the approved source. Never copy an entire profile `.env`.
3. Build the target content in memory and atomically replace the target on the same filesystem. Preserve restrictive mode (`0600`) and owner/group; fsync the file and parent directory where practical.
4. Do not place the value in argv, logs, reports, command output, or chat.
5. Read back only safe metadata: key present, placeholder false, mode/owner, backup path, and changed-file size.

If the target already contains the key, fail closed rather than creating duplicates or silently replacing it. If the source assignment is missing or ambiguous, stop and ask for an approved credential source.

## 4. Fresh verification

Run from an independent operator shell when possible:

- `hermes mcp test <name>` for `initialize`/`list_tools`;
- a direct bounded MCP call to the local capability/report tool;
- profile `hermes mcp list` and typed selected-tool read-back.

Require the safe read-only result to show `ok=true`, local freshness, and zero upstream calls/remote bytes when promised by the tool contract. Keep standalone subprocess proof separate from gateway-process activation; an already-running gateway may retain stale environment/config until its separately authorized lifecycle boundary.

## 5. Evidence record

Record:

- profile and MCP name;
- exact non-secret config paths changed;
- backup path and mode/owner;
- placeholder-before/after metadata;
- initialize/list-tools result and discovered count;
- safe read-only result summary;
- whether any upstream/panel/Minecraft call occurred;
- service-control action performed or explicitly withheld;
- rollback action: restore the protected `.env` backup, then use a separately authorized gateway reconnect if needed.

## Pitfalls

- Identical YAML placeholders do not prove identical profile secrets.
- Do not fix a missing credential by copying all of another profile's `.env`.
- Do not persist a credential merely because candidate acceptance or source deployment was approved.
- Do not expose resolved values while debugging interpolation.
- Do not treat a clean standalone MCP probe as proof that a running gateway loaded the new environment.
- Do not contact the panel to diagnose a transport/configuration failure when initialize/list-tools and a local capability call are sufficient.
