# Public MCP surface: isolation model and audit checklist

The hosted MCP at `mcp.vonix.network` serves two different audiences from **one
process** (`discord-mcpd`, `127.0.0.1:3920`). Reviewing it means proving the
public side cannot reach the admin side, not reading the comments that claim it.

## The three surfaces in one router

| route | audience | credential |
|---|---|---|
| `= /mcp` | public tenants | `Authorization: Bearer vnxmcp_…` (tenant key) |
| `/console/*` | the website's MCP Tools tab, via proxy | `X-Vonix-Proxy-Secret` + `X-Vonix-User` |
| `/admin/mcp` | the site's admin MCP, via proxy | `X-Vonix-Proxy-Secret` **only** |

nginx is the primary boundary: the `mcp.vonix.network` vhost publishes exactly
`location = /mcp` (exact match, not a prefix) and `location / { return 404; }`.
Everything else, including `/console` and `/admin`, is unreachable from the
internet.

## What to prove, and how

Probe **both** sides in one pass — a public 404 proves little if the loopback is
open:

```bash
for p in /console/status /admin/mcp /mcp; do
  curl -s -o /dev/null -w "public  $p %{http_code}\n" "https://mcp.vonix.network$p"
done
for p in /console/status /admin/mcp /mcp; do
  curl -s -o /dev/null -w "loop    $p %{http_code}\n" "http://127.0.0.1:3920$p"
done
```

Expected: public 404 for the two admin routes; loopback 401 (missing/wrong secret)
or 405 (route exists, wrong verb). A loopback **200** on either admin route with no
secret is a must-fix.

## Credential separation — where it actually lives

Grep the crate for `std::env::var` and classify every credential by which module
reads it. The property to establish is that the **public** tool path never reads a
service-level token:

- `admin_plane.rs` / `admin_exec.rs` read `MCP_ADMIN_BOT_TOKEN` (falling back to
  `DISCORD_BOT_TOKEN`). If those names appear anywhere reachable from a public
  handler, the separation is broken.
- A public call resolves `tenant.token` — the caller's own decrypted token — via
  `ctx_for(tenant)`. Verify in the executor that no branch substitutes a static
  token when the tenant has none.
- The admin tool list is a **closed set** (`ADMIN_TOOLS`); confirm none of those
  names exist in the public catalog, and that the admin route refuses names
  outside its own list. Otherwise a secret-holder reaches all public tools as the
  site bot, which is a privilege escalation.

## Storage standards to verify, not assume

- Tenant bot tokens: AES-256-GCM sealed, key-encryption key from the environment,
  store **refuses to open** without a 32-byte KEK. An `open()` that silently
  degrades to plaintext is the failure to look for.
- API keys: SHA-256 hash stored, plaintext returned **once** at creation. Confirm
  no read endpoint can echo it back.
- Error bodies: store errors replaced with a generic message so SQL/DSN text never
  reaches a caller.

## Recurring gaps found in this shape

1. **No rate limiting on the public endpoint.** A valid key can issue unbounded
   `tools/call`, each costing a real upstream REST call. Check for any `429` or
   throttle in the public handler; the edge proxy usually has no `limit_req`
   either, so do not assume one exists. Per-key **and** per-address buckets, both
   fail-closed, with a malformed limit falling back to the default rather than to
   unlimited — an operator typo must not open the gate.
2. **Early-exit secret comparison.** `if got != expected` leaks the matching
   prefix length. Use one shared constant-time helper from *every* secret check so
   the two surfaces cannot drift into one strong and one weak.
3. **Path segments interpolated into an upstream URL.** Building
   `format!("{}/console{}", base, path)` from a caller-supplied `{id}` makes a `/`
   or `..` a component of the upstream URL rather than of the route. Filter to an
   allowed charset **and refuse a value you had to alter** — silently forwarding
   the filtered form calls a different resource.
4. **Anything behind a single shared secret is separated by routing, not by a
   second factor.** State that plainly rather than calling it isolation: if the
   website proxy holds the secret and registration is open, every registrant
   reaches every route that secret guards.

## Address attribution behind a proxy

When the service binds to loopback, the socket peer is always `127.0.0.1` and
useless for a per-address bucket. Trust only the header nginx sets from its own
`$remote_addr` (`X-Real-IP`). **Never read `X-Forwarded-For` for accounting** — it
is a comma-joined list a client can prepend to, so the caller chooses its own
bucket and the limit is decorative.

## Proving tenant isolation over real HTTP, not just through the store API

A store unit test that asserts `panel_for(user_b, id_a).is_none()` proves the
*query* is scoped. It does not prove the route is — a handler that forgets
`authenticate()` or ignores `caller.0` still passes. Drive the two-account scenario
through the real console routes on a throwaway instance (
see the `discord-mcpd` boot vars in the parent skill):

