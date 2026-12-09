# Remediation waves and model routing

Use this reference for owner-directed "fix everything" work after an independent verifier rejects a candidate.

## Required loop

1. Freeze the verifier's exact findings with stable IDs, locations, impact, and remediation.
2. Use a sanitized planner for difficult non-sensitive design when useful. Grok 4.5 is an approved planner/lower-risk route; the authenticated Grok Build CLI is preferred when available, default/subscription first, then the same CLI pinned to `grok-4.5`. If that route is unauthenticated/unavailable, use the approved Routera OpenAI `xai/grok-4.5` planner route or stop according to the lane contract. Never send credentials or protected tenant payloads.
3. Use Luna/Codex for correctness-sensitive implementation, migrations, auth, billing, concurrency, and multi-file repairs. Preserve the same Luna session when role, workspace, risk, and scope remain valid; a new candidate still invalidates prior evidence.
4. Run parent-owned fresh gates before any verifier: inspect the exact diff, rerun affected tests/builds, run full relevant suites, run whitespace/scope/forbidden-effect checks, and regenerate a complete dirty-tree successor manifest. Hash untracked files and directories carefully; status counts alone are insufficient.
5. Run independent GPT-5.6 Sol read-only against the unchanged successor manifest. Sol must recompute identity, inspect the diff and new files, rerun or independently validate gates, and distinguish source defects from unavailable live evidence.
6. On rejection, preserve the report and repeat from a new successor candidate. Do not weaken the acceptance bar, verifier-shop, or treat live blockers as fixed by static tests.

## Route boundaries

- Grok 4.5: planning, research, UI/reversible non-sensitive analysis; never sole R3/R4 implementer, classifier, verifier, or acceptance authority.
- Luna: candidate implementation; never accepts or independently verifies its own lineage.
- Opus 5: Claude Code / Routera Claude for elevated UI/design or cross-family review when materially useful; not required for every backend repair.
- Sol: Routera/Codex read-only independent verification; never edit or apply migrations.
- Owner: separate authority for deployment, publication, billing enablement, DNS, credentials, migration apply, restart, destructive or irreversible effects.

## Defect patterns worth testing

- A client or API canonical-string allowlist is not authorization. Trace selected identity through entitlement checks, RPC, runtime policy/tool scope, metering, persistence, and user-visible attribution. Reject disabled/locked roles and prove a selected role reaches execution context.
- Integrity sidecars must bind to the selected path. Prefer one strict digest, hash the selected file directly, and reject sidecar filenames, extra fields, moved-path assumptions, and mismatches.
- Rate-limit counters in a transaction that later rolls back do not count invalid attempts. Commit attempt accounting separately with concurrency-safe windows; test unknown-input exhaustion, concurrent calls, reset, and process restart.
- Monotonicity triggers must reject same-key fact rewrites, not only lower values. Make append-only heartbeat/certificate facts immutable and isolate revocation transitions; test same-sequence/generation changed facts and PostgreSQL races.

## Reporting

Report terse evidence: route used and why, candidate identity, changed paths, fresh gates, Sol verdict, remaining P0–P2 defects, unavailable live gates, and effect authority. Never claim acceptance or readiness from worker prose, exit status, source presence, service-active, or a local build alone.
