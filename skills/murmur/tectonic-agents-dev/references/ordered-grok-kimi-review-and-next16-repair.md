# Ordered Grok-parent → Kimi-final review workflow

Use for a Tectonic dashboard/platform candidate involving Next.js/MUI upgrades, auth/admin actions, billing redirects, or other correctness-sensitive UI changes.

## Workflow

1. **Preflight and pin the candidate.** Treat the work as at least R3 when auth, admin actions, billing, tenant data, or production behavior is involved. Bind the repo root, base HEAD, complete changed-path manifest including untracked files, allowed edit scope, effect authority (`none` for candidate work), review order, and exact gates. Never rely on `git diff` alone because it omits untracked files.
2. **Repair the dashboard candidate.** For Next 16/MUI 7 migrations, verify `src/proxy.ts`, the MUI v16 App Router adapter, React 19/Data Grid APIs, and standalone build provenance. Keep `NEXT_PUBLIC_USE_MOCK` explicitly opt-in (`=== "1"`); production/default builds must use live API paths.
3. **Fix warning classes instead of silencing the whole linter.** Rename hook-shaped plain helpers such as `useMock` to `mockEnabled`. Replace internal `window.location` navigation with `useRouter().push/replace`; validate external Stripe URLs with an HTTPS host allowlist before redirect/open. If React 19 `set-state-in-effect` is incompatible with the existing client-fetch/browser-subscription architecture, disable only that rule with a comment explaining the architecture and keep purity, immutability, static-components, and core-web-vitals rules active.
4. **Harden privileged UI actions.** Typed confirmation is required for destructive or privilege-changing user actions: ban, delete, promote, demote, and tenant suspend. Bulk actions must handle Data Grid v8 `include`/`exclude` selection models, remain page-bounded unless a server bulk API exists, and report partial failures without claiming full success. Reversible restore actions may use a confirmation dialog without a typed phrase when the product policy allows it. Refresh/read back after mutation.
5. **Use Grok 4.5 as the ordered parent review model.** Route through the approved Routera OpenAI-compatible fallback `xai/grok-4.5` when Grok Build is unavailable. Give Grok the exact candidate scope, no effect authority, and an explicit structured verdict contract. Grok may repair only the bounded candidate scope. A preflight success or worker prose is not a review verdict. If Grok requests repairs, issue a successor candidate pin, rerun all parent gates, and repeat Grok until it returns `REPAIRED_CLEAN` or `CLEAN` with fresh gate results.
6. **Run fresh parent gates after the final Grok edit:** `npm ci`, `npm run lint` (0 errors/0 warnings), `npm run typecheck`, `NEXT_PUBLIC_USE_MOCK=0 npm run build`, `git diff --check -- dashboard`, and the relevant Rust/tenant-runtime/panel gates. Read-only live probes may establish `/healthz` and `/readyz`, but do not call service-active or source presence user-path proof.
7. **Dispatch Kimi K3 only after Grok clears.** Use the exact requested `g0i_openai` / `kimi-k3` route as an independent read-only final platform reviewer. It must inspect the exact unchanged candidate and return `ACCEPT`, `ACCEPT_WITH_EXTERNAL_BLOCKERS`, `REJECT`, or `BLOCKED`. Provider errors, broken pipes, timeouts without a structured verdict, or missing final output are `BLOCKED`; do not substitute another model or infer Kimi acceptance from Grok.
8. **Report acceptance separately from effects.** Even a clean Grok/Kimi review does not authorize commit, release packaging, deployment, restart, migration, Stripe activation, publication, credentials, or live cutover. Report candidate defects, inherited residuals, unavailable live evidence, exact changed paths, and the separate owner action still required.

## Evidence traps

- A fresh build only proves compilation/package behavior, not browser auth, Stripe/webhooks, live user paths, or tenant isolation.
- A Next standalone artifact can drift from source; package-lock, installed Next, and `.next/standalone` must agree.
- A panel test pass can coexist with a Starlette/httpx deprecation warning; track it as a residual and fix only after compatibility testing.
- A Kimi route probe proves availability only, not a completed review. A full review must produce a structured final verdict.
- If the user explicitly orders Grok before Kimi, preserve that order; never run Kimi early to save time.
