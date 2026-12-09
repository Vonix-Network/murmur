# Admin bootstrap: owner-corrected one-time Access Key

## Canonical semantics

The owner’s “Access Key” is a real, human-enterable credential, not merely an epoch switch or an internal pairing code:

```text
Authorized local TUI
  -> generates xxxxx-xxxxx-xxxxx-xxxxx
  -> operator enters key once on HTTPS dashboard
  -> server atomically consumes key
  -> server activates separate two-hour admin session/JWT
```

The key should be short-lived (for example, ten minutes), single-use, rate-limited, accepted only in a bounded POST body, and never placed in a URL, redirect, browser history, access log, referrer, or ordinary application log. Store only a keyed digest/HMAC with an epoch/binding record. Use a CSPRNG and validate the exact documented display alphabet after normalization.

## Required binding and session properties

- The issuance path must derive the operator identity from the local OS boundary (for example, Unix peer credentials), never from request JSON or CLI arguments.
- Persist the UID and immutable username snapshot with the bootstrap record; verify the allowlist and linked application user remain enabled and authorized.
- The exchange must atomically validate, consume, mint the session, and append the audit event. Prove single-use under concurrent exchange.
- Use a separate admin credential domain and cookies from customer sessions. An opaque server-side session is acceptable and often stronger than a self-contained JWT.
- Enforce two-hour absolute expiry, a shorter idle expiry, logout, rotation/epoch revocation, and immediate disable/demotion/banned-user checks on every admin request.
- If using CSRF double-submit, either bind the CSRF value to the server-side session or do not persist an unused digest. Enforce read/act scopes on every admin handler, not only on rotation.
- The dashboard bootstrap route must bypass ordinary customer-login redirects only for the bootstrap page; all subsequent admin pages use the admin extractor.

## Acceptance gates

1. Key shape, alphabet, entropy, normalization, and HMAC-only storage tests.
2. Replay, expiry, rotation, concurrent exchange, and attempt-rate-limit tests.
3. UID spoofing, root/sudo attribution, disabled allowlist, banned user, and demoted admin tests.
4. Customer session cannot satisfy an admin route; read-only session cannot mutate.
5. CSRF cookie/header mismatch and session-binding tests; exact Origin/body-only exchange tests.
6. Migration assertions prove the application role cannot read or mutate bootstrap/session/audit tables outside the intended access path.
7. Audit immutability and secret-redaction tests.
8. Actual local socket/systemd operator path is documented and tested; source presence alone is not runtime proof.
9. Any legacy static admin bearer is retired or explicitly tracked as a blocking residual path.

## Review lesson

A candidate can compile and pass basic key-shape tests while still failing authorization. Always inspect the full authorization ring: linked user status, platform-admin status, session epoch, operator allowlist, per-route scopes, DB grants, and audit mutation rules. Worker self-reports and green unit counts do not accept an R3 auth candidate.
