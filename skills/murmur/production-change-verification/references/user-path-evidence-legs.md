# Evidence legs for a user-facing fix

A probe you write proves the leg you controlled. A fix is "verified" only at the
last leg you actually walked. Enumerate the legs before reporting, mark each
`walked` / `by-hand` / `unwalked`, and never upgrade a by-hand leg to walked
because the commands exited zero.

## The generic chain

```text
1 artifact built from the intended source pin
2 artifact actually installed where the process reads it
3 process running and bound to the expected listener/route
4 configuration or credential accepted by the service
5 the client (browser/app) does the same thing the probe did
6 the user lands where the change intended
```

A curl or a scripted request normally covers 1-4. The failures that come back as
"still broken" live in 5-6, and they are cheap to enumerate precisely because
they are behavioural rather than syntactical.

## Worked cases (all three failed after a green 1-4)

### Cookie scope is fixed at issue time

A service started accepting the site session cookie. Proof: a row seeded into
`sessions`, cookie presented to both hosts, same account id returned, row
deleted. Passed.

Leg 5 failed anyway: the browser already held a **host-only** cookie from before
`Domain=.vonix.network` was added. A cookie's domain attribute is written when
it is set, not when the code changes, so an existing session is never sent to the
new subdomain. Server accepts a cookie the browser will not present.

Rule: widening cookie scope is a **sign-in-again** change for anyone already
signed in. Say so in the deployment note and on the signed-out screen; a
hand-supplied probe cannot detect it.

### The receiving page's redirect guard rejects your destination

Login succeeded and the user landed on an unrelated page. The cause was not auth:
the post-login helper accepted only a site-relative `next`
(`next.startsWith("/") && !next.startsWith("//")`) — a correct open-redirect
guard — so the absolute cross-host URL the other service sent was discarded and
the default page rendered.

Rule: when a flow ends on a **different origin**, run the destination through the
receiving page's own allowlist function before claiming it works. Test relative
paths, the intended absolute host, and the hostile shapes (`http:`, a port,
userinfo `https://host@evil.example`, `//evil.example`, `javascript:`). Extend the guard with an exact-host allowlist, never a prefix.

### Content-hashed assets serve the previous bundle until the hash changes

A JS fix shipped inside a binary or image can still run the old file: the page
references `app.js?v=<hash>` from a generated manifest. If the manifest was not
regenerated against the edited file, the URL is unchanged and every cache is
entitled to reuse its copy.

Rule: after editing an asset, assert three things — the served bytes' hash equals
the on-disk file's hash, the shell references that same hash, and the route is
reachable. "The binary contains the new string" proves only that the build picked
it up, not that the browser will request it.

## Report wording

When some legs are by-hand, say which, in one line, before the verdict:

> Server legs verified: cookie accepted on both hosts with the same account id,
> redirect target passes the guard's 10 cases, served bundle hash equals the
> repo file. Browser legs not walked: no credential was used, so "sign in
> succeeds and lands on the dashboard" is still the user's to confirm.

The owner reads that as honesty. Calling the same evidence "verified live" and
then being contradicted by one sign-in attempt costs more than the caveat did.

## Related

- `verification-before-claiming-done` — the core rule (a passing status is not proof).
- `venary-aio-deployment` — the Vonix cookie/`next`/asset-hash specifics.
- `evidence-gated-agent-orchestration` — acceptance vs effect authority.
