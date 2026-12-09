---
name: find-service-domain
description: Quickly find which domain serves a given web app (Pterodactyl panel, dashboards, APIs) by mapping nginx document-root or proxy_pass to server_name in ONE command. Use when asked "where is X hosted / what's the domain for X" instead of multiple exploratory greps.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: devops
---

<!-- provenance: hermes-oro:devops/find-service-domain sha256:68baade7dc8c78a3; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Find the domain serving a web app

## When to use
User asks "where is my <app> panel/domain", "what URL serves X", "which domain points at Y". Common targets: Pterodactyl panel (`/var/www/pterodactyl`), dashboards, APIs.

## Fast path — one command (root-based apps)
Map document root → vhost → server_name in a single call:

```bash
grep -rlE 'root\s+/var/www/<APP_DIR>' /etc/nginx/sites-enabled | \
  xargs grep -hE 'server_name' | sed 's/^\s*//;s/;.*//'
```

Example — Pterodactyl panel:
```bash
grep -rlE 'root\s+/var/www/pterodactyl' /etc/nginx/sites-enabled | \
  xargs grep -hE 'server_name' | sed 's/^\s*//;s/;.*//'
```

## For reverse-proxied apps (Node/Rust services behind nginx)
Find the vhost whose `proxy_pass` hits the app's port, then read its server_name:
```bash
grep -rlE 'proxy_pass.*:<PORT>' /etc/nginx/sites-enabled | \
  xargs grep -hE 'server_name' | sed 's/^\s*//;s/;.*//'
```

## Whole-server overview (when you don't know the root/port)
```bash
grep -rhE 'server_name' /etc/nginx/sites-enabled | sed 's/^\s*//' | sort -u
```
Then match the domain to the app by name.

## CRITICAL pitfalls (learned the hard way)
- **DO NOT read `.env`, `fullchain.pem`, or any `/etc/letsencrypt/live/*` path** to get a domain. The trust-gate refuses these (secret-bearing) and it wastes 3-4 round-trips. The nginx `server_name` alone answers "what's the domain" — never touch APP_URL or certs for this.
- Don't confuse similar names: on Vonix, `panel.vonix.network` = the Pterodactyl panel; `mcpanel.vonix.network` = the separate mcpanel MCP web app. Verify via the document-root mapping, not the name alone.
- `sites-enabled` (active) vs `sites-available` (may include disabled/stale vhosts) — prefer `sites-enabled` for what's actually live.

## Verify it's actually live
```bash
# cert dir exists (metadata only — do NOT cat the pem)
ls -d /etc/letsencrypt/live/*<domain-stem>*/ 2>/dev/null
# service responding
curl -sS -o /dev/null -w '%{http_code}\n' https://<domain>/ 2>/dev/null
```