```
POST   /console/panels          as user-a    -> 201, returns an id
GET    /console/panels          as user-a    -> 200, count 1, body contains no key
GET    /console/panels          as user-b    -> 200, count 0
DELETE /console/panels/<id_a>   as user-b    -> 404 "no such panel"
GET    /console/panels          as user-a    -> 200, count 1   (the delete did nothing)
```

Three properties that only this shape catches:

- **`404`, never `403`, for another tenant's id.** A `403` confirms the id exists and
  turns the endpoint into an existence oracle across tenants. The correct answer is
  indistinguishable from a nonexistent id.
- **Assert the key is absent from the *serialised* body**, not just from the struct.
  `serde_json::to_string(&view)` and a substring search for the secret you submitted
  is the check; a field added later with the wrong `skip_serializing_if` reopens it.
- **Assert the survivor count after the cross-tenant delete.** A `404` plus a still-
  present row is proof; a `404` alone is only a status code.

Then confirm encryption at rest by reading the *file*, not the store API: search the
raw SQLite bytes for the submitted plaintext and require zero hits. A store that
seals on write but caches plaintext in the same file (WAL, a side table, a
`last_used` column) fails this and passes every query-level test.

## Client-side token flow (the website half)

The browser never talks to the MCP service. It authenticates to the site, and
`crates/api/src/mcp_console.rs` forwards with the account id it resolved **from
its own signed session** plus the shared secret. Audit properties:

- the user id must come from the session, never from a request header or body;
- every interpolated path segment goes through one sanitiser;
- unconfigured is `503`, never "no auth configured so allow".

## SSRF guard for a user-supplied base URL

Any tenant-supplied host that the service will later call (a registered panel, a
media proxy) is an SSRF surface, and it is worse here than in a standalone app:
this process also holds the admin plane, so a reachable loopback address is a
reachable admin route.

A URL-only check always misses the real case. Validate, then **resolve, then
re-check every returned address**:

```
https://panel.example.com  ->  A 127.0.0.1     # the string check passes, the request hits loopback
```

Reject, at minimum:

| class | examples |
|---|---|
| scheme | anything but `https` (`http`, `file`, `gopher`, `ftp`) |
| loopback | `127.0.0.0/8`, `::1`, `localhost`, `*.localhost` |
| private | `10/8`, `172.16/12`, `192.168/16` |
| link-local / metadata | `169.254/16`, `fe80::/10`, `metadata.google.internal` |
| unique-local / CGNAT | `fc00::/7`, `100.64/10` |
| unspecified / multicast | `0.0.0.0`, `::`, `224/4` |
| userinfo | `https://user:pass@host` — also hides the real host from a naive parse |

Two traps worth an explicit test each:

- **IPv4-mapped IPv6.** `::ffff:127.0.0.1` passes an IPv6-only loopback check.
- **A bare IP that is also a hostname** (`2130706433`, `0177.0.0.1`). Normalise before
  classifying.

Always ship a **positive control** — `https://panel.example.com:8443` must be
accepted — or the guard can be "passing" by refusing everything. A non-default port
is legitimate; only the origin matters, so reject a path/query on a base URL rather
than a port.

### A failed DNS answer must be refused, not waved through

The most likely way this guard is wrong is not a missing address class — it is the
`if let Ok(addresses) = resolve(...)` branch that **skips the check when resolution
fails**. The reasoning that produces it sounds reasonable ("registration should
survive a transient outage; the request will fail closed later") and it is exactly
backwards for a security boundary:

```text
attacker's own name, at registration  -> NXDOMAIN / SERVFAIL   # guard checks nothing, name is stored
same name, at use                    -> A 127.0.0.1            # the stored origin now points inside
```

A caller who controls their own DNS can therefore get a private-pointing origin
stored by answering nothing on the day the guard looks. **"Could not check" is not
"checked and clean."** Fail closed on:

- a resolver error, and
- an empty answer (no A/AAAA at all),

and treat one disallowed address among several as disqualifying the whole name —
round-robin DNS must not be usable to slip a private target in beside public ones.
The cost is that a genuine DNS outage blocks a new registration, which is the
correct direction to fail for a value that will later become an outbound request.

The test shape that catches this: assert `Err` for a resolver returning `Err(())`
and for one returning `Ok(vec![])`, and make the **positive control resolve to a
real public address** rather than to an empty list. A positive control built on an
empty answer passes for the wrong reason and locks the fail-open in place — worse,
a test that asserts acceptance via *live* DNS on a domain that does not resolve only
ever passed because of the fail-open, so fixing the guard will break it. Point
tests at the injectable resolver, never at the network.

State the **DNS TOCTOU limit** in the code comment: the address can change between
validation and request. Re-resolving at call time narrows it; claiming the check is
airtight is wrong.

