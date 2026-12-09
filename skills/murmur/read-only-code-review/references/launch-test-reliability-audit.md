# Launch Test-Coverage and Reliability Audit

Use this reference when reviewing a multi-service SaaS/control-plane repository for launch readiness. It complements the main read-only review procedure by focusing on whether tests prove production boundaries rather than merely compile or count green unit tests.

## Evidence discipline

1. Capture `git status` before and after the audit. If CI/scripts appear during the review, classify them explicitly as committed in `HEAD`, tracked-but-modified, or untracked drafts. Do not credit an untracked workflow as active CI.
2. Count test types, not only tests: pure unit, async unit, DB integration, HTTP integration, browser E2E, privileged runtime/system tests, restore drills, load/chaos.
3. Run representative quick gates where safe. Report exact pass/fail results, and distinguish a reproducible source failure from dirty caches by retrying builds from a clean archive/copy when appropriate.
4. Treat docs and historical verification reports as context, not current proof. Current runnable scripts and current tool output are the evidence.

## Boundary inventory

Map each production boundary to a proof:

- Money: checkout request contract, vendor call, signed webhook, authoritative tenant/price resolution, idempotency under concurrency/failure, entitlement downgrade, cap enforcement at the actual effector, exact ledger accounting.
- Auth: signup/login response contract, expiry/revocation, rate limiting, enumeration resistance, password reset/change, browser token/cookie model.
- Tenant/RLS: every tenant table, role/pool selection, unset GUC, pooled connection reuse, cross-tenant reads/writes, `WITH CHECK`, startup role assertion.
- Runtime: real provisioning apply, service user/home ownership, systemd/container hardening, restart/recovery, real agent/tool-gate path rather than only a stub turn.
- Dashboard: mocks disabled, real API shape and route matching, mutation failure UX, auth redirects, responsive browser flows.
- Operations: migration fresh/upgrade/second boot/failure rollback, backup restore with encrypted data and keys, readiness under dependency loss, load/chaos.

## False-positive patterns

Flag these even when scripts exit zero:

- Optional/skipped critical half is treated as success.
- A mutation response/status is ignored, followed by a read-only assertion that can pass from empty/default state.
- Broad grants or direct DB fixture writes in E2E bypass the migration/provisioning behavior under test.
- Assertions accept several status codes where one exact contract is required.
- Test returns early when a required sibling script/fixture is absent.
- Dashboard build defaults to fixtures/mocks and never exercises live request/response contracts.
- Pure helper tests claim handler/RBAC/webhook correctness without routing, extractor, DB, and transaction coverage.
- Migration verification checks only filenames/counts, not immutable checksums and schema invariants.
- Backup documentation exists without a seeded dump/restore/boot/security round trip.
- Tests depend on inherited ambient environment. Pin or clear relevant variables in the exact CI command.

## Schema classification

Do not blindly require RLS/grants on every table containing `tenant_id`. Some claim/binding or webhook tables can be intentionally admin-only. Require an executable, reviewed classification manifest:

- `tenant_rls`: app role access, enabled + forced RLS, `USING` + `WITH CHECK`.
- `global_reference`: explicitly scoped read grants and no tenant policy.
- `admin_only`: no app grants; documented reason and code path restricted to admin pool.

CI must fail on any new unclassified table. This avoids both security omissions and false-positive schema checks.

## Migration drift proof

A custom filename ledger is insufficient when applied SQL can be edited. Require one of:

- immutable historical migrations enforced by review/CI, or
- a cryptographic checksum stored in the migration ledger and verified at boot.

Test fresh apply, boot twice against the same DB, upgrade from the previous released schema/fixture, transaction rollback on failure, and convergence of columns/types/checks/FKs/indexes/policies/grants/sequences. Direct replay of every SQL file is only a valid requirement if independent replayability is an explicit migration contract.

## Minimal launch matrix

Produce exact commands grouped by trigger:

- PR: format/lint/unit; Python/runtime units; dashboard clean live-mode build; API contract check; fresh+upgrade migrations; self-contained two-tenant HTTP/RLS; required money E2E; browser E2E.
- Nightly/release: backup/restore + post-restore attack suite; dependency/secret/container scans; load and dependency-fault scenarios; privileged runtime provisioning/isolation.

Mark commands that need a harness as `ADD` or `FIX`; do not present nonexistent commands as currently runnable. For each current command, state whether it passed, failed, skipped, or was not run.

## Priority rubric

P0 when a gap can permit cross-tenant access, unauthenticated admin behavior, incorrect charging/entitlement, unusable real dashboard/auth, undetected schema drift, unrecoverable backups, or an unproven privileged runtime boundary.

P1 for flaky/false-positive harness behavior, incomplete auth lifecycle/security regression coverage, missing load/chaos, dependency scanning, reproducibility/pinning, and non-critical UX failure handling.
