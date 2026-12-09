# Tectonic Agents — releasability gap-audit checklist

Reusable taxonomy for a "what's missing for a fully-releasable B2B SaaS" review of the
dashboard + control-plane. Complements the existing security/billing/legal/ops audit
(`docs/launch-readiness/CORPORATE-READINESS-AUDIT.md`) — that doc covers posture; THIS
covers per-flow correctness, contract alignment, a11y, and mobile. When asked to audit,
ALWAYS read the existing audit first and ADD findings (cross-reference, don't repeat).

## Method (fast + high-yield)

1. Read the existing audit doc so you add rather than duplicate.
2. Build the route map both ways and diff:
   - Dashboard calls: read `dashboard/src/lib/api.ts` (every `api.*` method + the path/method it hits).
   - Backend routes: `search_files pattern="\.route\(" path=control-plane/src` — each module's `routes()` fn plus `main.rs`.
   - Look for: client method with no matching route; route with no client caller (orphaned); method/verb mismatch; **request-body field the handler ignores** (e.g. client sends `slug`, DTO has no `slug`); **hardcoded enum value the backend allow-list rejects**.
3. Walk each dashboard page (`app/**/page.tsx`) and the shell (`components/AppShell.tsx`) for the dead-end patterns below.
4. Probe live headers + a couple endpoints with curl through `agents.vonix.network` to confirm/refine header claims.
5. Write a RANKED report to `/tmp/review-gaps.md` with exact `file:line` refs and a concrete fix per finding. Rank by "broken/misleading in prod" → "blocks core loop" → "expected feature" → a11y/mobile → nits.

## Generating a source-accurate API reference (docs/api-reference.md)

Same route-map-reading muscle as the audit, aimed at a DELIVERABLE doc instead of findings. Method that worked (control-plane, one main-thread pass):

1. Read `src/main.rs` FIRST — it holds the directly-mounted routes (`/healthz`, `/readyz`, `/metrics`, `/me/*` console, `/agent/*`, `/auth/*`, `/billing/checkout`+`/webhook`, and the conditional `/tenants` admin block) AND the `.merge(<module>::routes())` list. The merged modules are where the rest live.
2. For each module, grep `\.route\(` in its `mod.rs` (or submodule, e.g. `billing/console.rs`) to get exact method+path, then read the handler bodies for auth/RLS/stub truth — do NOT infer auth from the path.
3. Auth is per-handler, read it from code: `AuthedUser` = session; `+ resolve_membership + require_role(Role::Admin)` = session+Admin+; `AuthedTenant` = agent bearer; `require_admin` middleware = platform-admin (`TECTON_ADMIN_TOKEN`, constant-time, and the whole `/tenants` router is UNMOUNTED when the env var is unset — fail-closed); Stripe-signature = webhook only. Watch for handlers that are session-only where you'd expect Admin+ (e.g. `delete_agent_token`/`revoke_session` use `active_tenant`, NOT `require_role`).
4. Count endpoints by distinct method+path, NOT by `.route(` lines — one route line often binds multiple verbs (`/me/servers/:id` = GET/PUT/DELETE; `/me/sessions` = GET/DELETE; `/tenants` = POST/GET). Tally per-module by counting `get(|post(|put(|delete(` verbs inside each `routes()`; a naive line count undercounts. **This mistake RECURS — treat the total as untrusted until re-derived.** It has bitten at least twice (53-vs-69 once, and a 51-vs-70 undercount in a later pass where the first-draft total was published before recounting). Discipline that catches it: after the tables are written, sum the per-section row counts from the FINISHED doc (each markdown table row = one method+path) and reconcile against your area-by-area tally BEFORE stating a grand total; if they disagree, the doc is right and your running count was stale.

## Honest-stub classification (two distinct kinds — label them differently)

When documenting or auditing stubs, don't lump them. Tecton has TWO fail-honest stub shapes and conflating them is inaccurate:
- **503 fail-honest** — handler runs auth/membership then returns `503` because the backing runtime genuinely can't produce a real result. Seen: `POST /chat` ("agent runtime unavailable"), `POST /billing/portal` ("billing portal unavailable"). These must NEVER fabricate a success.
- **200 stub with REAL guards** — handler returns `200` with placeholder/empty data, but auth + RBAC + trust-gate + RLS-ownership checks are all real and enforced; only the effector/data source is unwired. Seen: `POST /me/servers/:id/power` (returns `{ok:true}`, no panel-MCP call), `GET /me/servers/:id/console` (synthetic tail), `GET /me/crash-diffs` (`[]`, no table yet). Also the status-history read path is real while its sampler seam is stubbed.
Documenting a 200-stub as "returns 503" (or vice-versa) is a source-accuracy bug. Read the handler's actual return, not the module docstring's aspirational contract.

## Dead-end / no-op flow patterns (the high-value bucket)

- **Setting with no persistence.** A `Switch`/`Select`/`TextField` whose `onChange` only calls `setState`, with no `api.*` call and no persisted read-back. Symptom: flip toggle, reload, it reverts. (Seen: notification prefs, BYOK-discount toggle, per-agent provider select.) Fail-honest rule: disable the control or wire it — never let it look live.
- **Editable field the PUT ignores.** UI edits a field, "Saved" toast fires, but the update DTO has no such field so it silently reverts. (Seen: org `slug` — `OrgProfileUpdate` has no slug.) Grep the DTO struct before trusting a form field.
- **List with no create.** A section renders items but the "Add/Link X" button has no `onClick`, or there's no form for a supported backend kind. (Seen: `panel` is a first-class connection kind with power-actions depending on it, but the dashboard only creates Discord/Telegram — "Link panel" button was inert.)
- **List with no delete.** `api.deleteX` exists + backend `DELETE` route exists, but a repo-wide grep shows the method is never called from any component. Users can't revoke a stored credential. (Seen: `deleteConnection`, `deleteKey`.)
- **Hardcoded value that fails the backend contract.** Client sends a constant the server rejects. (Seen: `createAgentToken({scope:'activity:read'})` → `ALLOWED_AGENT_TOKEN_SCOPES` rejects it with 400.) Also check one-time-secret handlers: backend returns raw `token` once, client type/mapper must SURFACE it (a masked-only return type silently discards it).
- **Cosmetic switcher / no-op control.** A UI selector that only sets local state while the backend always resolves a fixed value. (Seen: org switcher — `active_tenant` always picks earliest/highest-priv membership; switching orgs shows Org B header over Org A data. Multi-tenant trust bug.) Fix needs the selection threaded through the API (header/param) + membership re-authorization.
- **Fake/hardcoded content presented as live.** Static strings shown as if data-backed, always-on unread badge. (Seen: notifications bell — two literal fake alerts + permanent dot for every tenant, including empty accounts.)
- **Pre-auth dead-end.** A CTA that requires a session but is reachable logged-out, producing a confusing 401 instead of routing to signup. (Seen: paid-plan buttons on `/pricing` for anonymous visitors — free tier redirected to signup, paid tiers 401'd.)
- **Discarded input that looks functional.** Search box that ignores the typed query and navigates to a fixed route regardless.
- **Destructive action with no confirm.** Stop/Restart on a live game server fires immediately. Corporate ops confirms destructive power actions (billing cancel already used a confirm dialog — inconsistency is the tell).
- **Coming-soon stub with no backend.** Disabled button + "(coming soon)" is fail-honest and OK, but note it as a missing feature (password change, 2FA, buy-credits, cancel-subscription-self-serve, account delete/export).

## Billing / pricing-claim truthfulness sweep (HIGHEST-yield adversarial pass)

Marketing + dashboard copy drifts away from the backend rate constants, and the WORST case is a **static price string sitting next to a LIVE-rendered value that reads a different backend constant on the same page.** Method that caught the C1 critical (2026-07-13):

1. **Enumerate every price/rate string** across marketing + authed pages:
   `grep -rniE '\$0\.[0-9]+|/action|/credit|credits?/mo|[0-9]+ credits|per-credit|byok' dashboard/src/app web-marketing/app`.
2. **Find the LIVE-rendered rates** — values interpolated from an API response (`wallet.byok_rate_usd`, `wallet.credit_rate_usd`, `ent.*`, `.toFixed(3)` on a fetched number). These come from `/me/wallet` (`console.rs::wallet`) which reads `billing::pricing::BYOK_CREDIT_USD` / `MIN_TOPUP_USD` / `ent.credit_rate_usd`.
3. **Trace each backend constant to its ONE source of truth and diff against the copy.** The recurring trap: there are TWO parallel BYOK-fee constants — `pricing::DEFAULT_BYOK_ACTION_FEE_USD` (the LOCKED canonical `0.0005`, used by the token-priced `pricing::` engine) and the OLDER `billing::pricing::BYOK_CREDIT_USD` (`billing/pricing.rs`) which `console.rs::wallet` still returns. When they disagree, the billing page shows the marketing number (static) AND the stale live number simultaneously — a same-page contradiction. C1 was static "$0.0005/action" (copy) vs live "$0.002/action" (`BYOK_CREDIT_USD=0.00175`.toFixed(3)). FIX: align `BYOK_CREDIT_USD` to `0.0005`, or point `wallet` at the canonical `pricing::` constant — never leave two.
4. **Reconcile tier caps/prices too:** `billing/pricing.rs` `included_credits()` / `monthly_price_usd()` / `credit_rate_usd()` are authoritative. Verify landing tier cards, `/pricing` `PLANS[]`, and the "how credits work" table all match (500/900/2600/6700 · $9/$29/$79/$199 · retail 0.040 / plan 0.030). Check the derived-claim math too — "drops 25%" must equal `1 - plan/retail`.
5. **Stale MODULE DOC-COMMENTS are a code-hygiene P2, not customer harm** — `billing/pricing.rs`'s `//!` header lagged the constants (said "$0.020 retail / 1,000 credits") but never reaches a user surface. Note it, don't rank it as a blocker. The `api.wallet()` MOCK defaults in `api.ts` are likewise mock-only (only fire under `NEXT_PUBLIC_USE_MOCK=1`) — low priority.

## Marketing roster-count sync (agent COUNT drift)

The tenant-agent roster is COUNT-synced across FOUR+ places (see the main skill's architecture note). Adversarial check every audit: backend seeds **5** (`agents_cfg::DEFAULT_AGENTS: [Seed; 5]`, guarded by test `exactly_five_tenant_defaults_with_expected_ids`), so any customer-facing surface showing 4 is a marketing-vs-shipped LIE. Seen 2026-07-13: landing `AGENTS[]` (`app/page.tsx`) + how-it-works `AGENTS[]` both omitted the **Developer** agent, and the landing STATS band literally said "4 agents on every tier". Grep: `grep -rnE "name: '(Orchestrator|Server Manager|Support|Moderation|Developer)'" dashboard/src/app` and count per page; also check the STATS/hero numerals (`[0-9]+ agents`). The Developer agent (builds mods/plugins + crash-fix patches) is a headline differentiator — omitting it under-sells the product.

## Missing account/team/settings features users expect

Password change (authenticated, distinct from forgot-password reset) · account deletion / data export (GDPR/CCPA self-serve, Owner-gated "Danger zone") · self-serve subscription cancel (not mailto) · working org switch · notification-pref persistence · 2FA. Check each has BOTH a UI entry point AND a route.

## Accessibility checklist

- **`role="button"` divs** for nav/cards only handle `onKeyDown === 'Enter'` → **Space does not activate** (native `<button>` fires on Enter+Space). Also they aren't links (no new-tab, not announced as nav landmarks). Prefer MUI `ListItemButton`/Next `<Link>`; if keeping divs, handle `' '` with `preventDefault`.
- **Contrast:** muted/`text.disabled` grey + amber-on-obsidian small text often fails WCAG AA 4.5:1. Flag for an axe/Lighthouse pass — measure, don't assert.
- **Inputs:** placeholder-as-label (search) fails low-vision; want a real/visible label.
- **Good signals to credit when present:** `aria-current="page"`, `aria-label`, `:focus-visible` outlines, MUI `Dialog` (gives focus trap + `role="dialog"` + Esc for free — no custom modal trap bugs).

## Mobile checklist

- Pricing grid `md: 2.4` (5-up) is cramped 900–1200px and orphans the 5th card at `sm`; prefer `md:4` then `lg:2.4`.
- Header items hidden below breakpoints with no compact substitute (usage pill `lg`-only, org switcher `sm`+-only) → mobile loses spend awareness + can't switch org.
- Server-detail `Tabs` should be `variant="scrollable"` (settings page already is); power-button row overflows on xs.

## Live header probe (confirmed 2026-07)

`curl -sI https://agents.vonix.network/`: HSTS ✅, `x-frame-options: SAMEORIGIN` ✅, `x-content-type-options: nosniff` ✅, `referrer-policy: strict-origin-when-cross-origin` ✅. **CSP + Permissions-Policy ABSENT.** `POST /api/billing/checkout` → 405 to GET, 401 unauth (route present, method-gated). Re-run before trusting stale header claims in any audit doc.
