# SSO flow triage — mcpanel ↔ Venary OIDC

Three bug classes that share root causes in this flow. When a user reports "sign-in feels broken", check these in order before instrumenting.

## End-to-end flow

```
mcpanel.vonix.network/p
  └─ NextAuth detects no session
     └─ /api/auth/signin/vonix          (NextAuth begins OIDC dance)
        └─ 302 → vonix.network/oauth/authorize?client_id=vonix-mcpanel&...&code_challenge=...
           └─ nginx rewrite: /oauth/authorize → /api/auth/oauth/authorize
              └─ Venary oidc/index.js loads client, validates redirect_uri
                 └─ no Venary session? 302 → /login?return_to=<urlencoded /oauth/authorize?...>
                    └─ Astro LoginForm.svelte → location.assign(nextUrlFromLocation())
                       └─ reads ?next=  ← MISMATCH (Venary sent ?return_to=)
                          └─ falls back to '/' — user lands on homepage, not consent
```

## Bug 1 — consent page has no logo

**Location:** `/var/www/VenaryService/server/modules/auth/oidc/consent.js`
**Symptom:** "Authorize" screen says "Vonix" as text only, doesn't match the homepage header which uses the brand mark image.
**Cause:** `consent.js` is inline server-rendered HTML with a `<h1>Authorize <span>${clientName}</span></h1>` and no `<img>` for branding.
**Fix:** embed `<img src="https://vonix.network/assets/vonix-logo.png" ...>` in the card header. Use absolute URL since the consent screen is served by Venary on the apex but the asset is on the same origin — relative is fine too. Mirror the homepage's `vn-brand-mark-img` sizing (30×30).

## Bug 2 — login doesn't return to consent screen

**Location:** parameter contract between two files
**Symptom:** Click "Sign in with Vonix" → /login → enter creds → end up on `/` homepage instead of seeing the consent / approve screen.
**Cause:** Venary OIDC redirects with `?return_to=` (oidc/index.js around line 251):
```js
return res.redirect(302, `/login?return_to=${encodeURIComponent(returnTo)}`);
```
But the Astro login form (`/var/www/VonixNetworkHome-v13-work/src/islands/auth/LoginForm.svelte` + `~/lib/auth.ts::nextUrlFromLocation`) reads `?next=` only:
```ts
const next = new URL(window.location.href).searchParams.get('next');
if (!next) return '/';
```
`return_to` is silently ignored → fallback `/`.

**Fixes (pick one or do both for belt-and-braces):**
1. Patch Venary OIDC to emit `?next=` (matches the Astro form). One-line change.
2. Patch `nextUrlFromLocation()` to also accept `return_to` as a fallback. Survives future regressions.

Both are safe: `nextUrlFromLocation` already validates the URL against same-origin + `*.vonix.network` allowlist before returning it.

## Bug 3 — clicking "Approve" goes nowhere

**Status:** unreproduced from code alone. Most likely causes ranked by probability:

1. **Workaround for bug 2 masked it.** If the user worked around #2 by manually re-navigating to the OAuth URL after sign-in, the `csrf` form token (10-min JWT in consent form) may have changed user sessions in between, tripping the `sess.id !== payload.user_id` check in `POST /oauth/authorize/decision` (oidc/index.js around line 342). Returns a 401 JSON `{error: 'access_denied'}` with no redirect — looks like "goes nowhere".
2. **NextAuth callback rejecting empty `clientSecret`.** v5 beta expects `clientSecret: ""` for public PKCE clients but may throw on token-endpoint POST if discovery doc isn't honored. Check `journalctl -u vonix-ai-ops-web -n 100` for the token exchange.
3. **Cookie scope issue.** `venary_token` cookie is set for `vonix.network` apex; the consent page submits to `/api/auth/oauth/authorize/decision` on the apex (good). If decision response is a 302 to `mcpanel.vonix.network/api/auth/callback/vonix` but the browser dropped/blocked the redirect because of CSP `form-action 'self'` — check the Venary CSP header (in the nginx response we already see `form-action 'self'` is set, which would block POST → cross-subdomain redirect).

**How to diagnose:**
- `journalctl -u venary -f` (or whatever the unit name is) while clicking Approve. Look for the POST `/api/auth/oauth/authorize/decision` log line and what status code it returned.
- Browser devtools Network tab: is the POST returning a 302? Where to? Does the browser follow it?
- If CSP is the culprit, decision endpoint needs to return a JSON `{redirect_url: ...}` and the consent form needs client-side `location.href = ...` instead of a server-side 302. Or the CSP `form-action` needs to include `mcpanel.vonix.network`.

## Verification recipe

After any fix, run the round-trip manually:

1. Open private window. Navigate to `https://mcpanel.vonix.network/p`.
2. Click sign in. Expect → `vonix.network/login?...=<encoded oauth url>`.
3. Sign in. Expect → consent screen at `vonix.network/oauth/authorize?client_id=vonix-mcpanel&...`.
4. Click Approve. Expect → `mcpanel.vonix.network/api/auth/callback/vonix?code=...&state=...` then UI lands on `/p`.

If any step lands somewhere else (especially `/` homepage), the param contract is broken.

## Useful commands

- `sudo -u postgres psql -d venary_beta -c "SELECT client_id, name, redirect_uris, scopes, client_secret_hash IS NOT NULL as has_secret FROM oauth_clients;"`
- `curl -s https://vonix.network/.well-known/openid-configuration | jq` — sanity check discovery.
- `journalctl -u venary -f | grep -i oauth` — live OIDC activity on the issuer.
- `journalctl -u vonix-ai-ops-web -f` — NextAuth token-exchange errors land here.
