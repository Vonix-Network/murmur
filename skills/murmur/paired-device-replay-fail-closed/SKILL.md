---
name: paired-device-replay-fail-closed
description: Use when session replay lacks a proven device audience.
license: MIT
author: Hermes Agent
version: 1.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/paired-device-replay-fail-closed sha256:eef6a891828a7932; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Paired-device replay fail-closed

## When to Use

Use for security work on device replay against a shared session event store.

## Authority and safety

Pairing proves device identity, not permission to read an arbitrary session. If the session runtime lacks a durable owner/device/session audience, never infer one from a session ID, bearer, owner cookie, or preexisting records. Disable the replay route in every auth mode before session lookup or attachment, including for owner/server credentials, while leaving unrelated privileges unchanged. Return a stable machine-readable unavailable code and tell clients to stop retrying; do not advertise the feature as working.

## Workflow and verification

Use `search_files` and `read_file` on the pinned source to inspect every route, authentication guard, event attachment, and persistence boundary before editing. If the owner/audience relationship is unsupported, STOP feature enablement and report the blocker. Keep implementation inside the assigned scope.

Prove the original leak with two real paired devices and a real same-session event, then exercise the changed HTTP route with both aliases, method/path variants, missing and invalid credentials, owner and server credentials, protected routes, revoke, expiry, ambient modes, restart, and legacy/no-audience session IDs. Retain positive controls proving pairing and owner operations work. A denied route is not a positive replay test; disclose this and distinguish an injected-clock expiry test from HTTP expiry.

Run the project-specific focused tests and full affected crate suite via `terminal` with the pinned worktree and isolated synthetic fixtures; require exit 0 and inspect actual test counts. If any gate fails, STOP and report the failure. Verify the diff with `git diff --check` and report the exact candidate commit, test commands, exit codes, and uncovered gates.

## Re-enablement stop condition

Before restoring replay, define owner/deployment/profile binding and durable narrowly scoped owner-mediated grants; deny legacy/missing/corrupt audiences; account for concurrent revocation, expiry, restart, account replacement, profile migration, rollback, CSRF, and token privilege separation. Require independent security review and an explicit release gate; a passing deny-only suite is not feature completeness.

## A fail-closed denial is a shipped release blocker, not a fix

Default-deny is the correct *interim* state and the wrong *final* one. Denying every
replay leaves the paired-device feature non-functional, and the whole probe suite
will then fail on that single denial in every assertion that touches the device
path — a fixed count of failures that looks like a broken product and reads, in a
report, exactly like a regression. Distinguish the two states explicitly:

- **Leak closed** — one negative test proves no device reaches another device's
  session. That is a complete, citable result.
- **Feature working** — positive tests prove the intended device *can* replay its
  own granted session, plus the negative matrix still bilateral. Until then the
  blocker stays open in the register with the denial as its symptom.

Group the probe failures by root cause before reporting them. Seventeen failures
across reconnect, cursor, and recovery assertions can all be one denial code; say
so, name the code, and give the count of distinct blockers rather than the count
of failing assertions.

### What a working grant requires

Pairing establishes device identity, never entitlement to a session. A grant that
makes the feature work without reopening the leak needs all of: an explicit
owner-authorised action to attach a device to a specific session scope; a durable
record bound to device identity *and* that scope; short-lived scoped tokens rather
than reuse of a long-lived bearer; revocation and expiry that deny on the next
request; and default-deny for absent, expired, revoked, or cross-owner grants.
Bind identity from the authenticated device record, never from a caller-supplied
URL or session id — a URL is not a stable principal, and an account switch at the
same URL moves queued work to the wrong account.
