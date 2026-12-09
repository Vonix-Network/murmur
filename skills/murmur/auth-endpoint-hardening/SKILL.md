---
name: auth-endpoint-hardening
description: Harden auth and static login/register guest routes.
license: MIT
author: Oro / Vonix
version: 2.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/auth-endpoint-hardening sha256:d790b1713632b2e8; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Auth-endpoint hardening router

Use for email/password signup/login/logout, session lifecycle, membership/RBAC, last-owner protection, tenant URL authorization, SSRF/URL-fetch handlers, and adversarial review of an own-IdP control plane.

## Mandatory invariants

- Login/signup responses and timing must not reveal account existence; unknown-password branches pay the same password-verification cost with a fixed decoy hash.
- Rate-limit by relevant identity/source and fail closed on limiter failure. Use uniform client-visible errors without leaking account state.
- **Derive the limiter key from something that actually distinguishes callers.** A key that falls back to a constant for a whole class of peer (an `"unknown"` arm, a missing-header default, a collapsed origin) puts every one of those clients in a single bucket, so one browser's page load throttles everyone and the warning log shows the same key for all of them. Key on the real peer address or an authenticated principal, and check the logged key on the first rate-limit report — an identical key across distinct clients is the defect, not heavy traffic.
- **Size the budget for the consumer.** A browser console fetches a dozen routes per page view and refreshes state after each action; an API-client budget (tens of requests per minute) throttles ordinary use and looks like a broken app. Keep it per-client, keep it env-tunable, and treat it as a burst guard rather than a quota.
- Sessions are scoped, revocable, rotated after credential changes, and invalidated on compromise; never log or expose session tokens. Store a hash of the session value, not the value, so a stolen store hands over no live session. **Persist them** beside the account file and set the lifetime from how the product is actually used: a console an owner keeps open for weeks must survive a restart, and a 12-hour cookie reads as "it keeps logging me out". Persistence is not optional — an in-memory session table means every deploy signs everyone out.
- Derive tenant/user identity from authenticated context, not request-body IDs. Enforce role/scope server-side and protect the last owner/admin from lockout.
- SSRF validation is structural: allow only intended schemes/hosts/ports, reject userinfo/encoded-IP/DNS-rebinding/private/link-local/metadata targets, and re-check resolved destination as appropriate. Do not forward bearer credentials to untrusted hosts.
- Verify negative tests, timing/error behavior, authorization matrix, audit/read-back, and real build/test output. Source review or a passing unit test alone is not deployment acceptance.

## Route by need

| Need | Reference |
|---|---|
| SSRF/URL validation | `references/ssrf-url-validator.md` |
| admin bootstrap identity | `references/admin-bootstrap-one-time-key.md`, `references/admin-bootstrap-os-identity.md` |
| RLS/data ring | `postgres-rls-multitenancy` |
| process/tool trust ring | `hermes-trust-gating`, `public-support-hermes-bot-hardening` |
| first-run owner claim, session cookies, password storage | `references/first-run-owner-claim-and-session-cookies.md` |
| operator-entered API keys and provider credentials | `references/console-writable-credential-store.md` |
| billing/webhook offline proof | `offline-e2e-harness-for-external-api` |
| importing a live user table, upstream hash/query/schema parity | `references/upstream-schema-and-credential-migration.md` |
| widening a session cookie to a parent domain; rotating an OIDC signing key | `references/session-cookie-scope-and-key-rotation.md` |

For auth/RLS/SSRF production changes load evidence-gated orchestration, require independent review, and keep effects separately owner-authorized.

## Adding a column to a live auth schema

`CREATE TABLE IF NOT EXISTS sessions (...)` carrying the new columns is a **no-op on a
database that already has the table** — no error, no column, and the next write fails with a
generic storage error that reads like an outage. Write an explicit `PRAGMA table_info`
check + `ALTER TABLE`, prove it against the **live** file rather than a fresh test DB, and
give every added column a default so existing rows migrate without a backfill.

Code and verification rules: `references/upstream-schema-and-credential-migration.md`.


