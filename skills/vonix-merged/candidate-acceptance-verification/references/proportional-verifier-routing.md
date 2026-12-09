# Proportional verifier routing

Use this reference when a task mixes a small UI change with a potentially consequential backend or release effect.

## Decision rule

Select the verifier after separating **implementation scope** from **effect scope**.

- Small, clearly scoped frontend/static-only R0–R2 work with no protected backend, service restart, external write, or production-state mutation normally needs parent-owned typecheck/build/focused negative tests—not exact-Sol by default.
- Public backend/API, persistence semantics, authentication/security logic, service-runtime, or production-release changes remain R3 and need independent read-only review. Select the least-cost approved independent route that preserves risk, data-class, role, model-family independence, and evidence quality. Use exact-Sol only when the active policy or owner requires it.
- If one request contains both classes, split it into a frontend-only candidate and a backend/effect candidate where practical. Do not route a small UI delta through the most expensive reviewer merely because a broader workstream contains an R3 effect.
- A material scope expansion creates a successor pin and a fresh risk/route decision. Explain the cost and authority consequences to the owner before dispatch.

## Applied lesson

A Navigation/homepage status optimization initially combined a recent-first UI path with a new public backend route and a Venary restart/static publication. The resulting R3/Sol review found two real semantic defects, but the owner correctly challenged using exact-Sol for what might instead be a narrow frontend-only change. The reusable correction is to make the split decision before implementation and review dispatch.

## Negative cases

- Do not downgrade a backend/API or production artifact candidate just because the code diff is short.
- Do not upgrade a frontend-only candidate to R3 solely because the product is public.
- Do not treat an exact-Sol verdict as permission to deploy, publish, restart, or mutate.
- Do not reuse a review after narrowing or expanding scope; pin and review the successor.
