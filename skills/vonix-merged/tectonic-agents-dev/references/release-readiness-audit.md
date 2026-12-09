# Platform-wide release-readiness GO/NO-GO audit (Tecton)

Distinct from `gap-audit-checklist.md` (missing-feature / API-contract diff) and
`rbac-rls-isolation-audit.md` (isolation only). This is the **whole-platform "can we take
real paying customers" verdict** across control-plane + dashboard + tenant-runtime + panel-mcp.
Read-only. Write the report to `docs/RELEASE-READINESS-AUDIT.md` AND return an inline exec
summary + GO/NO-GO + blocker list.

## The 6 dimensions to rate (GREEN / AMBER / RED), each with file:line evidence
1. **Security** — auth (argon2id OWASP params + enumeration decoy-hash + rate limit + session TTL),
   RLS coverage, KEK+AAD, SSRF wiring, directory jail.
2. **Billing integrity** — the MATH (debit-first, hard-stop, model validation) vs. whether the
   settle path has a LIVE CALLER and whether Stripe ran for real.
3. **Data model** — migrations parse+apply+idempotent; RLS coverage matrix; FK/enum gaps.
4. **Functional completeness** — stub map, classified fail-honest vs dangerous-silent-success.
5. **Operations** — deploy/health/metrics/backup/alert ARTIFACTS vs EXECUTION.
6. **Release blockers** — the hard external-system gates.

## The discipline that makes this audit worth anything: VERIFY CLAIMS, DON'T TRUST STATUS DOCS
`FINAL-STATUS.md` / `STATUS-AND-LAUNCH-CHECKLIST.md` are progress narratives and **go stale**.
Re-run the gates yourself; several "known" facts were wrong this session:
- `FINAL-STATUS.md` recorded dashboard `npm run build` as RED (PageNotFound `/app/connections`,
  `/dashboard/activity`). A clean `rm -rf .next && NEXT_PUBLIC_USE_MOCK=0 npm run build` **passed** —
  the routes now exist under `dashboard/src/app/app/*` and `dashboard/src/app/dashboard/*`. Stale.
- Always re-prove: `cd control-plane && cargo build && cargo test` (expect ~235 green),
  `cd dashboard && npx tsc --noEmit && rm -rf .next && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_CONTROL_PLANE_URL=/api npm run build`,
  and `python3 -c "import pglast,glob; [pglast.parse_sql(open(f).read()) for f in sorted(glob.glob('control-plane/migrations/*.sql'))]"`.

## The 3 highest-yield structural probes (fast, high signal)

### A. RLS coverage matrix — classify EVERY table, don't just count policies
`grep -rniE 'create table|enable row level security|create policy|tenant_id' control-plane/migrations/*.sql`.
The DO-loops in 0001/0004/0007/0010 apply RLS to a `FOREACH t IN ARRAY[...]` list — read the array.
A table with a `tenant_id` column but NO policy is either a RED leak OR a legitimately admin-only
table. Prove which by grepping its access sites:
- **Acceptable non-RLS:** `sessions`, `email_verification_tokens`, `password_reset_tokens`
  (admin-pool identity), `stripe_events/customer_bindings/checkout_claims/price_tiers`
  (BYPASSRLS webhook+checkout resolve tenant — `webhook.rs`/`checkout.rs`), and GLOBAL reference
  tables `model_prices/agent_default_models/kb_entries/shared_skills` (`GRANT SELECT` only, writes
  reserved to the BYPASSRLS curator).
- **Privacy invariant to verify:** raw tenant learning data lives ONLY in RLS-scoped
  `kb_promotion_queue`; global `kb_entries`/`shared_skills` are GRANT-SELECT-only so tenants can't
  poison the shared library.

### B. Does the billing meter have a LIVE CALLER?
`grep -rniE 'settle_action' control-plane/src | grep -viE 'test|fn settle_action'`. This session it
returned NOTHING — `metering::settle_action` is a fully-unit-tested library with **zero request-path
callers** because the agent turn is stubbed. A proven billing engine plugged into nothing captures $0.
The fail-closed model-rate guarantee (`load_model_rate_strict`) only holds if the CALLER passes the
strict rate — and there is no caller. Rate this AMBER at best, however green the math tests are.

