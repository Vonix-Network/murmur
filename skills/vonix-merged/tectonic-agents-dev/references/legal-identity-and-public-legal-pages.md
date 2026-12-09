# Legal identity + public legal pages (Tecton)

## Purpose

Operator/legal identity is **not** env-file config. It lives in `platform_settings`
(`legal_*` keys), is edited by platform admins in the dashboard, and is consumed by
public legal pages without auth.

## Backend

- Migration: `control-plane/migrations/0047_legal_identity_settings.sql`
- Keys: allowlisted `legal_*` on platform settings (admin GET/PATCH path)
- Public unauth endpoint: `GET /api/public/legal-identity`
  - Returns trade name, operator name, entity type, address/country, contact emails,
    discord URL, governing law, last_reviewed, hosting_provider, show_template_banner
  - Computes `incomplete: true` when required fields missing (operator name + support
    email + privacy email at minimum)
- Empty defaults are valid JSON with `incomplete: true` and `show_template_banner: true`

## Admin UI

- Route: `/admin/settings` → **Legal identity** card
- Platform-admin only
- Docs pointer: `docs/REMAINING-CONFIGURATION.md` → “Legal identity (Admin UI — not env file)”

## Dashboard legal surface

- Canonical pages: `/terms`, `/privacy`, `/legal/*` (acceptable-use, cookies, dpa,
  subprocessors, etc.)
- Shared components:
  - `dashboard/src/components/LegalDocument.tsx` — client wrapper; fetches public
    legal-identity and injects Operator identity block + incomplete banner
  - `dashboard/src/components/LegalPage.tsx` — layout shell
  - `dashboard/src/lib/legalContent.ts` — unified copy sections
- Security/status marketing pages may pass **static sections arrays** as plain data
  server→client; that is fine. Do not over-fix RSC boundaries for plain serializable props.
- Pitfall (RSC): do not pass non-serializable values or server-only modules into client
  legal wrappers. Keep fetch of `/api/public/legal-identity` inside the client
  `LegalDocument` (or a dedicated client child), not in a Server Component that tries
  to hand functions/classes across the boundary.

## Live smoke (after CP + dashboard deploy)

```bash
curl -sS -o /dev/null -w 'terms:%{http_code}\n' https://agents.vonix.network/terms
curl -sS -o /dev/null -w 'privacy:%{http_code}\n' https://agents.vonix.network/privacy
curl -sS -o /dev/null -w 'aup:%{http_code}\n' https://agents.vonix.network/legal/acceptable-use
curl -sS -o /dev/null -w 'api:%{http_code}\n' https://agents.vonix.network/api/public/legal-identity
curl -sS https://agents.vonix.network/api/public/legal-identity
# HTML should include Operator identity / incomplete when unset
curl -sS https://agents.vonix.network/terms | rg -o 'Operator identity|Legal identity|incomplete|Terms of Service' | head
```

## Operator fill-in (clears incomplete)

Admin → Settings → Legal identity at
https://agents.vonix.network/admin/settings

Required: legal/operator name, support email, privacy email.
Optional but recommended: address, country, governing law, last reviewed, hosting
provider (subprocessors), discord URL, template-banner toggle.

## Related deploy note

Dashboard ship path is Next **standalone** → `/opt/tecton-dashboard`. See SKILL.md
dashboard deploy section: rsync standalone **contents**, then
`dashboard/.next/static/` → `/opt/tecton-dashboard/.next/static/` (never nest
`.next/static/static`). Restart `tecton-dashboard` and smoke routes above.
