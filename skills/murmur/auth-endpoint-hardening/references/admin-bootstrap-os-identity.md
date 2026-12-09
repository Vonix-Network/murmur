# Local operator bootstrap for platform-admin dashboards

Use this pattern when a local Admin TUI must authorize a browser dashboard without ordinary web login, while preserving the real Linux operator identity in audit records.

## Security shape

Do not make a presented, reusable “Access Key” the credential that mints sessions. A permanent bearer key undermines username attribution and turns compromise of a shell, backup, environment file, or scrollback into unlimited session issuance. Preserve the operator-facing **rotate access key** action as an internal epoch/kill switch:

- the active epoch has a random HMAC pepper held only by the service;
- the pepper is encrypted with the existing envelope-encryption scheme and correct row-bound AAD;
- rotation is serialized in one database transaction;
- old requests and sessions are rejected by active-epoch checks;
- the pepper is never printed, put in a URL, returned by an API, or accepted as a bearer credential;
- claim epoch revocation, not cryptographic destruction of old encrypted backups, unless key destruction is separately proven.

## Browser/TUI pairing

Prefer a browser-held secret plus a human-visible correlator:

1. The browser starts a short-lived pairing request.
2. The server generates a 256-bit secret and delivers it only in an HttpOnly, Secure, `__Host-` bootstrap cookie. Store only an epoch-bound HMAC digest.
3. The page displays a non-secret, short correlation code. The code has no authentication value.
4. The unprivileged TUI lists pending requests and shows code, age, coarse browser family, and trusted client-origin metadata.
5. The operator confirms the code matches their own browser. The daemon approves the request using the browser cookie’s server-side request record.
6. The browser completes the request; the server atomically consumes the request and mints a separate admin session.

Reject secrets in query strings/fragments, terminal output, clipboard workflows, shell history, referrers, browser history/sync, and response bodies. If a same-host callback is not guaranteed, do not weaken the admin cookie policy merely to support a loopback callback.

## OS identity

Never authorize from a caller-supplied username, browser field, `SUDO_USER`, `SUDO_UID`, display name, or PID/executable-path guess. Use a root-owned/group-controlled Unix socket and Linux `SO_PEERCRED` to obtain kernel-supplied UID/GID/PID. Treat PID as audit context only.

Resolve UID to a username once at connection time and persist both `os_uid` and the username snapshot in the grant, session, and audit event. Authorize against an enabled database allowlist matching both UID and resolved username. A username mismatch after UID reuse must deny and alert. Same UID plus same username after delete/recreate remains a residual identity risk and needs explicit re-enrollment/offboarding policy.

Reject UID 0 for identity-bearing operations. Record root recovery as a system/break-glass actor, never as a named human.

The TUI must run as the operator, not under `sudo`, and must not read a root-only service environment or use a BYPASSRLS database credential. Move privileged operations into a small daemon with a narrowly scoped database role. A peer-credential check is identity/session hygiene, not a complete privilege boundary while the old direct-DB path remains.

Fresh PAM/FIDO2 authentication is the strongest practical control against an unattended terminal or malicious process already running as the operator. If deferred, record that as explicit residual risk rather than claiming human-presence proof.

## Session and transaction rules

Use a separate admin session table, cookie name, extractor, audience, and credential domain from customer sessions and tenant-agent tokens. Recommended lifetime is a two-hour absolute expiry plus a shorter idle expiry; heartbeat may extend idle time only within the absolute deadline.

Bootstrap completion must be one transaction containing:

- active-epoch and request/operator/session revalidation;
- request-state transition to consumed;
- exactly-one session insertion;
- audit insertion;
- cookie-burn decision.

Use a single conditional `UPDATE ... RETURNING` or equivalent row-locked transition, plus a unique constraint preventing two sessions for one request. Attempt counters, third-strike denial, replay classification, and denial audit must be transactional too. Every privileged effect must revalidate session, enabled operator, active epoch, scope, and target inside its effect transaction; extractor-time checks alone can race rotation or offboarding.

Rotation must serialize active-key retirement, new-epoch creation, request/session revocation, and audit. Do not rely on an unmeasured process-local cache for cross-instance revocation.

## Cookie and audit pitfalls

Authentication cookies should be HttpOnly; CSRF echo cookies must be readable by same-origin JavaScript, so requiring HttpOnly on all cookies is a contradiction. Use `Secure`, `SameSite=Strict`, `Path=/`, no `Domain`, and `__Host-` where the deployed origin permits it. Require exact configured `Origin` and suitable Fetch Metadata checks for mutations. A bootstrap poll that increments a counter is state-changing and must not hide the mutation behind an unauthenticated GET.

Do not use shared-origin `Clear-Site-Data: "cookies"` if customer and admin cookies coexist; it can log customers out. Explicitly clear only admin cookies or isolate the admin dashboard on a dedicated origin. Give the bootstrap route a separate middleware/layout path; an existing customer-auth redirect/layout can silently make the bootstrap flow unreachable. CSP must match the real Next.js rendering path; an aspirational strict CSP that blocks framework hydration is not security evidence.

Admin audit rows need actor-kind support for both legacy user admins and OS operators. Preserve UID plus username snapshots, session ID, actor label, and sanitized fixed-shape detail. Do not use a caller-settable custom GUC as an append-only-trigger bypass; use a restricted audited maintenance procedure/role for retention. Audit denials and replays as well as successes. Keep raw tokens, peppers, authorization headers, DSNs, IPs, and secrets out of logs and detail.

## MCP boundary

Platform-admin MCP must use a separate audience/kind/scope and never reuse browser sessions, customer sessions, tenant-agent tokens, pairing secrets, or the epoch pepper. Declare each tool’s scope explicitly; defaulting “unspecified” to read is not deny-by-default. Use typed, bounded tools with server-derived actor/target/tenant fields, loopback/stdio transport, durable queued/allow/deny audit, redaction, expiry, and revocation.

Never expose generic `run_sql`, `run_command`, `exec`, `eval`, or arbitrary HTTP-fetch tools. Human/TUI approval remains required for destructive actions, operator management, epoch rotation, broad credit changes, tenant deletion, and unfreeze/break-glass completion.

## Acceptance gates

Require negative and concurrency tests for: replay, two simultaneous completes, expiry, rotation revocation, operator disable, UID/name spoofing, UID 0, `SUDO_USER` spoofing, disabled operators, cross-use of customer/admin cookies, CSRF/origin failures, cookie attributes, rate limits across instances, audit tampering, secret capture, MCP scope confusion, malformed/oversized socket frames, and missing-key/pepper failure. Obtain live proof for socket ownership, `SO_PEERCRED`, NSS behavior, PAM/FIDO, proxy origin/client-address headers, cookie behavior, multi-process revocation latency, and Postgres concurrency. Source/schema presence and a green unit test are not proof of the deployed security boundary.
