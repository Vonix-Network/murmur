# Static single-file HTML preview (no runtime service)

Use when the candidate is one self-contained `index.html` (inline CSS/JS) — nginx serves the tree directly; there is NO systemd unit and NO loopback service to restart.

## Release layout

- `/var/www/<project>-preview/releases/<UTC-ts>-<slug>/index.html` — `root:www-data`, mode 0644; a new release dir per deploy, never overwrite in place.
- `current` symlink points at the active release; rollback = point `current` back at a prior release (never delete prior releases during review).
- Before cutover verify the web worker can read the file — 0600 yields 403, not 404:
  `NGXUSER=$(ps -o user= -C nginx | grep -v root | head -1); sudo -u "$NGXUSER" test -r $REL/index.html`

## Vhost essentials

- Write the config to **BOTH** `sites-available/` and `sites-enabled/` — on this host enabled configs are REGULAR FILES, not symlinks; editing only `sites-available` leaves the old proxy live (silent 502 or wrong root). Then `nginx -T | grep <expected root or old proxy_pass>` to confirm the reload will use it.
- HTTP block: `return 301 https://$host$request_uri;` plus `/.well-known/acme-challenge/` root.
- HTTPS block: wildcard cert `/etc/letsencrypt/live/vonix.network/fullchain.pem`, `include /etc/nginx/cloudflare-real-ip.conf;`, HSTS/nosniff/frame/referrer `always`.
- `X-Robots-Tag: noindex, nofollow` on EVERY location that serves HTML — a child `location` with any `add_header` suppresses inherited server-level headers, so repeat the header set per location (`/`, `/healthz`, assets).
- Deny dotfiles and backup extensions: `location ~ /\. { deny all; }` + `location ~* \.(?:ini|log|bak|old|orig|save|json|sh)$ { deny all; }`; `try_files $uri $uri/ =404;`; no `autoindex`.
- `/healthz` returns 200 directly (static path: `return 200 "ok\n";`).

## Cutover order

1. Stage files; record `sha256sum` of `index.html`.
2. `ln -sfn $REL $BASE/current`; confirm with `readlink -f $BASE/current`.
3. `nginx -t` → `systemctl reload nginx` (reload, never restart).
4. Origin checks with `curl -sk --resolve <host>:443:127.0.0.1 https://<host>/` → status/size, `<title>`, noindex header; dotfile → 403; `/healthz` → 200; HTTP → 301 with correct Location.
5. Public edge via Cloudflare (browser-like UA if CF returns 1010).
6. Browser pass: title marker, interactive controls (tab switching both ways), mobile `390px` `scrollWidth === clientWidth`, fixed bottom nav present, reduced-motion path.

Report origin and edge evidence separately; a public 200 with an old marker is not the new candidate.
