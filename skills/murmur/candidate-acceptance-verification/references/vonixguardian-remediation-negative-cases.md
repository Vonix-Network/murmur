# VonixGuardian remediation negative cases

Reusable evidence from the multi-loader rollback/query/queue remediation review. Keep this as a test-design reference; do not treat the historical candidate as accepted.

## Candidate identity

- Hash the complete dirty tree, including untracked source and test files.
- Compare the live status path set with the pin using symmetric difference.
- Pin build artifacts separately or rebuild them in the verifier. Source pinning does not bind jars produced before or outside the verifier run.

## Focused negative cases

1. **Queue pause/shutdown race** — stop or interrupt while the worker owns a local batch outside the input ring. Assert every action is flushed or durably quarantined before the worker exits. A test that passes on rerun after one failure remains a race defect until the ownership boundary is fixed.
2. **Direct command ingress** — construct a `COMMAND` action directly and submit through every public action entry point, not only `submitCommand` or `ActionBuilder`. Assert sensitive arguments never reach queue, DAO, audit log, or replay storage.
3. **Permission/page alignment** — interleave denied and allowed rows across raw DAO pages. Assert visible totals, returned rows, and next-page offsets describe one identical filtered population; denied rows must not consume visible page slots.
4. **Default/cap ordering** — omit a rollback radius so the default is injected, then configure a cap below that default. Assert the effective filter is rejected or clamped according to policy.
5. **Partial executor rejection** — accept one mutation batch, reject a later submission, and assert only confirmed applied IDs are marked while the audit batch remains recoverable/open.
6. **Void mutator semantics** — make the mutator return without a read-back proof. Assert the result is represented as call completion, not verified world-state success.
7. **Quarantine recovery** — exhaust sink retries, verify a durable journal record, restart, fail recovery once, then succeed and verify ACK ordering. Exercise journal truncation/partial final frame and bounded-overflow behavior. For append-repair candidates, inject a partial frame write and assert exact pre-append truncation with no active entry; inject rollback failure and assert the store is poisoned; then assert later append, `SINK_SUCCEEDED`, and `ACK` operations fail closed. Use the actual returned sequence/entry rather than assuming a failed append consumed sequence `1`.
8. **Packaging policy** — inspect each primary loader jar for metadata, nested dependency layout, service registrations, native payloads, and duplicate runtime classes. ZIP integrity and JNI symbol presence do not prove Jar-in-Jar policy compliance.

## Acceptance rule

A broad suite passing after a focused race-sensitive failure is not sufficient. Preserve rejection until the named focused case passes repeatedly on a changed candidate and the independent verifier reviews that exact pin.
