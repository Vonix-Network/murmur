# OIDC issuer-root nginx rewrite (Vonix Identity)

When Venary serves OIDC endpoints under `/api/auth/.well-known/...` and `/api/auth/oauth/*` but the discovery doc must advertise canonical `https://vonix.network/...` URLs (per OIDC spec), nginx on `vonix.network` rewrites the public issuer-root paths back to the internal location before proxying. **Without this, every NextAuth / openid-client / jose-based client fails on discovery with `404` or `"not a conform Authorization Server Metadata response"`.**

## Symptom that means this rewrite is missing

NextAuth callback returns to `/api/auth/error?error=Configuration` and the web app's journal shows:

```
[auth][error] nH: "response" is not a conform Authorization Server Metadata response (unexpected HTTP status code)
```

Curl confirms:

```bash
curl -s -w 'HTTP %{http_code}\n' https://vonix.network/.well-known/openid-configuration
# HTTP 404
```

## The nginx block

Add these two `location` blocks to `/etc/nginx/sites-available/vonix.network` (the `:443 server_name vonix.network` block), placed BEFORE the `location /` catch-all that serves the Astro static site. Without that ordering, the static-site `/` location wins via `try_files` 404 fallback.

```nginx
# ── Vonix Identity (OIDC) ────────────────────────────────────────────
# The OIDC issuer is `https://vonix.network` per the discovery document
# advertised by Venary. Venary's auth router actually serves these
# endpoints under `/api/auth/...`, so we rewrite the public issuer-root
# paths back to the internal location before proxying.

location = /.well-known/openid-configuration {
    proxy_pass http://127.0.0.1:3199/api/auth/.well-known/openid-configuration;
    proxy_http_version 1.1;
    proxy_set_header Host              $host;
    proxy_set_header X-Real-IP         $remote_addr;
    proxy_set_header X-Forwarded-For   $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_read_timeout 30s;
}

location ^~ /oauth/ {
    # Strip nothing — Venary's router has the same /oauth/* suffix under
    # /api/auth. Map /oauth/<rest> -> /api/auth/oauth/<rest>.
    rewrite ^/oauth/(.*)$ /api/auth/oauth/$1 break;
    proxy_pass http://127.0.0.1:3199;
    proxy_http_version 1.1;
    proxy_set_header Host              $host;
    proxy_set_header X-Real-IP         $remote_addr;
    proxy_set_header X-Forwarded-For   $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_read_timeout 30s;
    client_max_body_size 1M;
}
```

## Why `location =` and `location ^~`

- `location = /.well-known/openid-configuration` — exact-match, beats every regex / prefix / catch-all. Without `=`, the `/ catch-all` wins via try_files and returns the Astro 404.
- `location ^~ /oauth/` — prefix match that suppresses regex check. Same reason. Don't drop this to plain `location /oauth/` or the Astro try_files block races for the URI.

## Cloudflare cache gotcha

Cloudflare caches 404s on `/.well-known/*` aggressively. After fixing nginx, the public URL may still return cached 404 for a few minutes. Verify locally with `curl -sI https://vonix.network/.well-known/openid-configuration` — if Cloudflare-cached you'll see `cf-cache-status: HIT`; purge the path in CF dash or wait ~5 min for TTL. The fact direct localhost works does NOT mean the public URL works yet.

## Verification

```bash
# Must return 200 with JSON discovery doc
curl -s -w '\nHTTP %{http_code}\n' https://vonix.network/.well-known/openid-configuration | head -2

# `issuer` field must be `https://vonix.network` (NOT null and NOT api.vonix.network)
curl -s https://vonix.network/.well-known/openid-configuration \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["issuer"])'

# JWKS reachable at issuer-root
curl -s -o /dev/null -w 'HTTP %{http_code}\n' https://vonix.network/oauth/jwks
```

## Applies to any new Vonix product

Whenever you add a new sibling product (Kraken dashboard, Tradurai console, mobile app) that authenticates via Vonix Identity, **this rewrite must already be in place** — it's a one-time per-host fix on the OIDC issuer host, not per-client. If a new product reports `Configuration` errors on NextAuth, the FIRST thing to check is whether this nginx block is present.

## Venary-side companion gotcha: `Config.get(key, null)` literal-null fallback

When Venary's OIDC module returns `issuer: null` in the discovery doc despite the env var being set, the cause is:

```js
// WRONG — explicit null default beats env fallback via ||
const ISSUER = (() => {
    try { return Config.get('oidc.issuer', null); } catch { /* */ }
    return process.env.OIDC_ISSUER || 'https://vonix.network';
})();
```

`Config.get('oidc.issuer', null)` returns the literal `null` when no config key exists; the function returns immediately and the env fallback is never reached. Fix:

```js
const ISSUER = (() => {
    try {
        const v = Config.get('oidc.issuer', null);
        if (v) return v;
    } catch { /* */ }
    return process.env.OIDC_ISSUER || 'https://vonix.network';
})();
```
