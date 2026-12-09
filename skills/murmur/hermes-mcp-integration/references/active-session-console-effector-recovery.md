# Active-session console-effector recovery

## Problem shape

Hermes can have several non-equivalent tool surfaces:

- MCP source/configured tool inventory;
- a profile-specific standalone `initialize`/`tools/list` result;
- the currently running gateway/session injection.

A console effector can exist in the Venix profile or server implementation while remaining absent from Oro’s active read-only session. Treat this as a surface mismatch until proven otherwise.

## Safe recovery

1. Verify the active profile and the configured MCP server name.
2. Inspect the profile-specific tool inventory and any existing scoped helper.
3. Preserve Oro’s least-privilege default; do not add a general console effector solely for one incident.
4. Use a fallback only when it is already configured, exact-server allowlisted, owner-authorized for the requested operation, and bounded against restart/power/config/file mutations.
5. Pin identity with a fresh read-only snapshot immediately before the effect.
6. Send only the exact approved command.
7. Verify the result through an authoritative external read-back. `HTTP 204`, `sent=true`, or a helper self-report proves transport acknowledgement only.
8. Report separately whether the fallback effect was verified and whether the active gateway/session surface was actually repaired. A successful alternate route does not prove a stale session reloaded.

## Large-artifact route

For a Minecraft heap dump or other large read-only artifact, preserve the remote file and use the configured host-key-verified SFTP route. Verify the local size, format header, and SHA-256. Analyze the exact pinned copy with a tool that has enough memory; record completion status and report paths. If a local destination is unavailable, use an independently verified local filesystem rather than guessing another remote path or deleting the source artifact.

## Owner-facing format

Use a short result-first report:

- **Result:** what was verified;
- **Evidence:** exact artifact/state read-back;
- **Limits:** what was not proven;
- **Effects:** what changed, or `NOT_PERFORMED`;
- **Owner action:** only separately authorized next effects.

Avoid long progress narration after the route is understood. Do not tell the owner to perform the operation manually until the configured profile/helper alternatives have been checked.

## Proven example

The Isle of Berk route used a pre-command identity/state gate, a scoped panel helper for `/spark heapdump`, Spark activity and file-inventory read-back, host-key-verified SFTP retrieval, SHA-256 verification, and headless Eclipse MAT parsing. The server remained running. This is a reusable route pattern, not permission to run future commands without fresh owner authority and target verification.
