# Live Data, Auth Guards, and Loading-State Finish

Use this checklist for a late-sprint Next.js/MUI console pass where mock scaffolding must not leak into production.

## Data boundary

1. Make mock mode exact and opt-in: `NEXT_PUBLIC_USE_MOCK === '1'`.
2. Keep fixture selection inside the typed API client. Search all production route components for `__fixtures__`, `mockAgents`, and other direct mock imports.
3. Do not recover from failed live requests with fixture data. Render an error state with retry.
4. Normalize API failures into one typed error:
   - HTTP: status plus parsed `error`/`message` when available.
   - Network: status `0`, stable user-facing connection message.
   - Invalid response: distinct kind for malformed JSON.
   - Preserve abort errors when cancellation is intentional.
5. Remove hard-coded values that impersonate fetched account state, especially spend, payment methods, dates, agent rosters, and tenant identity.

## Flash-free client auth

For localStorage-backed client auth, redirects run in an effect, so the effect alone does not prevent a content flash.

- `useRequireAuth()` should expose `{ready, authed}` and call `router.replace('/login')` once ready and logged out.
- The authenticated shell must return `null` while `!ready || !authed`.
- `useRedirectIfAuthed()` should expose `{ready, authed}` and replace `/app` once ready and logged in.
- Login/signup pages must return `null` while `!ready || authed`.
- Auth-dependent shell fetches must wait for `ready && authed`; never fetch with an absent token during guard resolution.
- Marketing navigation should use the same reactive session hook: logged in shows Dashboard, logged out shows Login/signup CTA. Hide auth actions until readiness to avoid nav flicker.

This is a client-side UX guard, not a substitute for server authorization or httpOnly-cookie validation.

## Priority page state model

Every major fetched page should have explicit, mutually exclusive states:

1. Loading: MUI `Skeleton`, DataGrid `loading`, or progress indicator matching the final geometry.
2. Error: designed `ErrorState` with actionable copy and retry that reruns the fetch, not merely `router.refresh()` for a client effect.
3. Empty: designed `EmptyState` with a relevant CTA where one exists.
4. Data: render only actual API results.

Do not convert a rejected fetch to `[]`; that makes an outage look like an empty account. Secondary/noncritical panels may fail independently, but their failure policy should be intentional.

## Architecture assertions

When the product contract requires a fixed architecture, fetch it from the API and validate it visibly. For a four-agent system, render the returned agents and warn if the count/required IDs differ; do not import the fixture roster to make the UI appear correct.

## Verification

Run serially:

```bash
npx tsc --noEmit
NEXT_PUBLIC_USE_MOCK=1 npm run build
git diff --check
```

Do not run TypeScript and `next build` concurrently when `tsconfig.json` includes `.next/types/**/*.ts`; concurrent regeneration can create transient missing files or trace failures. If concurrency already caused this, rerun serially and judge the serial result.

Final audits:

```bash
rg "__fixtures__|mockAgents" src/app/app
rg "NEXT_PUBLIC_USE_MOCK" src/lib/api.ts
```

Expected: no production route imports account fixtures; mock gate is exact `=== '1'`.
