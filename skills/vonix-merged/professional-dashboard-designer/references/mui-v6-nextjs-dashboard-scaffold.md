# MUI v6 + Next.js App Router dashboard scaffold (session detail)

Captured building the Tectonic Agents customer dashboard (Wave 1 Worker 6): a
standalone Next.js 14 App Router app, MUI v6 + MUI X, obsidian/molten-amber brand,
that had to produce a **green `next build` + typecheck with NO live backend**.

## Deps that worked (package.json)
```
"@emotion/cache" ^11  "@emotion/react" ^11  "@emotion/styled" ^11
"@mui/material" ^6.1  "@mui/material-nextjs" ^6.1  "@mui/icons-material" ^6.1
"@mui/x-data-grid" ^7.22
"next" ^14.2  "react" ^18.3  "react-dom" ^18.3
devDeps: typescript ^5.6, @types/{node,react,react-dom}
```
`npm install` (run **inside the app dir only**) resolved MUI to 6.5.0 — which ships
both `Grid` (classic) and `Grid2`. `next build` used Next 14.2.35.

## The Grid2 typecheck trap (the main gotcha)
`<Grid size={{ xs:12, sm:6, md:3 }}>` imported from `@mui/material/Grid` fails:
```
TS2769: No overload matches this call.
  Property 'size' does not exist on type ... GridOwnProps ...
```
Because the `size` prop is the **Grid2** API. Fix is a one-line import swap per file:
```ts
import Grid from '@mui/material/Grid2';   // NOT '@mui/material/Grid'
```
Typecheck was otherwise clean once every page using `size=` imported Grid2.

## App Router + MUI wiring
- `src/app/providers.tsx` (`'use client'`): `AppRouterCacheProvider` (from
  `@mui/material-nextjs/v14-appRouter`, `options={{ key: 'mui' }}`) → `ThemeProvider`
  → `CssBaseline` → children.
- `src/app/layout.tsx` (server): metadata + `<html><body><Providers>`.
- `src/lib/theme.ts` (`'use client'`): `createTheme` from `@mui/material/styles`,
  dark palette, brand tokens exported as named consts (AMBER, OBSIDIAN, …) and a
  geometric-sans `fontFamily` stack. Reused everywhere — no per-page color literals
  except a couple of `sx` gradient one-offs.

## Typed client + mock layer (build-with-no-backend)
- `src/lib/types.ts` — mirror the backend's shared enums/DTOs by hand; do not
  redefine them scattered across pages.
- `src/lib/api.ts` — one `request<T>()` fetch wrapper; base URL from
  `process.env.NEXT_PUBLIC_CONTROL_PLANE_URL`; `Authorization: Bearer` + `credentials:'include'`
  so cookie OR token auth both work; typed `ApiError`.
- `src/lib/__fixtures__/index.ts` — deterministic mock objects/arrays.
- `useMock()` gate: `NEXT_PUBLIC_USE_MOCK` — return `false` only for `'0'`/`'false'`,
  otherwise `true`. **Default-on** is what makes the build green with no env file.
  Each api method: `if (useMock()) return Promise.resolve(mockX); return request(...)`.

## Env / trust-gate reality
- `write_file` on `.env.local` was **refused by trust-gate** ("editing a credential
  file from the agent is not permitted"). Do not fight it: commit `.env.example`,
  document the copy step in the worker notes, rely on mock-default-on for the build.

## File layout that shipped
```
dashboard/
  package.json tsconfig.json next.config.mjs .gitignore .env.example WORKER6-NOTES.md
  src/app/{layout,page,providers}.tsx
  src/app/{login,signup,pricing}/page.tsx
  src/app/dashboard/page.tsx  src/app/dashboard/activity/page.tsx
  src/components/{FaultLine,Wordmark,AuthShell,StatCard,DashboardChrome}.tsx
  src/lib/{types,api,theme,session,format}.ts
  src/lib/__fixtures__/index.ts
```
`page.tsx` at root did `redirect('/dashboard')`. Auth pages stored an opaque token
in localStorage as a UI hint only (real auth = httpOnly cookie from the backend).

## Verification that counted
- `npx tsc --noEmit` → exit 0.
- `npx next build` → "✓ Compiled successfully", all routes prerendered `○ (Static)`.
- Confirmed `node_modules` + `.next` were gitignored before reporting done.

## Cross-worker note worth repeating
When consuming another team's REST API, flag in the notes file which endpoints are
**contract-guaranteed** vs **assumed convenience shapes**, and keep all paths in the
single `api.ts` so the parent can retarget them in one place if names differ.
