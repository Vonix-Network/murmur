# Frontend-to-Backend API Contract Audit

Use this procedure when auditing a backend against a typed frontend API client (for example, TypeScript calls against Rust/Axum handlers).

## Contract Matrix

Build one row per frontend method with:

- HTTP method and exact path
- Request body/query/header shape
- Authentication principal and credential type
- Success status code
- Success response DTO
- Error body shape
- Backend route registration site
- Handler and data-access implementation
- Capability status: live, unavailable, synthetic, or missing

Do not stop after finding a handler. A route is complete only if it is registered in the live router with the correct state and extractor.

## Audit Order

1. Extract every frontend request from the typed client.
2. Inventory all live router registrations and merged subrouters.
3. Match methods and paths exactly.
4. Compare request DTO fields and serde behavior. Missing required backend fields commonly cause framework-level 400/422 responses before handler logic runs.
5. Compare authentication domains. Human sessions, service tokens, and agent tokens are not interchangeable even when all use Bearer headers.
6. Compare serialized success DTOs field-by-field. Pay special attention to renamed token fields, optional omission, enum spelling, timestamps, and array versus page envelopes.
7. Trace handlers through SQL and cross-check queried columns, constraints, grants, and conflict targets against migrations.
8. Search for fake capability signals: stub, placeholder, synthetic, shape-only validation, empty-list stand-ins, or `{ok:true}` without an upstream action.
9. Review status semantics, limits, pagination, timeouts, retries, and idempotency.
10. Verify with focused tests plus the full build/test gates.

## Fail-Honest Rule

An endpoint must not return a normal success response when the promised external action did not occur.

- No agent runtime: return 503, do not persist a fabricated agent reply.
- No power effector: return 501/503, never `{ok:true}`.
- No Stripe portal session: return 503, never a local placeholder URL in a success DTO.
- Syntax-only credential validation: keep status pending/untested and return unavailable, rather than connected/valid.
- Synthetic console or health text must not claim reachability without evidence.

Preserve authentication and authorization checks before reporting capability unavailability where doing so avoids resource or membership disclosure.

## Limits and Pagination

Flag every `fetch_all` or equivalent list query without a hard limit or pagination contract. If the frontend currently requires a raw array, a conservative server-side cap is a valid small interim fix. For chronological history, select the newest bounded window in descending order and reorder ascending for display.

## Idempotency and External Calls

For money paths and effectors, inspect:

- Client-supplied idempotency key and server-side uniqueness
- Propagation of idempotency to the upstream provider
- Connect and total request timeouts
- Retry behavior and duplicate side effects
- Durable records created before upstream success that can become orphaned
- Cleanup/expiry of pending claims

Webhook idempotency does not make checkout/session creation idempotent; audit both directions independently.

## Verification Discipline

- Add exact wire-shape tests by deserializing representative frontend JSON into backend request DTOs.
- Add route inventory tests so implemented-but-unmerged subrouters cannot silently 404.
- Run focused tests after edits, then the full suite and build.
- If a parallel full-suite run fails but focused reruns pass, rerun the full suite serially. Report both the observed parallel flake and the clean serial result; do not erase either outcome.
- Cross-check suspected SQL failures against migrations before reporting them. Retract preliminary hypotheses that schema evidence disproves.

## Reporting

Lead with release-blocking findings, each with exact frontend and backend `file:line` references, impact, and concrete remediation. Separate:

- Fixed, high-confidence owned-file issues
- Unfixed issues outside ownership or too broad for a review pass
- Verification results and residual runtime gaps

A green compile/unit suite does not establish API compatibility when route wiring, auth extractors, and wire DTOs are untested.