Read the upstream hashing code **and its login query** before designing the import, and
match both: the hash keeps the credential valid, the query keeps the identifier resolvable.
Mismatching either one locks out users whose passwords are fine.

Four traps that pass unit tests and fail only against live data:

- **Email-as-identifier.** Upstream often resolves `username OR email`; a username-only
  lookup `401`s everyone who types their email.
- **Username charset.** Real data holds spaces, trailing dots, and addresses in the
  username column; a strict fresh-signup rule silently locks those accounts out.
- **Hardcoded role.** `role: "user".into()` on the login return path demotes every imported
  administrator while the row stays correct.
- **COUNT(*) as proof.** Equal counts hide swapped rows, case collisions, and rotated
  hashes; prove it with a keyed diff on `(identity, hash, role)`.

Full procedure, schema-migration code, and the keyed-diff assertion:
`references/upstream-schema-and-credential-migration.md`.


A cookie-only session means a cross-site form post is authenticated by the browser. The
double-submit pattern is the minimum fix, and it needs **all three** of these to match:

| Value | Where | Readable by JS? |
|---|---|---|
| session token | `HttpOnly` cookie | no — and it must stay that way |
| CSRF token | non-`HttpOnly` cookie | yes, so the app can echo it |
| CSRF token | `x-csrf-token` header on every state-changing request | yes |

Server-side the CSRF value is also stored **against the session row**. Verify cookie ==
header == stored, in constant time, and reject with `403 csrf_failed` if any leg is missing
or mismatched. Storing it server-side is what makes a forged cookie alone useless —
otherwise double-submit degenerates into "the attacker sets both halves".

Apply it to every mutating route including ones that look trivial: marking a thread read
mutates a cursor and belongs in the same set as sending a message.

Do not put an auth token in a URL, and do not put a session token in `localStorage` to make
CSRF "unnecessary" — that trades CSRF for XSS exfiltration.

## A signed-out probe is a normal state, not an error

`GET /api/auth/me` answering **`401` when nobody is signed in** writes a red console error
on every anonymous page view, for a check that succeeded in reporting the truth. The page
is working; the response code is wrong.

Answer `200` with an explicit null shape (`{"account": null, "signed_in": false}`) and let
the client branch on the body. Then make every consumer handle that shape — a nav that does
`res.ok ? json : null` will treat the object as a signed-in account and render a blank
avatar. The check is `data && data.id`.

Keep genuine `401` for routes that actually require a session (the messenger API, not the
identity probe).

## A second service validates the cookie; it does not fork identity

When a new surface (a wiki admin, a dashboard, a console) needs the network's sign-in, the
correct shape is **one identity provider and one session authority**: the new service calls
the provider's verification route server-side with the incoming cookie, and keeps no user
store of its own. A second user table forks identity — the same human gets two accounts,
two passwords, and two audit trails, and nothing ever raises a conflict because each side is
internally consistent.

How to wire it so it is fast and safe:

- **Validate server-side; never forward the cookie to the browser as authority.** The new
  service reads the cookie from the request and calls the provider. The browser is never
  trusted to assert who it is.
- **Cache the verification briefly** (tens of seconds) keyed on a **hash of the cookie value**,
  never the raw token — session material must not sit in a heap dump or an accidental log.
  Bound the cache size. This keeps per-request cost near zero while revocation is felt within
  the TTL.
- **Do not cache a failure as "signed out".** A network error, timeout, or provider `5xx` is
  not evidence that nobody is signed in; caching it signs every user out for the whole TTL
  during a brief provider blip. Return anonymous for that request, uncached.
- **Accept whichever response shape the provider actually emits.** A probe that answers the
  account object when signed in and a null envelope when signed out will make a consumer
  reading only `body.account` report *every* signed-in user as anonymous. Read the account as
  "whatever object carries an id".
- **Take authorization flags from the provider's own fields** (`is_admin`, `role`). The new
  service must not invent a parallel role model, or a demotion on the provider has no effect
  on the satellite.
- **Test the satellite against a stub that reproduces both shapes**, plus signed-out, no
  cookie, cache-hit, and provider-unreachable. Assert `401` for anonymous, `403` naming the
  user for a signed-in non-admin, `200` for an admin.

