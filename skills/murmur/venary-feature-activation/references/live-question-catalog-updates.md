# Live Discord application question-catalog updates

Use this reference for bounded edits to an already-live Venary Discord application questionnaire. It is a reusable procedure, not a one-session transcript.

## Candidate and rollback

1. Read the exact live application definitions and ordered question rows.
2. Snapshot definitions and prompts only. Exclude submissions, answers, user IDs, and other applicant payloads. Keep the snapshot as the rollback artifact.
3. Create a successor configuration and immutable pin containing the exact new prompt, required/max-length policy, anchor question, insertion position, preserved-order rule, base snapshot, rollback path, and digest.
4. Run an independent read-only verifier against the exact candidate. It must check the expected slugs, counts, duplicate absence, exact prompt/order preservation, and forbidden-data absence.

## Safe live effect

Before any retry after a timeout, approval block, or missing result, read back live counts, prompt identity, and the audit trail. A missing transport result does not prove rollback; never blindly rerun a state-changing command.

Apply the candidate in one transaction:

- lock the target application rows;
- assert the live pre-state exactly matches the snapshot;
- shift later `sort_order` values;
- insert the new question;
- write sanitized actor/action/digest/count metadata to the audit table;
- abort on drift, duplicate prompt, missing anchor, or unexpected shift count.

The Venary application schema stores `enabled` as an integer flag. Use `enabled = 1` in PostgreSQL/SQLite-compatible probes rather than a boolean predicate.

## Fresh verification and reporting

Run a separate live read-only verifier that compares every prompt, required flag, max length, and order against the successor candidate. Report the complete order from live read-back, not from memory or a stale candidate file. Record before/after counts, exact insertion positions, audit-row count, candidate digest, verifier paths, submission status counts, and whether any real applicant path was exercised.

If the runtime resolves questions from the database at interaction time, a database-only catalog edit does not require a service restart. Verify the actual lookup path before relying on that no-restart boundary. Never create a synthetic submission or send a real applicant a test DM merely to close an evidence gap.
