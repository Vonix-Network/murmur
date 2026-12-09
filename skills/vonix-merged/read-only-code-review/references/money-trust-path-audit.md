# Money and Trust-Path Audit Checklist

Use this reference for adversarial reviews of multi-tenant SaaS money paths.

## Boundary Matrix

| Boundary | Principal | Tenant authority | Entitlement authority | Mutation role | Replay/ordering check |
|---|---|---|---|---|---|
| Human checkout | session + membership | membership lookup, never request body | server-side tier/price map | admin/provisioning vs tenant pool | claim creation and checkout failure cleanup |
| Stripe webhook | verified signature | customer binding established by authenticated checkout | verified Stripe price mapping and status | controlled webhook writer | claim + bind + apply must remain retryable/atomic |
| Agent metering | bearer token + scope | token-resolved tenant | server-side wallet, mode, model pricing | RLS tenant role | reserve/checkpoint/cancel/reaper idempotency |
| Panel bridge | bearer token + scope + current trust | RLS-owned server rows | current trust and action scope | tenant RLS role | long-lived sidecar revocation |
| Audit sink | authenticated principal | RLS tenant | server-derived actor/tool/decision | append-only tenant role | no caller-forged attribution |

## High-Value Checks

- Search for `unwrap_or` or defaulting around price/tier resolution. Unknown external prices should quarantine or grant no paid entitlement.
- Compare migration comments and “source of truth” claims with actual code paths. A persisted mapping is irrelevant if runtime code reads environment variables instead.
- For webhook idempotency, locate every event claim and every side effect. If the claim commits separately from binding/application, a transient failure can permanently discard the event.
- For RLS, verify `ENABLE`, `FORCE`, both `USING` and `WITH CHECK`, a transaction-local tenant GUC, a non-superuser/non-BYPASSRLS tenant role, and grants including sequences used by `bigserial` inserts.
- For panel credentials, assume `panel:read` is sensitive if it returns a reusable upstream bearer. Test whether direct use bypasses the resource allow-list.
- For audit requests, treat `actor`, `tool`, `target`, and `decision` as untrusted unless derived from the authenticated route/principal.
- For metering, compare reserve estimates, checkpoint quantities, provider-observed quantities, model identity, requested/effective mode, and action/request IDs. Non-negative validation is not an authority check.
- Inspect both reachable handlers and exported legacy helpers. A helper with separate debit and usage transactions is a latent double-charge or orphaned-ledger risk even if current call-site search finds no caller.
- Check process lifetime: startup-resolved trust and scopes can outlive revocation or trust downgrade unless the control plane revalidates them.

## Severity Classification

- **High:** cross-tenant credential/resource access, paid over-grant, undercharge, forged entitlement, or durable webhook/event loss with a realistic authenticated or signed-event path.
- **Medium:** privileged billing control available to a lower role, forged same-tenant audit attribution, stale authorization in a long-lived process, or a latent money-path helper not currently reachable.
- **Low/operational:** missing grants, sequence permissions, or wiring failures that cause denial of service but do not bypass authorization or charge correctness.

Always report the precondition, exact source evidence, impact, and concrete fix. Do not infer production reachability from a module existing; verify route registration and the deployed executable entrypoint.