<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Brief skeleton

```text
Mission: one observable outcome.
Ticket/pin: immutable ticket ID, pin path, pin digest.
Role: implementer or read-only verifier.
Own: exact files/modules.
Do not touch: sibling ownership, secrets, live systems, effects.
Inputs: source-located facts and artifact paths.
Requirements: R1...Rn mapped to gates G1...Gn.
Output: packet path and exact schema.
Failure: blocked/needs_escalation; do not guess forward.
Budget: max turns/tools/time and STOP-AT.
Authority: allowed reads/writes/checks; forbidden effects.
```

Workers distinguish observed facts, inferences, unknowns, and decisions. Previous worker prose is not a source of truth.

### Delegation mechanics: probe, pin, rescue, monitor

Depth for `agent-delegation`. Everything here is conditional — load it when running a
fan-out, rescuing a dead lane, or pinning a model.
