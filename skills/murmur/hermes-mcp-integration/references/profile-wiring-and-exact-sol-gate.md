# MCP profile wiring and exact-verifier gate

Use this runbook for a local or admin MCP candidate before claiming it is ready for Hermes sessions.

## Candidate review gate

1. Bind the exact candidate files and pin/digest.
2. Search durable evidence for a complete Sol verdict naming that exact pin and candidate. Unrelated Sol results, prior-session prose, worker self-reports, test output, and a model/provider catalog do not count.
3. If exact Sol evidence is absent, stop with `E-SOL-PREFLIGHT`; do not wire or activate the candidate as reviewed.
4. Run Sol through the approved Routera/Codex path as read-only with a durable structured output containing `ACCEPT`, `REJECT`, or `BLOCKED`, exact candidate identity, evidence, unresolved items, and `mutations_made=false`.

## Hermes wiring gate

Verify the active profile, not a backup or another profile:

- Inspect `/root/.hermes/config.yaml` structurally and confirm `mcp_servers.<name>` exists.
- Use a stdio entry whose command and args point to the candidate entrypoint.
- Keep the admin credential out of YAML values. Use an approved secret/environment reference or owner-managed secret source; never print or read the credential value.
- Ensure the runtime secret source is durable across gateway/session restart. A key present only in the current shell is not setup evidence.
- Confirm `mcp` SDK availability before activation.
- Use `hermes mcp test <name>` and read back live tool discovery. Source presence and offline handshake are not activation evidence.

## Read-only live verification

After a fresh initialized session, confirm the discovered names and schemas, then make one authenticated read-only call. For Discord management, prefer status/channels/roles/audit reads. Do not test sends, DMs, moderation, deletes, configuration writes, publishing, or restarts as part of setup verification.

## Common false claims

- “Sol reviewed it” when Sol reviewed a different project, pin, or earlier candidate.
- “Configured” when the source exists but the active Hermes profile has no `mcp_servers` entry.
- “Persistent” when the PAT exists only in the current process environment.
- “Live” when only an offline handshake or unauthenticated `401` route probe passed.

Keep credential rotation reminders separate from the MCP candidate verdict; a reminder does not substitute for rotation evidence or authorize credential mutation.
