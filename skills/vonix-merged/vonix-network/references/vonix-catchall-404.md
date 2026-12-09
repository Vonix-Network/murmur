# Vonix catch-all 404 — operations reference

## What it is
`/etc/nginx/sites-enabled/000-catchall.conf` declares `default_server` on :80 and
:443. **Any request whose `Host` matches no other `server_name` lands here and gets
a bare `404`** — `location / { return 404; }`, `X-Robots-Tag: noindex, nofollow` on
the TLS block.

**It does not serve a designed page.** An older build answered here with a gamified
`200` "DOMAIN NOT FOUND" page; that is no longer the live behaviour, so do not read a
plain 404 from an unconfigured hostname as misrouting or a broken app. A stock 404
with `server: cloudflare` in the headers is the catch-all doing its job.

## File locations
- nginx config: `/etc/nginx/sites-enabled/000-catchall.conf` (a real file, not a symlink)
- TLS: `ssl_certificate /etc/nginx/tls/vonix-origin.crt` (the origin cert, not an LE vhost cert)
- A legacy `/var/www/vonix-404/index.html` gamified page may still exist on disk for
  other uses; it is **not** what the catch-all block serves until `location /` names it.

## "This subdomain 404s" — prove *why* before building anything

A DNS-resolving, Cloudflare-fronted hostname that 404s is almost always **no vhost**,
not a broken app. Confirm in this order — the first two are the decisive ones:

```bash
# 1. Does a server_name for it exist at all? Empty = no vhost, end of diagnosis.
ssh <host> "nginx -T 2>/dev/null | grep -n 'server_name' | grep -i <sub>"

# 2. Is there a config file? Compare with a working sibling subdomain.
ssh <host> "ls /etc/nginx/sites-enabled/ | grep -i <sub>"

# 3. Origin answers 404 even when you force the Host header (bypasses Cloudflare):
curl -s -o /dev/null -w '%{http_code}\n' --max-time 8 \
  -H 'Host: <sub>.vonix.network' http://127.0.0.1/

# 4. And over TLS with SNI, which also exercises the cert path:
curl -sk -o /dev/null -w '%{http_code}\n' --max-time 8 \
  --resolve <sub>.vonix.network:443:127.0.0.1 https://<sub>.vonix.network/
```

A `404` from all four with `nginx -T` showing no `server_name` is conclusive: the
catch-all is answering and nothing is misrouted. State that as the finding instead of
debugging the application.

**Do not confuse "the backend is not wired" with "the vhost is absent."** Probe the
underlying API on the host that *does* have a vhost — if `POST /api/<feature>`
round-trips `200` there, the service works and only the new hostname lacks routing.
That distinction decides the whole fix: a vhost, not a backend repair.

## Cert coverage
a `*.vonix.network` wildcard cert (served by Cloudflare at the edge, and present on the
origin) already covers any new subdomain — check before reaching for `certbot`:

```bash
echo | openssl s_client -connect <sub>.vonix.network:443 -servername <sub>.vonix.network 2>/dev/null \
  | openssl x509 -noout -subject -ext subjectAltName
# DNS:vonix.network, DNS:*.vonix.network  -> covered, no new cert needed
```

## When adding a new subdomain
After the vhost lands and nginx reloads, verify the hostname is matched rather than
falling through:

```bash
curl -s -o /dev/null -w '%{http_code}\n' https://<new-sub>.vonix.network/
# Must match the NEW vhost's own contract (200, 301, its own 404) — and `nginx -T`
# must now show its server_name. Still 404 with no server_name = it never installed.
```
