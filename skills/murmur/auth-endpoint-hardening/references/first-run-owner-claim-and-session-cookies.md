# First-run owner claim and browser sessions

For a self-hosted service that has no user database yet: one owner account, a
browser session cookie, and a pre-shared token for automation. Covers the claim
flow, password storage, session storage, and the verification matrix.

## Shape

Three ways in, in the order a deployment needs them:

1. **First-run claim.** No account file means the service is unclaimed. The first
   browser to reach it may set a username and password, once. After that, setup
   refuses for everyone, so a later visitor cannot take over an idle deployment.
2. **Browser session.** Correct credentials mint a session cookie.
3. **Pre-shared token.** Kept as a separate lane for scripts and automation, so
   rotating one credential does not break the other.

## Password storage

- PBKDF2-HMAC-SHA256 with a per-account random salt (16 bytes) and a high round
  count (200k+ is a reasonable floor for interactive login). Derive to 32 bytes.
- Compare with a constant-time function. A short-circuiting compare leaks the
  correct prefix through timing.
- On a wrong **username**, still run the derivation against the stored salt so the
  failure path costs the same as a wrong password. Otherwise the response time
  answers "does this account exist".
- Never log, return, or persist the plaintext. Write a test that reads the account
  file back and asserts it does not contain the submitted password — that is the
  assertion that catches an accidental `Serialize` on the wrong struct.
- Serialise only `{ username, salt_hex, verifier_hex, rounds, created_s }`.

## Session storage

The cookie is a random 256-bit value. Store **SHA-256 of the cookie**, keyed by
that hash, and never the value itself. A stolen account/session file then holds
no usable token. Verify by hashing the presented cookie and looking that up.

- Cookie flags: `HttpOnly; SameSite=Strict; Path=/`, `Max-Age` matching the
  server-side TTL.
- **Persist the session table beside the account file**, same atomic write and same
  `0600`. An in-memory-only table signs every user out on each restart, which the
  owner experiences as "the login does not stick" rather than as a design choice.
  Only the hashes are persisted, so the file is no more sensitive than the account
  file it sits next to.
- **Size the lifetime from real use.** A console an owner keeps open for weeks wants
  weeks, not hours; a 12-hour default is the reason a working login feels broken.
  Bound it (30 days is a reasonable ceiling for an owner console) rather than making it
  infinite.
- **Drop expired entries when the table loads**, not only on lookup, so a server that
  was down past a session's life cannot resurrect it. Make sign-out persist
  immediately, or a restart undoes the sign-out — the one operation that must never
  be silently reversible.
- **Derive the session path in exactly one place.** A load that reads the *account*
  path by mistake finds no sessions and behaves identically to the old in-memory
  version, so the feature looks implemented and does nothing. Prove the whole path
  with a restart test and by mutation: neutralise the load and the test must fail.
- Sweep expired sessions on every lookup, then bound the table (a fixed maximum,
  evicting the oldest) so a login flood cannot grow memory without limit.
- Sign-out removes the entry and sets `Max-Age=0` on the same cookie.
- Forge tests: empty string, short hex, and a correctly-shaped 64-char hex value
  must all fail. A shape check alone is not verification.
- Restart tests, all of which need a real temp state directory: a session minted by
  one store still verifies in a store opened on the same path; a signed-out token does
  not come back; an entry rewritten with a past expiry is dropped on load; the raw
  cookie never appears in the file.

## The store needs a path with no configuration

A credential or session store that resolves to `None` unless a workspace or explicit
file is configured is **memory-only by default** — so the account itself does not
survive a restart and the deployment silently unclaims itself. Resolve in the order
*explicit file → workspace → the deployment's own home*, and make the last fallback
unconditional.

Take the home from the **running configuration**, not from a process-wide default.
Two deployments on one host must not share an owner, and a test that gives its server
a temporary home must get a temporary store with it — a global default makes every
test in the crate share one account file, and the fixture that deliberately relied on
"no path, therefore memory-only" starts colliding. Pin the fallback with a test and a
mutation, or it regresses the moment someone refactors the resolver.

## Account file writes

Write to a sibling temp file, set mode 600 on unix, then rename into place. A
crash mid-write must not leave a truncated account that locks the owner out.

## The circular-gate defect

**The sign-in routes must be exempt from the authorization check they exist to
satisfy.** Gating `/api/auth/status`, `/api/auth/setup`, `/api/auth/login` and
`/api/auth/logout` behind the same check as every other route makes the
deployment unclaimable: a browser with no session receives 401 from the endpoints
that would give it one. Nothing else about the feature is broken, so every unit
test stays green and only a live request reveals it.

- Exempt by exact `(method, path)` match, not by prefix. A prefix rule on
  `/api/auth` invites a later route being added under it that should be gated.
- Keep the exemption list beside the check so the two cannot drift.
- Everything else still requires a session or the token, including read-only
  routes.

## Test the gate in the mode that enforces it

A route test that asserts "unauthenticated access returns 401" against a server
built with a loopback-only or disabled auth mode asserts nothing: the peer is
already authorised by design, so the check never runs and the assertion fails for
the wrong reason — or passes for the wrong reason in the inverse case.

Build a dedicated fixture with the **restrictive** mode (`AuthMode::Required` or
equivalent), and configure whatever that mode reads at authorize time (a token env
var, a key path). An unset variable in that mode correctly reports a server
misconfiguration (500), which masks the client-side behaviour under test.

Minimum matrix, all against the restrictive fixture:

| Case | Expect |
|---|---|
| `status` before any claim | 200, `setup_required: true` |
| a data route with no session | 401 |
| setup with a short password | 400, `weak_password`, nothing claimed |
| setup valid | 200, session cookie set |
| setup again | 409, `already_claimed` |
| login wrong password | 401 |
| login correct | 200, new cookie |
| `status` with cookie | `signed_in: true`, correct username |
| account file on disk | contains no plaintext password |

## Rate limiting alongside auth

See the client-key rule in the parent skill. Two failures belong together here
because they present identically to a user as "rate limited" on a normal page
load: a key that collapses all clients into one bucket, and a budget sized for an
API client rather than a browser console.
