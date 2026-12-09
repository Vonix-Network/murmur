# One-time admin Access Key review gates

Use this reference when a local TUI issues a human-enterable key that activates a web admin session.

## Expected lifecycle

```text
TUI generates xxxxx-xxxxx-xxxxx-xxxxx
  -> HTTPS POST body only
  -> validate + consume atomically
  -> mint separate two-hour session/JWT
  -> audit under UID/username
```

A pairing code or epoch-only design is not equivalent unless the owner explicitly changes the requirement. An epoch can supplement the key as a global revocation primitive.

## Findings that basic tests miss

- The admin extractor may bypass the old `is_platform_admin` check and accidentally authorize a missing, banned, or demoted linked user. Query the live user row and fail closed; do not synthesize identity from the OS username.
- Read/act scopes can be minted but ignored by the route handlers. Inventory every admin endpoint and enforce the required scope at each handler.
- A stored CSRF digest that is never compared is dead security state. Bind the submitted CSRF value to the server-side session or remove the column.
- Audit triggers that permit the table owner to update/delete are not append-only. Verify role privileges and migration assertions, not just trigger text.
- An `SO_PEERCRED` daemon with a socket owned by the service account but no operator group/ACL leaves the actual TUI path undefined. Test the real SSH/local user, root/sudo policy, socket mode, and allowlist.
- A legacy static admin bearer in a separate route remains an active bypass path even when the new dashboard flow is sound.

## Required negative tests

- Wrong key, malformed alphabet, expired key, replayed key, concurrent exchange.
- Rotated epoch and revoked session.
- Disabled allowlist, banned user, demoted platform admin, withdrawn action capability.
- Customer session on admin route.
- Read-only session on every mutation.
- Missing/mismatched CSRF and wrong Origin.
- Database role cannot read or mutate protected admin tables.
- Raw key/token absent from logs, URLs, referrers, and error bodies.

## Evidence rule

A complete local build and green unit count proves compilation and those tests only. It does not prove the authorization ring, live database grants, systemd socket path, proxy behavior, migration application, or production readiness. Keep acceptance separate from deployment/effect authority.
