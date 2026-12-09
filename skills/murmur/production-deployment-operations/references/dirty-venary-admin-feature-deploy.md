# Dirty-tree Venary admin feature deployment

Use this reference when an accepted Venary admin/backend candidate must be activated while the service runs directly from a dirty editable tree and the accepted static build may already be in the nginx-served root.

## Owner authority and residuals

A direct owner instruction to deploy is effect authority for the named candidate, but it does not make the tree clean or create a missing rollback. Re-read the accepted pin and independent verdict immediately before mutation. If restart reloads the existing editable tree, record that as a whole-runtime residual. If the exact pre-candidate backend files were not retained, record `exact_pre_candidate_source_unavailable`; never reconstruct them from `HEAD` when unrelated dirty changes predated the candidate.

## Static-admin-only repair boundary

When the live-gap diagnosis identifies a stale or missing Admin UI artifact while backend code is already active, bind the repair to the static `dist` tree only. Do not copy the candidate source tree, dirty repository, backend files, migrations, or runtime data into production.

Build outside the served root, archive and verify the pre-build `dist` before producing the candidate, and reuse an already verified lockfile-compatible dependency tree when a fresh install is unnecessary. Keep generated dependency/history directories out of the candidate manifest; only the build inputs and final static artifact belong in the pin.

Treat unconditional UI permission bypasses such as `|| true` in mutation-control expressions as an independent-review blocker unless the backend authorization contract explicitly proves the controls are safe. Route labels or bundle markers prove presence only; require the exact fingerprinted asset hash from the active root and the public edge after the swap.

If the named independent verifier returns no complete exact-identity verdict after its route probe and one compact retry, stop at `BLOCKED`. Continue only after an explicit waiver bound to that exact pin and static scope; a waiver authorizes the bounded effect but does not convert the candidate into Hermes acceptance.

## Safe activation sequence

1. Verify the exact accepted source manifest and generated build manifest against the live working tree. Reject stale or scope-mismatched hashes.
2. Before database mutation, create a root-only, mode-0600 PostgreSQL custom-format dump using protected environment variables mapped to `PGHOST`, `PGPORT`, `PGUSER`, `PGPASSWORD`, and `PGDATABASE`. Do not place the DSN or password in argv, logs, or the effect record. Run `pg_restore --list` and retain a checksum.
3. Before any static build or swap, archive the complete active `dist` tree and verify the archive. If the accepted dist is already active, do not rebuild in place and do not swap unnecessarily; the archive is still mandatory.
4. Run `systemd-analyze verify` and `nginx -t` before activation. Treat pre-existing warnings separately from new failures.
5. Let the service's canonical process-boot migration runner apply the migration. Restart only after backup and exact-path gates pass.
6. Verify a fresh service PID/start time, `active/running`, restart count, startup database-ready signal, and absence of startup/migration errors.
7. Read back the exact migration ledger entry, target tables/columns, safe configuration row counts, and token-table invariants. For policy-driven features, also query active rows and verify the requested default values; a migration ledger row or added column alone does not prove existing active configuration was normalized.
8. Resolve the backend route prefix from the live application mount before probing it; do not infer `/api/<product>` from the frontend page path. Probe the exact feature routes and treat an expected unauthenticated `401` as route-presence/protection evidence, while `404` means the route or mount is wrong and must be investigated.
9. Verify the public path: admin root and feature route status, candidate fingerprinted JS/CSS asset fetched with `curl --compressed`, and exact SHA-256 equality between the public asset and active candidate file. Verify unchanged security headers.
10. Verify protected unauthenticated route behavior for configuration, token issuance, and chat. Expected protection is a JSON `401`; do not use an unauthenticated response as proof of authenticated feature success.
10. If no owner admin session is available, mark Support Token issuance and provider chat as unexercised. Do not request or print credentials. If no browser is available, mark visual inspection unavailable rather than claiming it passed.
11. Write a durable effect record containing candidate/pin identity, owner authority, backup paths/checksums, service identity, migration read-back, public probes, withheld credential/config effects, authenticated-path residuals, and rollback limitations. Retain rollback material until explicit cleanup authority.

## Evidence interpretation

- Process active is not candidate activation; require fresh PID plus startup and path evidence.
- HTTP 200 is not feature health; pair it with exact public asset identity and protected-route behavior.
- A candidate copy made after source edits is preservation, not pre-candidate rollback.
- An unauthenticated `401` proves route protection/presence only, not Support Token ownership, expiry, revocation, or provider completion.
- A successful `pg_restore --list` proves archive readability, not a restore drill.
