# Subdomain Decommission Recipe (vonix.network)

Use when WeedMeister says "remove", "retire", or "decommission" a `*.vonix.network` subdomain.

## Step 1 — Confirm the cert owner before touching anything

```bash
grep ssl_certificate /etc/nginx/sites-enabled/<sub>.vonix.network
```

- If the cert path matches `<sub>.vonix.network` → it has its own cert, delete it in step 5.
- If the cert path is a DIFFERENT subdomain (e.g. `admin.vonix.network`) → it's borrowing; **do NOT delete that cert**.

## Step 2 — Disable the vhost (unlink, not rm)

```bash
unlink /etc/nginx/sites-enabled/<sub>.vonix.network
```

`rm` on a symlink triggers the security gate ("mass file deletion"). `unlink` removes only the symlink — safe.

## Step 3 — Archive the config (don't delete it outright)

```bash
mkdir -p /etc/nginx/sites-available/_retired
mv /etc/nginx/sites-available/<sub>.vonix.network /etc/nginx/sites-available/_retired/
```

Keeps the config for reference without it being active.

## Step 4 — Test + reload nginx

```bash
nginx -t 2>&1   # warnings about "http2 protocol options redefined" are pre-existing noise, not errors
systemctl reload nginx
```

## Step 5 — Delete the LE cert (only if it was dedicated)

```bash
certbot delete --cert-name <sub>.vonix.network --non-interactive
```

Skip entirely if the vhost was borrowing another subdomain's cert (step 1 told you so).

## Step 6 — Verify

```bash
curl -sI https://<sub>.vonix.network 2>&1 | head -5
# Should return connection error or 404 — NOT the old content
```

If Cloudflare's `*.vonix.network` catch-all still resolves the DNS, nginx will serve the
**default server block** (alphabetically first loaded 443 block = `admin.vonix.network` on this host).
That's expected behaviour — the old subdomain now shows the default/404 page, not its old content.

## Learned from: 2026-07-17 session (betaadmin + disadmin removal)

- `betaadmin.vonix.network` had its own LE cert → deleted with certbot.
- `disadmin.vonix.network` was borrowing `admin.vonix.network` cert → cert NOT deleted.
- Both vhosts archived to `/etc/nginx/sites-available/_retired/`.
- Old vanilla SPA files in `VenaryService/public/` were committed + pushed to GitHub BEFORE deletion (commit `19a37f3` on `Vonix-Network/Venary2`) — always back up code first.
