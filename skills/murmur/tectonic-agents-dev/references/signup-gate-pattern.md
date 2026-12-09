# Signup gate pattern — platform_settings toggle

## What it is
A zero-redeploy registration gate: admin flips `signup_enabled` in `platform_settings` → `/signup` shows a branded "opening soon" card instead of the form. All copy is customisable from the admin dashboard without a deploy.

## Architecture

### Backend: `GET /public/config` (unauthenticated)
- Lives in `control-plane/src/identity/mod.rs` → `pub async fn public_config()`
- Route wired in `main.rs` under the unauthenticated `/public/` group alongside `/public/pricing` and `/public/agents`
- Reads three `platform_settings` keys: `signup_enabled`, `coming_soon_label`, `coming_soon_date`
- Returns `{ signup_enabled: bool, coming_soon_label: string|null, coming_soon_date: string|null }`
- **Fails open**: if the DB call fails, returns 500; the dashboard catches the error and shows the form (never hard-gates registration on a backend hiccup)

### Dashboard: `dashboard/src/app/signup/page.tsx`
- Fetches `/api/public/config` on mount via plain `fetch()`; sets `cfgLoaded` before rendering anything (prevents flash of form before coming-soon card)
- Fails open: `.catch(() => setCfg({ signup_enabled: true }))`
- Renders `<ComingSoonCard>` with optional `label` + `date` props when `signup_enabled === false`
- Card has: amber clock icon, heading, description, "Join Discord" CTA + "Sign in" secondary button

### Admin toggle: `dashboard/src/app/admin/settings/page.tsx`
- Existing "Signup enabled" switch already saves `signup_enabled` to `platform_settings` via `adminApi.upsertSetting()`
- Added a conditional `Paper` block that appears **only when signup is disabled**, containing:
  - `coming_soon_label` text field (saves on blur)
  - `coming_soon_date` text field (saves on blur; display-only, not enforced)
- Both keys are excluded from the generic "other settings" table

## Pitfalls
- **Smart quotes in write_file**: LLM-generated file content sometimes contains curly apostrophes (`'` U+2019 / `'` U+2018) inside JS/TS string literals. These parse as illegal characters and produce cascading `','expected` TypeScript errors. Fix: inspect the raw bytes of the offending line (`cat -v` or Python `repr()`), then rewrite the string with a different quote character (double-quotes work fine in most contexts). The `patch` LSP will flag these correctly but `write_file` may silently write them.
- **`cfgLoaded` gate**: without it, the form renders briefly before the fetch resolves, then switches to the coming-soon card. Always suppress rendering until config is known.
- Filtering `coming_soon_label`/`coming_soon_date` from the generic settings table is required; otherwise they appear twice.

## Admin workflow
1. Admin settings → toggle "Signup enabled" OFF
2. The "Coming-soon page copy" panel appears below the toggle
3. Set heading and optional date hint; both save on blur, no save button needed
4. Visit `/signup` to verify the card renders; no deploy required
5. To re-open: toggle ON → form reappears immediately