If the satellite later folds into the provider's process, this contract does not change — an
HTTP call becomes an in-process call and the same rules hold.

## Widening a session cookie's scope is not retroactive — migrate on read

Setting `Domain=.example.com` so a subdomain can see the session cookie fixes **only cookies
issued after the change**. Browsers already signed in keep a host-only cookie: valid on the
site, never sent to the subdomain. And because a signed-in visit to `/login` short-circuits
to the destination instead of rendering the form, **nothing re-issues it** — so the subdomain
reads as signed out forever, with no error, and the login POST that would have fixed it is
the one the user never reaches. Owners report "sign-in bounces in my browser" while every
server-side probe passes, because a probe supplies a fresh cookie.

- **Re-state the cookie on the identity probe.** `GET /api/auth/me` is the one request every
  signed-in page makes; re-emitting the presented token with the widened `Domain` upgrades a
  browser on its next page view, and is idempotent for a client that already has it.
- **Never mint a cookie for an unauthenticated call**, and write the **clearing** cookie with
  the same `Domain` it was set with or sign-out leaves the scoped copy behind.
- **Emit `Domain` only for real registrable hosts** — omit it for `localhost`, single-label
  hosts and IP literals, where browsers reject the attribute. Anchor the match
  (`host == apex || host.ends_with(".apex")`), never `contains`.
- **A client can hold BOTH copies and send the stale one first.** Reading the first `name=`
match in the `Cookie` header lets a stale value shadow a live session, which looks identical
to the pre-migration bug. Parse every occurrence in header order and return the first that
resolves; test both orderings plus stale-only.
- **State the cost to the owner:** widening means every subdomain receives the cookie and
could overwrite it.

Full code, domain-computation helper, and the end-to-end browser migration checklist:
`references/session-cookie-scope-and-key-rotation.md`.

### A `next` guard that accepts only relative paths drops cross-subdomain returns

`next.startsWith("/") && !next.startsWith("//")` is correct and stays — but it makes a
legitimate `?next=https://sub.example.com/` impossible, so login lands on the page's default
and the user reports "it takes me to the wrong place". Widen with an **exact-host
allowlist**, never "any absolute URL": honour only `https:`, no userinfo, no port, and
`hostname` on the list. Check the hostname, not the URL prefix. Pin the refusals (`http:`,
an explicit port, `user@host`, `//evil.test`, `javascript:`) in a test that runs the shipped
function.

## A signing key is not rotatable until the publication path honours the grace window

Two defects make rotation either unverifiable or actively destructive, and both pass a code
read because each looks reasonable alone:

- **A JWKS route that calls `getActiveKey()` to answer decrypts the private half.**
  Verification needs only the **public** JWK, which is stored in plaintext. When the envelope
  cannot be opened the whole endpoint 500s and every client loses verification — reported as
  "auth is broken everywhere" with no cause named. Publish stored public keys; generate only
  when none exists.
- **A filter of `retired_at IS NULL` contradicts a rotation that sets `retired_at` in the
  FUTURE.** `retired_at = now + grace` means the old key is still "not retired", so a naive
  filter drops it instantly (invalidating every live token — the opposite of the overlap the
  constant exists for) or keeps it forever. Publish `retired_at IS NULL OR retired_at > now`.
- **An uncaught decrypt rejection in a token path crashes the process.** Fail the request,
  not the service.
- **A key sealed by the wrong KEK only fails in the service.** Key resolution falls back to
  a derived or hardcoded secret when the real one is absent, so a key generated without the
  service's environment decrypts **in the generating process** and not in the service.
  `sudo -u <user>` does not inherit systemd's `EnvironmentFile`; pass the variables
explicitly, refuse to run without them, and verify signing from a **second process** started
the same way. A bad seal cannot be repaired — delete the row and regenerate.

Rotation order, assertion set, and the environment-passthrough recipe:
`references/session-cookie-scope-and-key-rotation.md`. Add a boot-time decrypt check with the
rotation: a key can be unusable for months because nothing touches it until someone signs in.

