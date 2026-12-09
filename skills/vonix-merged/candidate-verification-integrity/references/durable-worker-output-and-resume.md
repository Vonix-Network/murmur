# Durable worker output and same-session resume

Use this reference when a worker or verifier exits cleanly without producing the required report, is interrupted/orphaned, or cannot read a large pinned packet through a tool gate.

## Required completion evidence

A valid candidate/verifier completion has all of:

- durable parent-readable structured result;
- complete schema-valid final object, not a progress/cancellation envelope;
- exact model/provider/transport and session/lineage identity;
- candidate and session-pin digests;
- artifact paths and hashes with parent read-back;
- explicit unresolved items, side effects, and next action.

`exit 0`, a progress sentence, a session notification, and transport success are not completion evidence.

## Recovery sequence

1. Inspect process state, output file, logs, session ID, workspace, candidate identity, and pin before retrying.
2. If the worker is still alive, do not start a duplicate.
3. If it ended, prefer the provider's native resume with the same session/workspace/role.
4. Ask for the missing final artifact and structured response; do not restart the survey.
5. If a large packet repeatedly triggers a tool-output or permission failure, parent-assemble an embedded sanitized context from the already-pinned artifact. Keep only hashes, facts, findings, relevant recommendations, and the required schema.
6. Disable worker filesystem/tool use for the embedded continuation. Never include credentials, private sessions, debug logs, or raw provider traces.
7. Read back and validate the artifact independently. Treat partial/missing output as `E-EVIDENCE` / no verdict.

## Independent-verifier rule

For Sol or another required independent verifier, provider errors, 4xx/5xx responses, timeouts, partial output, missing durable output, and clean transport exits without a complete structured verdict are **no verdict**. Preserve the candidate as unaccepted. Do not substitute parent checks, same-lineage review, aliases, or another model/provider that does not satisfy the pinned independence contract.

If source, scope, route, risk, or artifact identity changes, issue a successor pin before retrying. Keep the predecessor result attached for audit history but never apply it to the successor candidate.
