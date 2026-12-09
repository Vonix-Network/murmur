# Rendered evidence for a sign-in-gated surface

An admin console or operator surface usually sits behind auth. `curl -w '%{http_code}'`
then only ever reports the redirect, and a headless browser screenshots the login
page. Use a throwaway account to render the real thing — bounded, auditable, and
deleted afterwards.

Do this only when the owner has authorized temporary logins for review purposes.
It is an evidence procedure, not an authorization to create standing accounts.

## Preconditions

- Headless browser with a fixed debugging port:
  `google-chrome --headless=new --disable-gpu --no-sandbox --password-store=basic --remote-debugging-port=9333 --window-size=1440,900 --user-data-dir=<scratch>/chrome-profile about:blank`
  `--password-store=basic` is required or Chrome stalls probing the keyring.
- The CDP client from this skill: `scripts/cdp_probe.py` (stdlib only).
- Know the server's real redirect for anonymous callers first, so you can prove
  the gate works and later prove you got past it legitimately.

## Procedure

1. **Register through the real endpoint**, not by inserting a row — the password
   hash and defaults must come from the product's own code path.
   `POST /api/auth/register` with the exact body shape the handler declares.
   Read the handler's request struct before writing the payload: an extra field
   that the struct does not declare is rejected (often 422), which looks like a
   validation rule and is actually a shape mismatch.
2. **Send a browser `User-Agent`.** A bare stdlib HTTP client can be refused by
   the CDN edge (Cloudflare returns `403` with a non-HTTP error code) before the
   request ever reaches the app. This is an edge rule, not an app control — use a
   normal browser UA rather than elaborating a bypass.
3. **Elevate the throwaway account by direct DB update**, scoped so it cannot
   touch a real account:
   `UPDATE accounts SET role='superadmin' WHERE id=? AND username LIKE 'uitest-%'`
   The `LIKE` guard is mandatory. Record the returned `id` for cleanup.
4. **Log in through the real endpoint** and take the session cookie from
   `Set-Cookie`. Write it to a `chmod 600` scratch file; never print the password
   or the cookie value into the transcript.
5. **Feed the cookie to the browser** with `Network.setCookie`
   (`domain` = the real host, `path: '/'`, `secure`, `httpOnly`, `sameSite: 'Lax'`),
   then set device metrics **before** navigating so responsive rules evaluate at
   the target width on first paint.
6. **Confirm the identity you got**, not just a 200: an `/api/<admin>/me`-style
   route should report the role and a non-empty permission list. A 200 on the
   shell alone does not prove the privileged path rendered.

## Cleanup — mandatory, and verify it

Delete the sessions **and** the account; removing the account may not cascade the
sessions, leaving a live cookie behind.

1. `DELETE FROM sessions WHERE account_id=?`, then
   `DELETE FROM accounts WHERE id=? AND username LIKE 'uitest-%'`.
2. Re-read the old cookie against a privileged route — it must now return 401.
3. Re-read the account count and assert it returned to its pre-test value, and
   that zero accounts match the throwaway prefix.
4. Remove the scratch credential files.

Report the cleanup result as evidence (`sessions removed`, `accounts removed`,
count restored, old cookie 401). An unverified cleanup is not a cleanup.

## While rendering

- Wait for boot rather than screenshotting on first paint: poll `document.readyState`
  and a known data-bound field, and re-measure at a later sample. A near-black or
  empty first capture is usually a paint that has not finished, not a bug.
- Navigate to each pane you intend to judge and re-measure there; see the
  hidden-pane 0×0 trap in the parent SKILL.md pitfalls.
- Keep full-resolution originals per viewport and state plainly which surfaces
  were not exercised (dark mode, write paths, other roles).