### C. Stub classification — fail-honest vs DANGEROUS silent-success
`grep -rniE '503|SERVICE_UNAVAILABLE|ok.?:.?true|synthetic|stub|NotImplemented'` across
`chat/servers/console/billing`. Read the handler's actual RETURN, not the docstring.
- **Fail-honest (OK to ship as beta):** `POST /chat` 503, billing portal 503, invoices empty,
  crash-diffs empty list, server console synthetic lines that literally say "not yet wired".
- **DANGEROUS silent-success (FAIL-HONEST violation) — FIXED `a89844c` (2026-07-13):** server power
  formerly returned `{ok:true}` with NO effector call (guards real, but it lied the server restarted).
  Now returns 503 `ServerError::NotImplemented` after the real RBAC/trust/RLS gates. When auditing,
  re-check: any 200-with-`{ok:true}` on a handler whose effector isn't wired is a blocker — make it a
  503 (add a `NotImplemented(&'static str)` error variant + a `SERVICE_UNAVAILABLE` arm) so a
  UI/agent is NEVER told a real-world side effect happened when it didn't.
- **Mildly misleading:** connection `/test` is SHAPE-only ("token shape ok") not liveness — soften copy.

## RBAC resolution bug — CLOSED `a89844c` (companion to rbac-rls-isolation-audit.md)
The `manager`-unranked ORDER BY bug is now fixed across ALL surfaces: `identity`, `agents_cfg`, the
6 that were broken (`status`, `connections`, `servers`, `billing/console`, `chat`, `keys`), and
`account::active_tenant` (flipped from `created_at ASC` to the same role-DESC ranking so reads/writes
agree). Newer modules (`custom_providers`, `ssh_targets`) delegate to `identity::resolve_membership`.
**Regression guard during any future audit:** `grep -rniE "role = 'owner'\) DESC" control-plane/src | grep -v test`
MUST return ZERO; any hit is a reintroduced copy. Durable fix direction: collapse the ~8 copies to a
single shared `identity::resolve_membership`; new modules delegate, never hand-roll an ORDER BY.

## Two blocker CLASSES — fix the code-fixable ones live, document the external ones
This audit found 5 blockers in two classes. **Code-fixable NOW (do them on the main thread during the
audit, re-verify, commit):** BL-4 RBAC unify (`a89844c`) and BL-5 server-power silent-success
(`a89844c`). **External-system-dependent (CANNOT close in code — document honestly, do NOT fake):**
the live agent turn (needs a real hermes binary), Stripe-for-real (needs a real account), deploy
(needs the host cutover). The industry-grade move is to close every code blocker live and report the
external ones as owner-decisions, never as "done".

## Blocker ordering that recurs
The three that remain are ALL external-system-dependent (not code):
1. Wire `_real_agent_turn` (`bot.py`) → real per-tenant hermes → route summed usage into
   `settle_action` w/ `load_model_rate_strict`. (Core value + money path both depend on this.)
2. Real Stripe test-mode E2E (code refuses live keys: `checkout.rs is_test_key`).
3. Deploy (artifacts exist in `infra/`, never executed; one real per-tenant systemd provision).
Plus one ops discipline: a backup RESTORE drill (a never-restored backup isn't a backup).
The code-fixable blockers from earlier audits (RBAC unify, server-power honesty) are now CLOSED
(`a89844c`) — see the two sections above.

## Verdict framing that fit the owner's model
NO-GO for automated real-customer billing; GO for a gated no-charge / manual-invoice private pilot
once the agent turn is wired. The foundations (isolation/crypto/auth/SSRF/jail + billing math) are
the hard easy-to-get-wrong parts and they're proven; what's missing is integration + deployment +
Stripe-for-real — blockers, not polish.
