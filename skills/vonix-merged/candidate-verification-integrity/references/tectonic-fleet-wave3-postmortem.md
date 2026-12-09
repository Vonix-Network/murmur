# Tectonic fleet wave-3 verification postmortem

## Reusable pattern

For security-sensitive SQL candidates, a worker can close the visible trigger gap while leaving a privilege/ownership bypass. In the reviewed fleet candidate, Sol correctly treated all of these as one invariant:

- append-only heartbeat/certificate facts must reject UPDATE/DELETE bypasses;
- same-sequence/same-generation delete-and-reinsert must not be possible;
- revocation must permit only `NULL -> non-NULL` and must support older generations after rotation;
- a caller-settable transaction GUC is not authorization;
- a `SECURITY DEFINER` function is not enough if direct table ownership and DML remain with the migration role;
- role membership/`SET ROLE` capabilities must be inspected together with table/function ownership.

## Candidate closure sequence

1. Read the exact independent finding against the current candidate, not an older report.
2. Inspect migration ordering, role bootstrap paths, verification SQL, grants, owner changes, and all direct read/write call sites.
3. Model the attacker with the strongest account that can reach the path (`tecton_admin`, migration owner, application role), not only `tecton_app`.
4. Add append-only DELETE guards and immutable UPDATE guards.
5. Remove caller-controlled GUC authorization. Prefer a dedicated `NOLOGIN NOINHERIT NOSUPERUSER NOBYPASSRLS` owner/role boundary, or an insert-only revocation fact design if role provisioning is unavailable.
6. Ensure the legitimate revocation path can revoke an older generation after a newer certificate exists and repeated revocation is explicitly safe.
7. Revoke direct UPDATE/DELETE from the admin role, transfer fact-table/function ownership where the repository's bootstrap path supports it, and audit `WITH INHERIT`, `SET`, and `ADMIN` role membership options.
8. Add static contract checks only as supporting evidence. They must not be described as live PostgreSQL proof.
9. Run real non-live gates, regenerate a complete successor manifest after every material edit, then run fresh independent Sol verification.

## Evidence limits

- Rust substring tests can detect missing contract text but cannot prove PostgreSQL trigger execution, transaction concurrency, RLS, ownership, or role-bypass behavior.
- A green migration parse or shell check does not prove the migration applies cleanly against the repository's exact PostgreSQL 16 schema.
- A passing worker report is candidate evidence only. Parent gates and Sol must re-read the current candidate.
- Live proof remains a separate gate: migration apply/readback, direct admin bypass attempts, delete/reinsert races, old-generation revocation, repeat revocation, and concurrent writers.

## Scope and pacing lesson

A repaired candidate can still be rejected after several successful waves. Continue only for a finding reproduced against the current pin; do not run an unbounded same-lineage repair loop or treat warm-session continuity as independent evidence. Each source, migration, role bootstrap, test, or support-file edit creates a successor manifest and invalidates prior verification.

## Related source

The detailed Tectonic-specific rules are also maintained under the `vonix/tectonic-agents-dev` skill reference `references/agent-review-learnings-20260809.md`. This file records the candidate-verification lens so the generic verification workflow remains reusable.