## Security headers only on a trustworthy origin

`Strict-Transport-Security` and `Cross-Origin-Opener-Policy` are defined only for
potentially-trustworthy origins (HTTPS, or `localhost`/`127.0.0.1`). Sending them over plain
HTTP on a LAN address produces the browser warning *"the header has been ignored, because
the URL's origin was untrustworthy"* on every single response, while providing zero
protection.

Gate them on the actual scheme, and treat loopback as trustworthy and a LAN IP as not:

```rust
let https = is_https(headers) || host_is_loopback(headers);
if https {
    h.insert("cross-origin-opener-policy", "same-origin");
    h.insert("cross-origin-resource-policy", "same-origin");
    h.insert("strict-transport-security", "max-age=31536000; includeSubDomains");
}
```

`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy` and
`Content-Security-Policy` are meaningful on any scheme and stay unconditional. Verify both
branches by probing with and without `X-Forwarded-Proto: https` and with a loopback vs LAN
`Host` header.

## Rate limiting that survives a restart

An in-memory failure counter is reset by every deploy, which hands an attacker a fresh
allowance precisely when the service is most unsettled. Keep the counter in the same durable
store as the sessions, keyed on both the targeted account **and** the source address so a
single-account attack and a spraying attack are both slowed.

```sql
CREATE TABLE IF NOT EXISTS login_attempts (
  key TEXT PRIMARY KEY, failures INTEGER NOT NULL DEFAULT 0,
  first_ts INTEGER NOT NULL, last_ts INTEGER NOT NULL
);
-- keys: 'user:<name>' and 'ip:<addr>'
```

Clear the counters on success, reset the window when `first_ts` is older than the window,
and mutation-prove it: a test must reopen the store and confirm the block still applies.

## Password reset tokens: hash at rest, single use, no enumeration oracle

- Store **sha256 of the token**, never the token. A database read must not hand over a
  working reset link. Assert in a test that the raw token appears in zero rows.
- Mark `used_ts` with a conditional update (`UPDATE … WHERE token_hash = ? AND used_ts IS NULL`)
  and require `changed == 1`, so two concurrent redemptions cannot both succeed.
- Revoke **every session** for the account on a successful reset, as on a password change.
- `POST /api/auth/forgot-password` must answer **identically** for a known and an unknown
  address, or it is an account-enumeration oracle. Deliver the token out of band; never
  return it in the response body. A log line is acceptable only when mail delivery is not
  yet wired, and must say so.
- Refuse to set the same password again (`password_unchanged`) rather than silently
  accepting a no-op change.

## Verification checklist for this class

