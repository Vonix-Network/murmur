# Widening a session cookie's scope, and rotating a signing key

Two migrations that look like config changes and are actually multi-system failures:
moving a session cookie to a shared parent domain, and replacing an OIDC signing key.
Both pass unit tests, both fail only against real browsers or a supervised service.

---

## Part 1 — Session cookie scope widening

### Why the obvious change is not enough

Setting `Domain=.example.com` on the session cookie makes it visible to subdomains — for
cookies issued **after** the change. Every browser already signed in keeps a host-only
cookie. And a signed-in visit to `/login` typically short-circuits to the destination
instead of rendering the form, so **no POST happens and nothing re-issues the cookie**.

The result: the subdomain reads as signed out with no error, indefinitely, and the only
path that would have fixed it is the login POST the user never reaches.

Owners describe it as "sign-in bounces in my browser, no error shown". Every server-side
probe passes because a probe supplies a fresh cookie — this is a client-state bug that
looks like a server bug.

### The fix: migrate on read

Re-state the presented token with the widened `Domain` on the identity probe:

```rust
// GET /api/auth/me — the one request every signed-in page already makes
match current_account(&st, &headers) {
    Ok(Some(acc)) => {
        let mut res = Json(acc).into_response();
        if let Some(token) = cookie_of(&headers) {
            if let Some(domain) = cookie_domain(&headers) {
                if let Ok(hv) = HeaderValue::from_str(
                    &session_cookie(&token, is_https(&headers), Some(&domain))) {
                    res.headers_mut().append(SET_COOKIE, hv);
                }
            }
        }
        res
    }
    Ok(None) => /* 200 with an explicit null body, no cookie */,
    Err(e) => /* 5xx, distinct from anonymous */,
}
```

Properties that matter:

- **Idempotent** for a client that already has the scoped copy.
- **Gated on a resolved session** — never mint a cookie for an anonymous call.
- **Scope computed per request**, so loopback testing still gets a host-only cookie.

### Computing the domain attribute

```rust
fn cookie_domain(headers: &HeaderMap) -> Option<String> {
    let host = headers.get(HOST)?.to_str().ok()?
        .split(':').next()?.trim().to_ascii_lowercase();
    if host.is_empty() || host == "localhost" || host.parse::<IpAddr>().is_ok() {
        return None;                       // browsers reject Domain on these
    }
    if host == "example.com" || host.ends_with(".example.com") {
        return Some("; Domain=.example.com".to_string());
    }
    None
}
```

Anchor with `ends_with(".example.com")`, not `contains` — `evil-example.com` and
`example.com.attacker.test` must not qualify. Strip the port before matching, and treat
IPv6 (`[::1]:8123`) as an IP literal.

**Clearing must carry the same `Domain`.** A sign-out that omits it leaves the scoped copy
behind, and the next request is still authenticated.

### A browser can hold both copies, stale first

During and after a widening a client can carry the host-only cookie *and* the scoped one,
sending both under the same name. Reading the first `name=` match lets a stale value shadow
a live session — presenting identically to the pre-migration bug.

```rust
pub fn cookie_tokens(headers: &HeaderMap, name: &str) -> Vec<String> {
    // every occurrence, in header order
}

pub fn resolve_headers(headers: &HeaderMap) -> Result<Option<SiteUser>, String> {
    for token in cookie_tokens(headers, SESSION_COOKIE) {
        if let Some(user) = resolve(&token)? { return Ok(Some(user)); }
    }
    Ok(None)                       // unknown, expired, or none -> anonymous
}
```

Test **both orderings** — `stale; live` and `live; stale` — plus stale-only. An
implementation that passes only the convenient ordering is the defect, and a same-process
unit test will happily pick the ordering you wrote.

### Migration checklist

```text
[ ] Domain emitted for the apex and every subdomain; omitted for localhost/IP/single-label
[ ] host match anchored (evil-apex and apex.attacker do NOT qualify)
[ ] re-issue gated on a resolved session; anonymous call mints nothing
[ ] clearing cookie carries the same Domain it was set with
[ ] both duplicate-cookie orderings resolve the live session; stale-only is anonymous
[ ] server-side proof: raw response shows `Domain=.example.com` on the identity probe
[ ] end-to-end proof: seed ONLY a host-only cookie in a real browser, click through
    login -> destination, assert the scoped cookie now exists and the surface is signed in
[ ] widen-scope risk stated to the owner (every subdomain receives the cookie)
```

The end-to-end browser step is not optional. Server-side header inspection proves the
server emits the attribute; it does not prove a browser adopts it on the path the user
takes.

---

## Part 2 — Post-auth destination guards

A guard of `next.startsWith("/") && !next.startsWith("//")` is correct and must stay, but
it also makes a legitimate cross-subdomain return impossible, so login lands on whatever
default the page hardcodes (often an unrelated product page) and the user reports "it takes
me somewhere else".

Widen with an **exact-host allowlist**:

