# Sanitized Remote Hermes Knowledge Transfer

Use when a prior/remote Hermes instance is asked to teach operations history, incident patterns, or past project knowledge.

## Risk and route

Historical-agent recall can surface private session content, host details, user data, or credential-adjacent operational facts. Classify it as at least **R3** until the packet is explicitly sanitized. Do not send the raw conversation/session history through a G0I route merely because the task is framed as "training."

1. Use an approved elevated Routera route for the witness interview.
2. Before the actual transfer, run a **non-sensitive, no-tool route probe** using the exact provider/model identifier.
3. If the selected elevated route cannot complete the probe, use another approved **same-data-class** elevated route (for example Routera Luna), not a G0I fallback.
4. Inspect provider/model structure only; never print keys, token prefixes, full `.env` content, or credential-bearing config.

## Remote access discipline

- Prefer a configured SSH host alias to a raw IP: aliases can pin user, identity file, port, and host-key behavior.
- Probe with `BatchMode=yes`, disabled password/keyboard-interactive auth, and a bounded timeout. This verifies a pre-existing key without prompting, altering credentials, or exposing key material.
- A successful SSH authentication proves transport access only. Separately verify the remote Hermes binary, active route, and the relevant session/gateway state.

## Interview contract

The witness must be read-only and output only a scrubbed packet:

- no credential values, private player data, raw environment content, full private logs, database contents, or private IPs;
- neutral incident name and normalized evidence signature;
- root cause vs rejected hypotheses;
- final mitigation vs what is merely proposed;
- user-path proof and its limits;
- rollback/blast radius;
- role ownership and suggested training target;
- confidence label: firsthand, documented, or inference.

A useful first sequence is: incident corpus → tool/evidence contracts → routine operating playbooks. Keep the same resumed interview session only after the route and data class are pinned.

## Acceptance rule

A historical witness is a **candidate source**, never acceptance evidence. Preserve the packet as unaccepted until a current source, runnable fixture, live contract, or independent review validates the claim. Treat `running`, a successful API response, a boot marker, a backup listing, a file count, or source presence as partial evidence—not user-path health.

## Common durable lessons to extract

- identity/freshness/player-state gates before lifecycle actions;
- separate panel response, process state, boot readiness, post-boot stability, and user-path proof;
- whole-tree and metadata parity before modpack acceptance;
- source/rollback preservation until destination acceptance;
- read-only diagnostic tools separate from power/files/SFTP/restore effectors;
- unknown or truncated evidence fails closed rather than being narrated as success.