```text
[ ] every post-v1 column proven present on the LIVE database file, not a fresh test DB
[ ] schema migration is idempotent and re-runnable
[ ] upstream hash algorithm + cost read from source before the import design
`[ ] imported rows log in with their existing password (no reset) — tested
[ ] login accepts every identifier the upstream accepted (email AND username) — tested
[ ] username validator accepts every username that already exists upstream
[ ] imported admin logs in with role intact (not silently demoted)
[ ] keyed diff vs upstream: 0 missing, 0 extra, 0 hash, 0 role mismatches
[ ] re-running the import updates, never duplicates
[ ] CSRF: missing / wrong / cookie-only all rejected; correct reaches the handler
[ ] CSRF enforced on every mutating route, including cursor updates
[ ] signed-out /me is 200 with an explicit null body; 401 reserved for gated routes
[ ] HSTS and COOP suppressed on non-trustworthy origins, present over HTTPS/loopback
[ ] rate-limit counter survives a process restart (tested by reopening the store)
[ ] reset token hashed at rest, single-use, expires, and revokes sessions
[ ] forgot-password answers identically for unknown addresses
```

## Sign-in routes must not be gated by the auth they satisfy

When adding username/password auth to a service that already gates every route, the
sign-in endpoints themselves must be exempt. Gating `status`, `setup`, `login`, and
`logout` behind the same check makes the deployment unclaimable and unloggable: a
client with no session gets 401 from the endpoints that exist to give it one.
Nothing else about the feature is wrong, so unit tests stay green and only a live
request reveals it. Exempt by exact `(method, path)` match rather than by path
prefix, keep the exemption list adjacent to the check, and leave every other route
gated.

Corollary for the tests: assert this against a server built with the restrictive
auth mode. A loopback-only or disabled-mode fixture authorises every caller by
design, so the same assertion tests nothing. Configure whatever the restrictive
mode reads at authorize time as well — an unset token variable correctly returns a
server-misconfiguration status, which masks the client behaviour under test.

See `references/first-run-owner-claim-and-session-cookies.md` for the claim flow,
password and session storage parameters, and the full verification matrix.

## An unauthenticated visitor must be SENT, not covered

Serving the product shell before auth and then showing a sign-in dialog over it is
the same defect as a gated sign-in route, seen from the other side. The browser gets
the whole app — titles, panels, chrome — with a modal on top, and the visitor is left
deducing what the deployment's state is. Unauthenticated navigation works, so no
error appears and every API test still passes.

- **Let the server route on state**, before it sends a page: no owner yet → the setup
  page; claimed and signed out → the login page; live session or valid token → the
  shell. Keep the pages themselves exempt from the redirect or the browser loops.
- **Exempt every address the redirect targets, by exact match** — the login and setup
  pages, the registration alias, and all static assets. A redirect that catches its
  own destination is an infinite loop, and a redirect that catches `/ui/*.css`
  produces a blank page instead of a broken one.
- **Carry the destination** (`?next=`) so a deep link survives sign-in.
- **Only redirect in the mode that actually enforces auth.** In loopback or disabled
  mode the peer is already trusted and the deployment may have no account at all; a
  redirect there invents a gate that does not exist.
- **Delete the duplicate surface rather than hiding it.** Two sign-in paths means the
  wrong one eventually ships. Remove the in-page modal, keep a no-op fallback for
  callers that still reference it, and turn a `401` from a data call into a navigation
  to the login page instead of an empty console.
- Assert all four states in one test against a restrictive fixture: unclaimed root →
  setup, claimed root → login, login and setup render (no loop), authenticated request
  → the shell. Four copies of the same 302 assertion is what catches a mode that
  redirects when it should not.

## One shared secret with no revocation is not a credential system

A deployment that accepts exactly one owner secret — one env var, one value — has no way to
withdraw *one* credential. Revoking an agent, a contractor, or a test token means rotating the
shared secret, which signs the owner out too. That is a production weakness independent of any
bug, and the fix is small:

```bash
# primary stays exactly as it is; extras are additive and individually removable
ZEON_AUTH_TOKEN_ENV=<primary var>          # unchanged
ZEON_AUTH_EXTRA_TOKENS=<tok-a>:<tok-b>     # colon-separated, revoke by deleting one entry
```

Rules for the accept path:

- **Compare every candidate in constant time and do not break on a match.** Record the hit and
  keep comparing, so the number of comparisons cannot reveal which entry matched.
- **Skip empty entries — and treat that as a security requirement, not tidiness.** A trailing
  separator must not make an empty bearer authenticate. This is the one case a test must pin
  explicitly; it is the difference between "the list has a blank item" and "any empty token is
  accepted".
- **Keep the extra token scope-equal to the primary** unless the product needs roles. Do not
  invent a second permission model to solve a revocation problem.
- **Mutation-prove the loop.** Forcing the comparison to grant unconditionally must fail the
  empty-entry test and the multi-token test; if both stay green the tests are vacuous.

### A bearer is a device or an owner — decide which, per route

When a service accepts both owner credentials and paired-device tokens, both arrive as
`Authorization: Bearer` and are **not the same identity**. Collapsing them sends an owner
credential through device-only checks — a per-session grant an owner never holds — so the owner
gets `403 device_session_grant_required` on routes that should simply work, while every unit
test stays green.

- **Classify the bearer explicitly** (`Owner` / `Device { token }` / none) in one place, rather
  than re-deciding at each route.
- **An owner identity skips device grants; a device token keeps them.** The device grant is what
  stops one paired device reading a session it was not given — removing that check to make the
  console work would be the wrong fix.
- **Test both directions in the same suite**: an owner credential reaches the route *and* a
  device bearer without a grant still gets its refusal. A test that only covers the owner side
  proves the check was deleted rather than scoped.

### Issue a short-lived extra credential for testing instead of using the owner's

When an agent or a reviewer needs live access, mint a separate credential and remove it before
release, rather than handing over the owner's secret or weakening the guard:

- Label it for what it is (`<purpose> token — REMOVE BEFORE RELEASE`) and give it an expiry.
- Store it in the same hashed form the product already uses — never plaintext beside the store.
- Wire it through an additive mechanism (an extra-token env var, a systemd drop-in) so **revoking
  is deleting one file/line plus a reload**, and the owner's own session is untouched.
- Tell the worker it is temporary and must not become a dependency: no code may assume it exists.
- Verify three directions before relying on it: the extra credential works, the owner credential
  still works, and a wrong credential is still refused.

## Cross-service authentication diagnosis

For an authentication regression that crosses a frontend, identity provider, and application backend, trace the full request path before assigning a root cause:

1. Use `project-locations` to resolve the live target and canonical source, then record the deployed revision and active artifact. Keep the login/UI host, identity API host, and application host distinct; do not infer that a beta UI hostname owns or replaces the application's runtime.
2. Map the contract by responsibility: login UI, identity/session authority, application-side session or token validation, stable-user mapping, and authorization checks. An API alias is not a separate identity authority.
3. Compare candidate evidence with live evidence. Confirm the exact candidate was activated before attributing a production regression to its build. Static tests, disposable loopback probes, and candidate acceptance do not prove browser-to-identity-provider-to-live-backend behavior.
4. Check the integration prerequisites that can turn a valid identity into an apparent guest: issuer/audience/client registration, cookie domain/path/SameSite/Secure and credentialed CORS behavior, proxy routing, token/session introspection, and the identity-link or mirror row. Inspect only the minimum metadata needed and never collect credentials or session payloads.
5. Exercise guest, valid-session, expired-session, and unmapped-identity cases against the exact candidate and live path where authorized. Record status/body class, redirects, cookie metadata (not values), backend identity, and whether the request reached the intended service. Separate confirmed findings from hypotheses and historical observations.

Do not call an auth defect a deployed regression until live routing and activated candidate identity are verified. If the issue involves protected auth source/configuration or production state, classify the data and risk first, use the approved classifier route, and stop before protected inspection when that route or required authority is unproven.

## Static guest-only auth pages

For a static or client-hydrated site whose existing session client exposes a safe `ensureBoot()`/`me()` probe, use the shared auth shell as the single guest-route guard. Opt in only the login and registration forms with an explicit `guestOnly` prop; do not broaden the guard to password-reset, forgot-password, or 2FA routes unless their session contract is separately proven. On mount, no-op when the flag is absent, await the existing session probe, and redirect only on a confirmed user. Preserve null/error behavior so signed-out visitors still receive the SSR form and transient auth-service failures do not destroy the login path. Use the existing safe `next` helper, normalize same-origin `/login` and `/register` targets to `/` to prevent loops, and use `location.replace` so the guest route is not left in history. Keep the auth client, API endpoints, credential handling, submit flows, and post-login redirects byte-identical unless the requirement explicitly includes them.

For this class of change, validate both the visible signed-out path and the authenticated guard: compare the exact source delta against a frozen base, build/typecheck, inspect generated route HTML for one visible form and required fields, assert the compiled guard bundle contains the redirect, and run independent review against the pinned candidate. If a real authenticated browser session is unavailable, record that limitation explicitly; source and compiled-bundle evidence must not be reported as a browser-session result. A production publish still requires separate owner effect authority, a byte-preserving rollback, and fresh public verification. See `references/static-guest-auth-route-guards.md` for the reusable implementation and evidence recipe.

## Preserved Oro rules

These rules come from the Oro version of this skill and are not in the
upstream text. Keep them: they encode operator-specific authority and
effect boundaries.

- Sessions are short-lived, scoped, revocable, rotated after credential changes, and invalidated on compromise; never log or expose session tokens.