```js
const NEXT_HOSTS = ["sub.example.com"];

function nextUrl() {
  const next = new URLSearchParams(location.search).get("next");
  if (next && next.startsWith("/") && !next.startsWith("//")) return next;
  if (next) {
    try {
      const u = new URL(next);
      if (u.protocol === "https:" && !u.username && !u.password
          && !u.port && NEXT_HOSTS.includes(u.hostname)) return u.toString();
    } catch (_) {}
  }
  return DEFAULT_PATH;
}
```

Test the shipped function (slice it out and run it, do not duplicate the logic) against:
`/relative`, `https://allowed.example/`, and the refusals — `http://allowed.example/`,
`https://allowed.example:8443/`, `https://allowed.example@evil.test/`, `//evil.test/`,
`javascript:alert(1)`.

---

## Part 3 — OIDC signing-key rotation

### Two defects that make rotation unsafe, both invisible to a code read

**1. A JWKS route that calls `getActiveKey()` decrypts the private half to answer.**
Verification only needs the **public** JWK, which is stored in plaintext. When the envelope
cannot be opened the entire endpoint 500s, every dependent client loses verification, and
the symptom is "auth is broken everywhere, cause unknown" — traced to a function called
incidentally. Publish stored public keys; generate only when none exists at all.

```js
router.get('/oauth/jwks', async (_req, res, next) => {
  try {
    let ks = await keys.publicJwks();
    if (ks.length === 0) { await keys.getActiveKey(); ks = await keys.publicJwks(); }
    res.json({ keys: ks });
  } catch (e) { next(e); }
});
```

**2. A publication filter of `retired_at IS NULL` contradicts a rotation that sets
`retired_at` in the future.** `rotateKey()` writing `retired_at = now + grace` means the old
key is still "not retired" — so a naive filter either drops it instantly (invalidating every
live token, the opposite of the overlap the constant describes) or keeps it forever.

```js
const now = new Date().toISOString();
await db.all(`SELECT public_jwk FROM oauth_jwks
               WHERE retired_at IS NULL OR retired_at > ?
               ORDER BY created_at DESC`, [now]);
```

Prove with three cases: live key published · grace-window key still published · expired key
dropped. Plus `activeKeyId()` returning only the live key.

**3. An uncaught decrypt rejection in a token path crashes the process.** Confirmed live: a
token exchange threw `Unsupported state or unable to authenticate data` from
`decryptPem` -> `getActiveKey` -> `issueTokens`, and the service exited under systemd. A key
that cannot be decrypted must fail the request, not the service.

### A key sealed by the wrong KEK only fails in the service

Key code typically resolves its KEK in this order: config store -> env var -> **derived
fallback from another secret** -> hardcoded dev default. A script run without the service's
environment silently takes the fallback, and `getActiveKey()` **in that same process
succeeds** — it just used the KEK it chose. The failure appears only when the supervised
service reads the row, and in a token path that is the process crash above.

Measured shape: `sudo -u <svcuser> node rotate.js` drops the unit's `EnvironmentFile`, so the
new key was sealed with `sha256('fallback:' + JWT_SECRET)` where `JWT_SECRET` was unset — the
hardcoded dev secret. Writes succeeded, the rotation script reported success, and the service
died on the next token request.

Rules:

- **Pass the service environment explicitly.** `sudo -u <user>` does not inherit systemd's
  `EnvironmentFile`; `sudo -E` is refused as "preserving the entire environment is not
  supported". Enumerate the vars:

  ```bash
  set -a; . /etc/<svc>.env; set +a
  exec sudo -u <svcuser> env DB_HOST="$DB_HOST" DB_PORT="$DB_PORT" DB_USER="$DB_USER" \
      DB_NAME="$DB_NAME" DB_PASSWORD="$DB_PASSWORD" \
      OIDC_KEK="${OIDC_KEK:-}" JWT_SECRET="${JWT_SECRET:-}" node "$1"
  ```

- **Refuse to run when the KEK variables are absent**, rather than letting the fallback win.
- **Verify from the service's side**, not the script's: sign a token and verify it against
the published JWKS, or call the decrypt path in a second process started the same way.
- **Delete and regenerate on a bad seal.** A key cannot be re-sealed; the row is unusable.
- **After rotating, exercise the real token endpoint.** Authorize a real client, exchange a
  code, and check `access_token` + `id_token` exist, carry `alg: RS256`, the right `iss`, and
a `kid` matching the live key.

### Rotation procedure

1. Patch and deploy the two publication defects **first** — rotating before that either
   cannot be verified or invalidates live tokens.
2. Record the before-state (`kid`, `created_at`, `retired_at` for every row).
3. Rotate with grace: old key `retired_at = now + grace`, new key active.
4. Assert: new key published · old key still published · token signed by the new key verifies
   against the published set · `activeKeyId()` is the new key.
5. Exercise the real token endpoint end to end.
6. Confirm the dependent clients' authorize route now returns a *login redirect* rather than
   `unknown client_id`, and that an unknown client and an unregistered redirect URI are still
   refused.

### Boot-time health beats a 500 nobody exercises

A signing key can be undecryptable for months without a single log line, because nothing
touches it until someone signs in. A startup check that decrypts the active key once and
logs a loud, named failure turns a silent five-month outage into a first-restart alert. Add
it with the rotation, not after.
