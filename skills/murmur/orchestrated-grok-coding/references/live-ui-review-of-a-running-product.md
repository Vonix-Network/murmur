# Live UI review of a running product

Use when the owner asks for a review of a *deployed* product rather than a code audit. The
deliverable is screenshots plus reproducible observations, and the failure mode is reviewing
source and calling it a review.

## Look at it; source only explains what is already on screen

A finding that begins "the code says" is weak. One that begins "the screenshot shows" is
strong. Navigate, screenshot, read the accessibility tree, interact. Open source only to
explain a paint you already observed. Never infer rendering from CSS — a rendered surface
routinely contradicts what the stylesheet implies, and the inference is unfalsifiable.

Review these dimensions before reporting, and say which you could not reach:

- information architecture — controls that resolve nowhere, dead links, panels that paint empty
- the core surface — does it stream as it happens, does a refresh lose the live view
- density and hierarchy — is state readable at a glance, or does everything carry equal weight
- empty / loading / error states, forced deliberately rather than waited for
- redirection and fallback: an unknown route or hash silently resolving to the home surface
- accessibility — focus order, keyboard reach, contrast, state conveyed by colour alone
- weight and request fan-out

Give ranked output (`must fix` / `should fix` / `nice`) and be willing to say **remove**.
A review that can only add is not a review.

## The streaming-auth trap: a live view can 401 while everything else works

When a turn is accepted but nothing appears until a refresh, suspect the transport before the
renderer. The specific failure is structural, not a bug in the drawing code:

**`EventSource` cannot send an `Authorization` header.** A console that authenticates with a
bearer token will therefore 401 its own stream while every ordinary `fetch` succeeds — turn
`202`, transcript `200`, stream `401`. The answer exists server-side and only appears on the
next reload, which makes the symptom look like "the UI needs a refresh" rather than "the live
view was never connected".

Diagnose by comparing status codes across the three routes above before touching client code.
Fixes, in preference order: `fetch` + `ReadableStream` SSE parsing (can send headers, falls
back to `EventSource` when no bearer); a short-lived single-purpose stream ticket minted by an
authenticated POST and passed as a query param; a query-param token accepted for that route
only, with log redaction. Prefer the option that keeps the wire format unchanged.

**There is usually a second gate behind the first, so accept-bearer is not the whole fix.**
Re-probe after the transport change rather than assuming success: a stream route that admits
`Authorization` can still answer `403` with a per-session grant code (`…_grant_required`),
because the route classifies *every* bearer as a device identity and demands a session grant
that a real console credential never holds. Three layers, three different status codes —
`401` transport, `403` identity class, `200`/held-open success. Check all three before
reporting the stream fixed, and treat "the admin token is not a device" as the design defect
rather than adding grant issuance to an owner path.

A cookie-authenticated session does attach cookies to `EventSource`, so the defect can be
invisible on one auth path and total on another. State which auth path you observed.

Corollary: verify against the **running service**, not the worktree. The served assets are
what the operator has; a review of the checkout reviews a different product.

## Getting an authenticated path into a live product

You cannot review an authed surface without a credential, and the obvious shortcuts fail in
ways that look like auth bugs rather than setup mistakes. Establish which path you actually
have before recording any finding.

- **A session file is usually keyed by the HASH of the token, not the token.** Writing the raw
token as a key authenticates nobody, silently — every request 401s and the surface looks
broken. Hash what you mint with the same function the server verifies with (commonly
SHA-256 hex), and confirm the record's field names against the struct rather than guessing
(`username` vs `user`, `created_s` vs `created` — a wrong field name is accepted at write time
and ignored at read time).
- **The store is normally loaded once at process start.** A session written after the process
  started is invisible until the next restart, so a cookie minted mid-review will 401 while a
  `curl` holding the same value proves the file is right. Mint, then restart, then verify —
  and when a cookie fails, check process start time against the file's mtime before
  concluding the auth path is broken.
- **A bearer header injected at the network layer reviews a different product than the one the
  operator uses.** If you inject `Authorization` on the driver's requests, you are testing a
  path no browser takes; note that in the report and do not treat the resulting renders as
  observed operator behaviour.
- **Verify the credential before dispatching anyone.** One authenticated `GET` on a known
  route, plus one stream check held open (`curl --max-time 5` returning **exit 124 means it
  connected and stayed open**, which is success; `401` is failure). A worker given a dead
  credential will spend its run reporting auth defects.

**Managed device/agent tokens and owner tokens are different scopes, and the scope is the
finding.** A paired device token typically authenticates only device-scoped routes and is
refused on owner routes (sessions, config, plugins), so it cannot drive a console like a user.
Do not mint one and conclude the console is broken. More importantly: when a deployment has
exactly one owner secret read from a single env var, **issuing and revoking a scoped credential
is impossible** — testing requires rotating the one shared secret. Treat that as a
production-readiness finding in its own right and surface it as an owner decision rather than
silently rotating the owner token for a test.

When the owner approves fixing it, the shape is an **additional-token list, primary untouched**:
keep the existing single-secret env var as-is so no deployment breaks, and add a second
colon-separated variable of extra accepted secrets. Revocation becomes deleting one entry
instead of rotating the shared secret. Two properties are worth a test each, because both are
the difference between a credential list and a hole: every comparison must be constant-time and
must **not** break on a match (a loop that returns early leaks which entry matched by timing),
and empty entries must be skipped so that a trailing separator cannot admit an empty bearer.
Mutation-prove it by forcing the loop to grant unconditionally and confirming the empty-token
test goes red.

## "The UI lies" is one defect class, and it is the one worth hunting

Group these together rather than reporting them as unrelated nits — they share a cause (a state
the frontend cannot actually know) and a fix pattern (derive from the response, never assume):

- a failure storm rendering a normal empty state while the real error sits in a hidden node
- an optimistic message looking accepted when it was dropped client-side before any request
- a primary action enabled above text saying the action cannot succeed
- a status badge saying *offline* with the previous counters still on screen
- a green indicator beside the word *unverified*
- a tree labelled "workspace" that is actually the host root
- a toolbar of enabled controls above "nothing can exist yet"
- a stub control whose only refusal is a `title` tooltip — a tooltip is not a refusal

For each, the test is: **if this backend response had arrived, would the UI have said something
different?** If no, the surface is decorative.

## Rate limits shape the review, and are themselves a finding

A per-IP bucket shared by every local client means one agent starves the operator, and a
review that fetches many endpoints will trip it. Pace requests and wait the full window on a
`429` rather than retrying immediately; report anything you could not reach for that reason.

Record the limit actually **enforced by the running process** (read it from the settings
surface or a `Retry-After`), not the default in source — they diverge, and the live value is
the one that is true.

## Clean up the browser processes you spawn

Headless review runs leave Chrome descendants alive. Orphaned GPU processes can hold a few
hundred percent CPU each for days afterwards and will starve the next build on the same host
(observed as a multi-minute release build against load average in the high teens on a
four-core box). Kill by explicit PID list after the review — a broad pattern match catches the
orchestrator's own shell and fails silently.
