# Cross-subdomain auth & login redirect convention

_Source: `vonix/vonix-network/SKILL.md` split from staged optimization 20260702T230816Z._

All subdomains route the user to `vonix.network/login` (Astro Svelte LoginForm) to sign in,
then bounce them back. The protocol is **`?next=<absolute-or-relative-URL>`**:

- **Astro** `vonix.network/login` (canonical): uses `nextUrlFromLocation()` in
  `VonixNetworkHome-v13-work/src/lib/auth.ts`. Accepts same-origin paths OR any
  `*.vonix.network` URL; rejects everything else (open-redirect safe).
- **Legacy in-app login** at `social.vonix.network/login`
  (`VenaryService/public/js/pages/auth-login.js`): also honors `?next=` with the
  same validation; kept `?redirect=admin` as a legacy alias for the admin subdomain.

When adding a new "Sign in" CTA on any subdomain:
```js
href: 'https://vonix.network/login?next=' + encodeURIComponent(window.location.href)
```
On logout from a subdomain (where you want to land back there after re-auth):
```js
window.location.href = 'https://vonix.network/login?next=' + encodeURIComponent(window.location.origin + '/');
```
**Never** invent a new query name (`?redirect=`, `?return=`, `?continue=`); centralizing on `next=` is the convention.
