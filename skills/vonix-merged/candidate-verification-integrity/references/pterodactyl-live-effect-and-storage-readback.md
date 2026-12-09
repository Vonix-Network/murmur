# Pterodactyl Live Effect and Storage Read-back

Use this reference for an authorized live Minecraft JAR swap, announced restart, or preservation copy associated with a candidate. It supplements the core candidate-verification rules; it never grants effect authority.

## 1. Pin the operational boundary before effects

Record one immutable operation tuple:

- panel lane and host (`pterodactyl` vs another configured lane);
- exact `server_id`, server UUID, verified display name, current state, and target directory;
- exact candidate paths, filenames, byte sizes, SHA-256 values, and source-root allowlist;
- intended old-copy paths, warning text, restart sequence, rollback boundary, and owner effect authority.

Treat every lane as an authorization boundary. A correct server ID on the wrong panel lane is a scope failure. Never infer that a similarly named MCP tool, server, or profile is interchangeable.

## 2. Separate preflight, effect, and verification

Before a live maintenance countdown, perform fresh read-only checks for identity, state, capabilities, target directory, installed-mod/file inventory, and backup/rollback status. A console dispatch acknowledgement is not console output. If `list` returns only acknowledgement, record `player_count=unknown`; do not report zero. Owner-approved player impact may permit proceeding despite unknown count, but only after the exact effect authority is established and all artifact/read-back gates pass.

Treat worker/operator output as a candidate report. The parent must independently read back the remote file inventory and post-effect state. Never start warnings, deletion, `save-all`, kicks, or restart before the exact upload names and byte sizes are remotely confirmed.

## 3. External upload failures fail closed

A configured upload effector returning an HTTP error is an external transport blocker, not permission to switch to a guessed API endpoint, SFTP, text-file writer, shell upload, or another MCP lane. Preserve the live server unchanged and perform an independent post-failure inventory to prove that no partial file or unintended deletion occurred.

For diagnostics, return only bounded, redacted status, content type, request identifier, and body prefix. Never print signed URLs, bearer tokens, credentials, or connection strings. A response such as:

```text
HTTP 500; {"error":"An unexpected error was encountered while processing this request",
"request_id":"<redacted-safe-request-id>"}
```

is evidence of an effector/panel-side failure, not upload success. Do not repeat an unbounded retry loop. Repair the configured effector only when the defect is local and the repair is backed up, syntax-tested, and independently exercised; a local client fix that still receives panel HTTP 500 does not close the production upload gate.

## 4. Maintenance sequence only after upload acceptance

Once all exact candidates are present and read back:

1. verify only explicitly scoped old copies;
2. delete only unambiguous old copies and read back the resulting inventory;
3. send the exact owner-approved warning at each scheduled interval;
4. at zero, issue `save-all`, wait the specified interval, send a clear player kick/restart message, wait again, and use only the named non-destructive restart action;
5. independently verify fresh running/ready state, exact candidate discovery/version markers, a fresh boot completion marker, and no candidate-specific fatal/linkage/mixin failure.

If upload or remote read-back fails, none of steps 1–5 is authorized by acceptance. Keep the live server running and unchanged.

## 5. Preservation copies: byte gates before cleanup

For an authorized local-to-storage preservation copy:

- pin source and destination paths and verify the destination filesystem/capacity first;
- preserve the source until the destination is independently verified;
- a successful transfer exit code is not enough;
- compare file count and total bytes, then hash representative acceptance-relevant files and all pinned artifacts at both ends;
- compare top-level structure and classify any extra/missing files;
- an unidentified extra file, even zero bytes, blocks destructive cleanup. Preserve both copies and record the mismatch rather than deleting the source or destination residue.

When a metadata-heavy copy method is demonstrably progressing too slowly, an authorized sequential archive stream may be used as a transfer candidate. Verify the resulting tree with independent counts, byte totals, and hashes; never treat the stream's exit code alone as acceptance. Record the durable verification report at a parent-readable path.

## 6. Evidence report minimum

The durable report should include:

- exact operation tuple and owner authority/waiver;
- preflight identity/state/capability evidence;
- candidate filenames, sizes, and hashes;
- effect return values and bounded transport diagnostics;
- independent remote read-back and post-effect state;
- player-count evidence or explicit `unknown` classification;
- backup/rollback boundary;
- performed and withheld effects;
- unresolved blockers and evidence paths.

A clean operator exit, notification, progress line, or process transport status never substitutes for these read-backs.
